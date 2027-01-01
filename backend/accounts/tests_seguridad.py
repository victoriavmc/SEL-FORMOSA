"""Pruebas de seguridad: hash, límites compartidos, roles, recuperación, auditoría y sesiones."""

import json
from datetime import datetime, timedelta
from io import StringIO
from unittest import mock

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.core.management import call_command
from django.test import Client, TestCase
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from catalog.models import Producto, RegistroAuditoria

from . import auditoria, clave as modulo_clave, limites
from .correo import enviar_enlace_clave
from .models import LimiteIntento, Usuario

PASSWORD = "clave-de-prueba-larga-2026"
NUEVA = "otra-clave-larga-de-prueba-2026"


def _sincrono(usuario, alta):
    """Reemplaza el envío en segundo plano: en las pruebas el correo sale en el mismo hilo."""
    enviar_enlace_clave(usuario, alta=alta)


class CuentasBase(TestCase):
    def setUp(self):
        self.encargada = Usuario.objects.create_user(email="encargada@ejemplo.test", password=PASSWORD, rol="encargada")
        self.recuperacion = Usuario.objects.create_user(
            email="recuperacion@ejemplo.test", password=PASSWORD, rol="recuperacion"
        )
        self.client = Client(enforce_csrf_checks=True)

    def _post(self, ruta, datos=None, cliente=None):
        cliente = cliente or self.client
        cliente.get("/api/auth/csrf/")
        token = cliente.cookies["csrftoken"].value
        return cliente.post(ruta, datos or {}, content_type="application/json", HTTP_X_CSRFTOKEN=token)

    def _login(self, email, password=PASSWORD):
        return self._post("/api/auth/login/", {"email": email, "password": password})


class HasherTests(TestCase):
    def test_argon2id_es_el_hasher_preferido(self):
        hash_nuevo = make_password(PASSWORD)
        self.assertTrue(hash_nuevo.startswith("argon2$argon2id$"), hash_nuevo[:30])
        self.assertTrue(check_password(PASSWORD, hash_nuevo))
        self.assertFalse(check_password("otra", hash_nuevo))

    def test_costos_argon2id_configurados(self):
        from config.hashers import Argon2idHasher

        self.assertEqual(Argon2idHasher.memory_cost, 65536)
        self.assertEqual(Argon2idHasher.time_cost, 3)
        self.assertEqual(Argon2idHasher.parallelism, 2)

    def test_timeout_de_recuperacion_es_900_segundos(self):
        self.assertEqual(settings.PASSWORD_RESET_TIMEOUT, 900)


class LimitesCompartidosTests(CuentasBase):
    def test_login_se_bloquea_por_correo_y_no_depende_de_la_cache(self):
        for _ in range(5):
            self.assertEqual(self._login("encargada@ejemplo.test", "mal").status_code, 401)
        # Aun con la clave correcta, el correo queda bloqueado dentro de la ventana.
        self.assertEqual(self._login("encargada@ejemplo.test").status_code, 429)
        # El contador vive en la base: así lo ven todos los workers.
        self.assertTrue(LimiteIntento.objects.filter(clave__startswith="login_correo:").exists())

    def test_bloqueo_expira_cuando_pasa_la_ventana(self):
        for _ in range(5):
            self._login("encargada@ejemplo.test", "mal")
        LimiteIntento.objects.update(inicio=timezone.now() - timedelta(minutes=16))
        self.assertEqual(self._login("encargada@ejemplo.test").status_code, 200)

    def test_acceso_correcto_reinicia_el_contador_del_correo(self):
        for _ in range(4):
            self._login("encargada@ejemplo.test", "mal")
        self.assertEqual(self._login("encargada@ejemplo.test").status_code, 200)
        self.assertFalse(LimiteIntento.objects.filter(clave=limites.clave("login_correo", "encargada@ejemplo.test")).exists())

    def test_limite_por_ip_no_bloquea_permanentemente(self):
        # Sin proxy confiable, la IP es REMOTE_ADDR del cliente de prueba.
        limite, ventana = limites.LIMITES["login_ip"]
        for _ in range(limite):
            self.assertTrue(limites.permitir("login_ip", "127.0.0.1"))
        self.assertFalse(limites.permitir("login_ip", "127.0.0.1"))
        LimiteIntento.objects.update(inicio=timezone.now() - timedelta(seconds=ventana + 1))
        self.assertTrue(limites.permitir("login_ip", "127.0.0.1"))


