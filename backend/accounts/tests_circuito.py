"""Circuito completo de altas, invitaciones, permisos y remitente (sin correos reales)."""

from datetime import datetime, timedelta
from email.utils import parseaddr
from io import StringIO
from unittest import mock

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import Client, TestCase, override_settings
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from catalog.models import Producto

from . import clave as modulo_clave
from .correo import enviar_enlace_clave
from .models import Usuario

PASSWORD = "clave-de-prueba-larga-2026"


def _sincrono(usuario, alta):
    enviar_enlace_clave(usuario, alta=alta)


class CircuitoTests(TestCase):
    def setUp(self):
        self.patch = mock.patch.object(modulo_clave, "programar_envio", _sincrono)
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def _alta(self, email, rol):
        call_command("crear_usuario", email, "--rol", rol, stdout=StringIO())
        return Usuario.objects.get(email=email)

    def test_alta_no_deja_contrasena_utilizable_ni_predeterminada(self):
        usuario = self._alta("encargada@ejemplo.com", "encargada")
        self.assertFalse(usuario.has_usable_password())
        self.assertFalse(Client().post("/api/auth/login/", {"email": usuario.email, "password": ""}, content_type="application/json").status_code == 200)

    def test_no_se_duplican_cuentas_ni_se_cambian_roles(self):
        self._alta("administracion@ejemplo.com", "recuperacion")
        with self.assertRaises(CommandError):
            call_command("crear_usuario", "administracion@ejemplo.com", "--rol", "encargada", stdout=StringIO())
        self.assertEqual(Usuario.objects.get(email="administracion@ejemplo.com").rol, "recuperacion")
        self.assertEqual(Usuario.objects.filter(email="administracion@ejemplo.com").count(), 1)

    def test_invitacion_vencida_permite_pedir_un_enlace_nuevo(self):
        usuario = self._alta("encargada@ejemplo.com", "encargada")
        vieja = default_token_generator.make_token(usuario)
        uid = urlsafe_base64_encode(force_bytes(usuario.pk))
        mail.outbox.clear()

        with mock.patch.object(default_token_generator, "_now", return_value=datetime.now() + timedelta(seconds=901)):
            vencida = Client(enforce_csrf_checks=True)
            vencida.get("/api/auth/csrf/")
            token_csrf = vencida.cookies["csrftoken"].value
            respuesta = vencida.post("/api/auth/clave/confirmar/", {"uid": uid, "token": vieja, "password": "nueva-clave-larga-2026", "confirmar": "nueva-clave-larga-2026", "nombre": "Ana", "apellido": "Pérez"},
                                     content_type="application/json", HTTP_X_CSRFTOKEN=token_csrf)
            self.assertEqual(respuesta.status_code, 400)
            # Pedir un enlace nuevo es posible y el correo es de alta (la cuenta todavía no tiene contraseña).
            pedido = Client(enforce_csrf_checks=True)
            pedido.get("/api/auth/csrf/")
            pedido.post("/api/auth/recuperar/", {"email": usuario.email}, content_type="application/json",
                        HTTP_X_CSRFTOKEN=pedido.cookies["csrftoken"].value)

        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Activá tu cuenta", mail.outbox[0].subject)
        nuevo = mail.outbox[0].body.split("/clave/")[1].split()[0]
        uid_nuevo, token_nuevo = nuevo.split("/")
        self.assertEqual(uid_nuevo, uid)
        confirmar = Client(enforce_csrf_checks=True)
        confirmar.get("/api/auth/csrf/")
        ok = confirmar.post("/api/auth/clave/confirmar/", {"uid": uid, "token": token_nuevo, "password": "nueva-clave-larga-2026", "confirmar": "nueva-clave-larga-2026", "nombre": "Ana", "apellido": "Pérez"},
                            content_type="application/json", HTTP_X_CSRFTOKEN=confirmar.cookies["csrftoken"].value)
        self.assertEqual(ok.status_code, 204)
        usuario.refresh_from_db()
        self.assertTrue(usuario.check_password("nueva-clave-larga-2026"))

    def test_remitente_con_formato_compatible(self):
        with override_settings(DEFAULT_FROM_EMAIL="SEL <administracion@ejemplo.com>"):
            nombre, correo = parseaddr(settings.DEFAULT_FROM_EMAIL)
        self.assertEqual((nombre, correo), ("SEL", "administracion@ejemplo.com"))

    def test_las_pruebas_no_envian_correo_real(self):
        self.assertEqual(settings.EMAIL_BACKEND, "django.core.mail.backends.locmem.EmailBackend")


