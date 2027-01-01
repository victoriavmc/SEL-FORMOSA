"""Código por correo para la administración: envío, intentos, vencimiento y uso único."""

import re
from datetime import timedelta

from django.core import mail
from django.test import Client, TestCase
from django.utils import timezone

from .models import CodigoAcceso, Usuario

ADMIN = "administracion@ejemplo.com"
NUEVA = "nueva-clave-larga-2026"


class CodigoAccesoTests(TestCase):
    def setUp(self):
        from unittest import mock
        from . import codigos
        patch = mock.patch.object(codigos, "programar_codigo", lambda usuario, codigo: codigos._enviar_codigo(usuario, codigo))
        patch.start()
        self.addCleanup(patch.stop)
        self.admin = Usuario.objects.create_user(email=ADMIN, password="clave-vieja-larga-2026", rol="recuperacion")
        self.encargada = Usuario.objects.create_user(email="encargada@ejemplo.com", password="clave-enc-larga-2026", rol="encargada")
        mail.outbox.clear()

    def _cliente(self):
        c = Client(enforce_csrf_checks=True)
        c.get("/api/auth/csrf/")
        return c

    def _pedir(self, email):
        c = self._cliente()
        return c.post("/api/auth/codigo/pedir/", {"email": email}, content_type="application/json",
                      HTTP_X_CSRFTOKEN=c.cookies["csrftoken"].value)

    def _confirmar(self, codigo, clave=NUEVA, email=ADMIN):
        c = self._cliente()
        return c.post("/api/auth/codigo/confirmar/",
                      {"email": email, "codigo": codigo, "password": clave, "confirmar": clave},
                      content_type="application/json", HTTP_X_CSRFTOKEN=c.cookies["csrftoken"].value)

    def _codigo_del_correo(self):
        return re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)

    def test_envia_codigo_de_6_digitos_y_cambia_la_clave(self):
        self.assertEqual(self._pedir(ADMIN).status_code, 202)
        self.assertEqual(len(mail.outbox), 1)
        codigo = self._codigo_del_correo()
        self.assertEqual(self._confirmar(codigo).status_code, 204)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.check_password(NUEVA))

    def test_el_codigo_no_se_guarda_en_claro(self):
        self._pedir(ADMIN)
        codigo = self._codigo_del_correo()
        registro = CodigoAcceso.objects.get(usuario=self.admin)
        self.assertNotEqual(registro.codigo_hash, codigo)

    def test_a_la_encargada_no_le_llega_codigo(self):
        self._pedir("encargada@ejemplo.com")
        self.assertEqual(len(mail.outbox), 0)

    def test_tres_intentos_malos_bloquean_el_codigo(self):
        self._pedir(ADMIN)
        codigo = self._codigo_del_correo()
        malo = "000000" if codigo != "000000" else "111111"
        for _ in range(3):
            self.assertEqual(self._confirmar(malo).status_code, 400)
        self.assertEqual(self._confirmar(codigo).status_code, 400)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.check_password("clave-vieja-larga-2026"))

    def test_codigo_vencido_no_sirve(self):
        self._pedir(ADMIN)
        codigo = self._codigo_del_correo()
        CodigoAcceso.objects.update(vence_en=timezone.now() - timedelta(minutes=1))
        self.assertEqual(self._confirmar(codigo).status_code, 400)

    def test_el_codigo_se_usa_una_sola_vez(self):
        self._pedir(ADMIN)
        codigo = self._codigo_del_correo()
        self.assertEqual(self._confirmar(codigo).status_code, 204)
        self.assertEqual(self._confirmar(codigo, clave="otra-clave-larga-2026").status_code, 400)

    def test_el_pedido_responde_igual_exista_o_no_la_cuenta(self):
        existe = self._pedir(ADMIN)
        no_existe = self._pedir("nadie@ejemplo.test")
        self.assertEqual(existe.status_code, no_existe.status_code)
        self.assertEqual(existe.json(), no_existe.json())

    def test_el_codigo_no_se_consume_con_GET_ni_HEAD(self):
        self._pedir(ADMIN)
        codigo = self._codigo_del_correo()
        c = self._cliente()
        self.assertEqual(c.get("/api/auth/codigo/confirmar/").status_code, 405)
        self.assertEqual(c.head("/api/auth/codigo/confirmar/").status_code, 405)
        self.assertEqual(self._confirmar(codigo).status_code, 204)

    def test_un_pedido_nuevo_invalida_el_anterior(self):
        self._pedir(ADMIN)
        primero = self._codigo_del_correo()
        self._pedir(ADMIN)
        segundo = self._codigo_del_correo()
        if primero != segundo:
            self.assertEqual(self._confirmar(primero).status_code, 400)
        self.assertEqual(self._confirmar(segundo).status_code, 204)