class RecuperacionTests(CuentasBase):
    def setUp(self):
        super().setUp()
        self.patch = mock.patch.object(modulo_clave, "programar_envio", _sincrono)
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def test_respuesta_igual_exista_o_no_la_cuenta(self):
        existe = self._post("/api/auth/recuperar/", {"email": "encargada@ejemplo.test"})
        no_existe = self._post("/api/auth/recuperar/", {"email": "nadie@ejemplo.test"})
        self.assertEqual(existe.status_code, 202)
        self.assertEqual(no_existe.status_code, 202)
        self.assertEqual(existe.json(), no_existe.json())

    def test_solo_se_envia_correo_si_la_cuenta_existe(self):
        self._post("/api/auth/recuperar/", {"email": "nadie@ejemplo.test"})
        self.assertEqual(len(mail.outbox), 0)
        self._post("/api/auth/recuperar/", {"email": "encargada@ejemplo.test"})
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("15 minutos", mail.outbox[0].body)

    def test_recuperar_se_limita_por_correo(self):
        for _ in range(3):
            self.assertEqual(self._post("/api/auth/recuperar/", {"email": "encargada@ejemplo.test"}).status_code, 202)
        self.assertEqual(self._post("/api/auth/recuperar/", {"email": "encargada@ejemplo.test"}).status_code, 429)
        self.assertEqual(len(mail.outbox), 3)

    def test_token_vence_a_los_900_segundos(self):
        token = default_token_generator.make_token(self.encargada)
        self.assertTrue(default_token_generator.check_token(self.encargada, token))
        futuro = datetime.now() + timedelta(seconds=901)
        with mock.patch.object(default_token_generator, "_now", return_value=futuro):
            self.assertFalse(default_token_generator.check_token(self.encargada, token))

    def _datos_alta(self):
        return {"correo": self.encargada.email, "nombre": "Ana", "apellido": "Pérez"}

    def _enlace(self):
        # El token depende de last_login: se usa la cuenta tal como quedó en la base.
        self.encargada.refresh_from_db()
        uid = urlsafe_base64_encode(force_bytes(self.encargada.pk))
        return uid, default_token_generator.make_token(self.encargada)

    def test_la_respuesta_de_la_api_no_filtra_el_referrer(self):
        respuesta = self._post("/api/auth/recuperar/", {"email": "nadie@ejemplo.test"})
        self.assertEqual(respuesta["Referrer-Policy"], "no-referrer")

    def test_el_enlace_no_se_consume_con_GET_ni_HEAD(self):
        uid, token = self._enlace()
        c = self._cliente_csrf() if hasattr(self, "_cliente_csrf") else Client()
        self.assertIn(c.get(f"/api/auth/clave/confirmar/").status_code, (404, 405))
        self.assertIn(c.head(f"/api/auth/clave/confirmar/").status_code, (404, 405))
        self.assertTrue(default_token_generator.check_token(self.encargada, token))

    def test_enlace_es_de_un_solo_uso(self):
        uid, token = self._enlace()
        primera = self._post("/api/auth/clave/confirmar/", {"uid": uid, "token": token, "password": NUEVA, "confirmar": NUEVA, **self._datos_alta()})
        self.assertEqual(primera.status_code, 204)
        segunda = self._post("/api/auth/clave/confirmar/", {"uid": uid, "token": token, "password": "otra-mas-larga-2026-x", **self._datos_alta()})
        self.assertEqual(segunda.status_code, 400)

    def test_cambiar_clave_cierra_las_sesiones_anteriores(self):
        sesion = Client(enforce_csrf_checks=True)
        self.assertEqual(self._post("/api/auth/login/", {"email": "encargada@ejemplo.test", "password": PASSWORD}, cliente=sesion).status_code, 200)
        self.assertEqual(sesion.get("/api/auth/me/").status_code, 200)

        uid, token = self._enlace()
        confirmacion = self._post("/api/auth/clave/confirmar/", {"uid": uid, "token": token, "password": NUEVA, "confirmar": NUEVA, **self._datos_alta()})
        self.assertEqual(confirmacion.status_code, 204, confirmacion.content)
        self.encargada.refresh_from_db()
        self.assertTrue(self.encargada.check_password(NUEVA))

        self.assertIn(sesion.get("/api/auth/me/").status_code, (401, 403))

    def test_abrir_el_enlace_no_cambia_la_clave(self):
        uid, token = self._enlace()
        self.client.get(f"/clave/{uid}/{token}")
        self.encargada.refresh_from_db()
        self.assertTrue(self.encargada.check_password(PASSWORD))