class MatrizPermisosTests(TestCase):
    PASSWORD = PASSWORD

    def setUp(self):
        Usuario.objects.create_user(email="encargada@ejemplo.com", password=PASSWORD, rol="encargada")
        Usuario.objects.create_user(email="administracion@ejemplo.com", password=PASSWORD, rol="recuperacion")
        self.producto = Producto.objects.create(nombre="Cloro", presentacion="1 kg", foto="productos/c.webp", precio_lista=9500, estado="borrador")

    def _cliente(self, email):
        cliente = Client(enforce_csrf_checks=True)
        cliente.get("/api/auth/csrf/")
        token = cliente.cookies["csrftoken"].value
        assert cliente.post("/api/auth/login/", {"email": email, "password": PASSWORD}, content_type="application/json",
                            HTTP_X_CSRFTOKEN=token).status_code == 200
        return cliente

    def _post(self, cliente, ruta, datos=None):
        return cliente.post(ruta, datos or {}, content_type="application/json", HTTP_X_CSRFTOKEN=cliente.cookies["csrftoken"].value)

    def test_encargada_administra_productos_precios_ofertas_estados_y_pdf(self):
        c = self._cliente("encargada@ejemplo.com")
        self.assertEqual(c.get("/api/admin/productos/").status_code, 200)
        self.assertEqual(c.get("/api/admin/precios/sugerir/?lista=9500").status_code, 200)
        for accion in ["publicar", "pausar", "borrador", "eliminar", "restaurar"]:
            self.assertEqual(self._post(c, f"/api/admin/productos/{self.producto.pk}/{accion}/").status_code, 200, accion)
        self.assertEqual(self._post(c, "/api/admin/exportar-pdf/", {"todos": True}).status_code, 400)  # sin publicados
        self.assertEqual(c.get("/api/recuperacion/cuentas/").status_code, 403)

    def test_recuperacion_no_administra_productos_ni_precios(self):
        c = self._cliente("administracion@ejemplo.com")
        self.assertEqual(c.get("/api/admin/productos/").status_code, 403)
        self.assertEqual(c.get("/api/admin/papelera/").status_code, 403)
        self.assertEqual(c.get("/api/admin/precios/sugerir/?lista=9500").status_code, 403)
        self.assertEqual(self._post(c, f"/api/admin/productos/{self.producto.pk}/publicar/").status_code, 403)
        self.assertEqual(self._post(c, f"/api/admin/productos/{self.producto.pk}/eliminar/").status_code, 403)
        self.assertEqual(self._post(c, "/api/admin/exportar-pdf/", {"todos": True}).status_code, 403)

    def test_recuperacion_no_puede_fijar_contrasenas_ajenas(self):
        # Ningún endpoint acepta un correo para cambiar una contraseña: solo el token de cada cuenta.
        c = self._cliente("administracion@ejemplo.com")
        for ruta in ["/api/auth/clave/confirmar/", "/api/admin/usuarios/"]:
            respuesta = self._post(c, ruta, {"email": "encargada@ejemplo.com", "password": "otra-clave-larga-2026"})
            self.assertIn(respuesta.status_code, (400, 404), ruta)
        encargada = Usuario.objects.get(email="encargada@ejemplo.com")
        self.assertTrue(encargada.check_password(PASSWORD))


class DatosAltaTests(TestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(email="encargada@ejemplo.com", password=None, rol="encargada")

    def _confirmar(self, correo="encargada@ejemplo.com", nombre="Ana", apellido="Pérez"):
        uid = urlsafe_base64_encode(force_bytes(self.usuario.pk))
        token = default_token_generator.make_token(self.usuario)
        cliente = Client(enforce_csrf_checks=True)
        cliente.get("/api/auth/csrf/")
        return cliente.post("/api/auth/clave/confirmar/",
                            {"uid": uid, "token": token, "password": "clave-nueva-larga-2026", "confirmar": "clave-nueva-larga-2026", "correo": correo,
                             "nombre": nombre, "apellido": apellido},
                            content_type="application/json", HTTP_X_CSRFTOKEN=cliente.cookies["csrftoken"].value)

    def test_nombre_y_apellido_son_obligatorios(self):
        self.assertEqual(self._confirmar(nombre="").status_code, 400)
        self.assertEqual(self._confirmar(apellido="  ").status_code, 400)
        self.usuario.refresh_from_db()
        self.assertFalse(self.usuario.has_usable_password())

    def test_con_datos_completos_guarda_nombre_apellido_y_contrasena(self):
        self.assertEqual(self._confirmar().status_code, 204)
        self.usuario.refresh_from_db()
        self.assertEqual((self.usuario.nombre, self.usuario.apellido), ("Ana", "Pérez"))
        self.assertTrue(self.usuario.check_password("clave-nueva-larga-2026"))


class RestablecerSinDatosTests(TestCase):
    def test_cuenta_activada_restablece_solo_con_la_clave(self):
        usuario = Usuario.objects.create_user(email="administracion@ejemplo.com", password="clave-vieja-larga-2026", rol="recuperacion",
                                              nombre="Ana", apellido="Pérez")
        uid = urlsafe_base64_encode(force_bytes(usuario.pk))
        token = default_token_generator.make_token(usuario)
        cliente = Client(enforce_csrf_checks=True)
        cliente.get("/api/auth/csrf/")
        respuesta = cliente.post("/api/auth/clave/confirmar/",
                                 {"uid": uid, "token": token, "password": "clave-nueva-larga-2026", "confirmar": "clave-nueva-larga-2026"},
                                 content_type="application/json", HTTP_X_CSRFTOKEN=cliente.cookies["csrftoken"].value)
        self.assertEqual(respuesta.status_code, 204)
        usuario.refresh_from_db()
        self.assertTrue(usuario.check_password("clave-nueva-larga-2026"))
        self.assertEqual((usuario.nombre, usuario.apellido), ("Ana", "Pérez"))
