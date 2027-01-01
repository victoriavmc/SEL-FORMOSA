import re
from io import StringIO

from django.contrib.auth.hashers import identify_hasher
from django.core import mail
from django.core.management import call_command
from django.test import Client, TestCase

from accounts.correo import enviar_enlace_clave
from accounts.models import Usuario

PASSWORD = "clave-de-prueba-larga-2026"


class AuthTests(TestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(email="operadora@ejemplo.test", password=PASSWORD, rol="encargada")
        self.client = Client(enforce_csrf_checks=True)

    def _csrf(self):
        self.client.get("/api/auth/csrf/")
        return self.client.cookies["csrftoken"].value

    def _login(self, email="operadora@ejemplo.test", password=PASSWORD):
        token = self._csrf()
        return self.client.post(
            "/api/auth/login/",
            {"email": email, "password": password},
            content_type="application/json",
            HTTP_X_CSRFTOKEN=token,
        )

    def test_login_correcto_inicia_sesion_y_devuelve_el_usuario(self):
        respuesta = self._login(email="  Operadora@Ejemplo.TEST ")
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json(), {"email": "operadora@ejemplo.test", "rol": "encargada", "nombre": "", "apellido": "", "must_change_password": False})
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 200)

    def test_login_incorrecto_no_revela_si_el_correo_existe(self):
        con_clave_mala = self._login(password="otra-clave-incorrecta-1")
        cuenta_inexistente = self._login(email="nadie@ejemplo.test")
        self.assertEqual(con_clave_mala.status_code, 401)
        self.assertEqual(cuenta_inexistente.status_code, 401)
        self.assertEqual(con_clave_mala.json(), cuenta_inexistente.json())

    def test_cuenta_inactiva_no_puede_entrar(self):
        self.usuario.is_active = False
        self.usuario.save()
        self.assertEqual(self._login().status_code, 401)

    def test_login_sin_token_csrf_es_rechazado(self):
        self.client.get("/api/auth/csrf/")
        respuesta = self.client.post(
            "/api/auth/login/",
            {"email": "operadora@ejemplo.test", "password": PASSWORD},
            content_type="application/json",
        )
        self.assertEqual(respuesta.status_code, 403)

    def test_endpoint_privado_requiere_sesion(self):
        self.assertIn(self.client.get("/api/auth/me/").status_code, (401, 403))

    def test_logout_invalida_la_sesion(self):
        self._login()
        token = self.client.cookies["csrftoken"].value
        respuesta = self.client.post(
            "/api/auth/logout/", content_type="application/json", HTTP_X_CSRFTOKEN=token
        )
        self.assertEqual(respuesta.status_code, 204)
        self.assertIn(self.client.get("/api/auth/me/").status_code, (401, 403))

    def test_limite_de_intentos_de_login(self):
        for _ in range(10):
            self._login(password="incorrecta-muy-larga-1")
        self.assertEqual(self._login(password="incorrecta-muy-larga-1").status_code, 429)

    def test_la_contrasena_se_guarda_con_argon2(self):
        self.assertEqual(identify_hasher(self.usuario.password).algorithm, "argon2")
        self.assertNotIn(PASSWORD, self.usuario.password)

    def test_respuestas_de_api_no_se_guardan_en_cache(self):
        respuesta = self.client.get("/api/auth/csrf/")
        self.assertEqual(respuesta.status_code, 204)
        self.assertIn("default-src 'none'", respuesta["Content-Security-Policy"])
        self.assertEqual(respuesta["X-Frame-Options"], "DENY")
        me = self.client.get("/api/auth/me/")
        self.assertEqual(me["Cache-Control"], "no-store")


class ClavePorCorreoTests(TestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(email="duena@ejemplo.test", password=None, rol="encargada")
        self.client = Client(enforce_csrf_checks=True)

    def _csrf(self):
        self.client.get("/api/auth/csrf/")
        return self.client.cookies["csrftoken"].value

    def _uid_y_token_del_correo(self):
        cuerpo = mail.outbox[-1].body
        coincidencia = re.search(r"/clave/([^/\s]+)/([^/\s]+)", cuerpo)
        self.assertIsNotNone(coincidencia, "el correo debe traer el enlace")
        return coincidencia.group(1), coincidencia.group(2)

    def _confirmar(self, uid, token, password="clave-nueva-larga-2026"):
        return self.client.post(
            "/api/auth/clave/confirmar/",
            {"uid": uid, "token": token, "password": password, "confirmar": password, "correo": self.usuario.email,
             "nombre": "Ana", "apellido": "Pérez"},
            content_type="application/json",
            HTTP_X_CSRFTOKEN=self._csrf(),
        )

    def test_crear_usuario_envia_correo_y_no_pide_contrasena(self):
        mail.outbox = []
        call_command("crear_usuario", "nueva@ejemplo.test", "--rol", "encargada", stdout=StringIO())
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/clave/", mail.outbox[0].body)
        self.assertFalse(Usuario.objects.get(email="nueva@ejemplo.test").has_usable_password())

    def test_recuperar_responde_igual_exista_o_no_la_cuenta(self):
        mail.outbox = []
        token = self._csrf()
        existe = self.client.post(
            "/api/auth/recuperar/", {"email": "duena@ejemplo.test"},
            content_type="application/json", HTTP_X_CSRFTOKEN=token,
        )
        no_existe = self.client.post(
            "/api/auth/recuperar/", {"email": "nadie@ejemplo.test"},
            content_type="application/json", HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(existe.status_code, 202)
        self.assertEqual(existe.json(), no_existe.json())
        self.assertEqual(len(mail.outbox), 1, "solo se envía correo a cuentas existentes")

    def test_confirmar_clave_con_enlace_valido_permite_entrar(self):
        enviar_enlace_clave(self.usuario, alta=True)
        uid, token = self._uid_y_token_del_correo()
        respuesta = self._confirmar(uid, token)
        self.assertEqual(respuesta.status_code, 204)
        self.usuario.refresh_from_db()
        self.assertTrue(self.usuario.check_password("clave-nueva-larga-2026"))

    def test_el_enlace_es_de_un_solo_uso(self):
        enviar_enlace_clave(self.usuario, alta=True)
        uid, token = self._uid_y_token_del_correo()
        self.assertEqual(self._confirmar(uid, token).status_code, 204)
        self.assertEqual(self._confirmar(uid, token, "otra-clave-larga-2026").status_code, 400)

    def test_token_alterado_es_rechazado(self):
        enviar_enlace_clave(self.usuario, alta=True)
        uid, token = self._uid_y_token_del_correo()
        respuesta = self._confirmar(uid, token[:-2] + "xx")
        self.assertEqual(respuesta.status_code, 400)
        self.usuario.refresh_from_db()
        self.assertFalse(self.usuario.has_usable_password())

    def test_clave_debil_es_rechazada(self):
        enviar_enlace_clave(self.usuario, alta=True)
        uid, token = self._uid_y_token_del_correo()
        respuesta = self._confirmar(uid, token, password="12345678901")
        self.assertEqual(respuesta.status_code, 400)