class RolesTests(CuentasBase):
    def test_cuenta_sin_rol_no_ingresa(self):
        Usuario.objects.create_user(email="sinrol@ejemplo.test", password=PASSWORD)
        self.assertEqual(self._login("sinrol@ejemplo.test").status_code, 401)

    def test_recuperacion_no_entra_al_panel_de_productos(self):
        self._login("recuperacion@ejemplo.test")
        self.assertEqual(self.client.get("/api/admin/productos/").status_code, 403)
        self.assertEqual(self.client.get("/api/admin/papelera/").status_code, 403)
        self.assertEqual(self.client.get("/api/admin/precios/sugerir/?lista=9500").status_code, 403)
        self.assertEqual(self._post("/api/admin/exportar-pdf/", {"todos": True}).status_code, 403)

    def test_encargada_no_entra_a_recuperacion(self):
        self._login("encargada@ejemplo.test")
        self.assertEqual(self.client.get("/api/recuperacion/cuentas/").status_code, 403)

    def test_visitante_no_entra_a_ninguna_ruta_privada(self):
        anonimo = Client()
        for ruta in ["/api/admin/productos/", "/api/recuperacion/cuentas/", "/api/admin/exportar-pdf/"]:
            self.assertIn(anonimo.get(ruta).status_code, (401, 403), ruta)

class AuditoriaTests(CuentasBase):
    def _registro_con_antiguedad(self, dias_exactos):
        ahora = timezone.now()
        registro = RegistroAuditoria.objects.create(accion="prueba")
        RegistroAuditoria.objects.filter(pk=registro.pk).update(creado_en=ahora - timedelta(days=dias_exactos))
        return registro, ahora

    def test_purga_borra_31_dias_y_conserva_29(self):
        viejo, ahora = self._registro_con_antiguedad(31)
        reciente, _ = self._registro_con_antiguedad(29)
        auditoria.purgar(ahora=ahora)
        self.assertFalse(RegistroAuditoria.objects.filter(pk=viejo.pk).exists())
        self.assertTrue(RegistroAuditoria.objects.filter(pk=reciente.pk).exists())

    def test_limite_exacto_de_30_dias(self):
        registro, ahora = self._registro_con_antiguedad(30)
        auditoria.purgar(ahora=ahora)
        self.assertTrue(RegistroAuditoria.objects.filter(pk=registro.pk).exists())
        auditoria.purgar(ahora=ahora + timedelta(seconds=1))
        self.assertFalse(RegistroAuditoria.objects.filter(pk=registro.pk).exists())

    def test_acceso_se_audita_sin_datos_sensibles(self):
        self._login("encargada@ejemplo.test", "clave-equivocada-xyz")
        self._login("encargada@ejemplo.test")
        texto = json.dumps(list(RegistroAuditoria.objects.values("accion", "detalle")), default=str)
        self.assertIn("acceso_fallido", texto)
        self.assertIn('"acceso"', texto)
        for prohibido in ["encargada@ejemplo.test", PASSWORD, "clave-equivocada", "token", "/clave/"]:
            self.assertNotIn(prohibido, texto)

    def test_mantenimiento_no_borra_productos_ni_cuentas(self):
        Producto.objects.create(nombre="Cloro", presentacion="1 kg", foto="productos/x.webp", precio_lista=9500, estado="publicado")
        cuentas = Usuario.objects.count()
        call_command("mantenimiento_sel", stdout=StringIO())
        self.assertEqual(Producto.objects.count(), 1)
        self.assertEqual(Usuario.objects.count(), cuentas)


class SesionTests(CuentasBase):
    def test_login_guarda_el_momento_de_ingreso(self):
        self._login("encargada@ejemplo.test")
        self.assertIn("ingreso_en", self.client.session)
