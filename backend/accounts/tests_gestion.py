"""Gestión de accesos: estados, acciones permitidas, contraseña temporal y cambio obligatorio."""

from datetime import timedelta
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.test import Client, TestCase
from django.utils import timezone

from catalog.models import Producto

from .models import Usuario

PASSWORD = "clave-de-prueba-larga-2026"
NUEVA_TEMPORAL = "temporal-segura-2026-xyz"


class GestionBase(TestCase):
    def setUp(self):
        self.admin = Usuario.objects.create_user(email="administracion@ejemplo.com", password=PASSWORD, rol="recuperacion")
        self.encargada = Usuario.objects.create_user(email="encargada-demo@ejemplo.com", password=None, rol="encargada",
                                                     nombre="Ana", apellido="Pérez")
        self.cliente = Client(enforce_csrf_checks=True)

    def _login(self, email=None, password=PASSWORD):
        self.cliente.get("/api/auth/csrf/")
        return self.cliente.post("/api/auth/login/", {"email": email or self.admin.email, "password": password},
                                 content_type="application/json", HTTP_X_CSRFTOKEN=self.cliente.cookies["csrftoken"].value)

    def _post(self, ruta, datos=None, cliente=None):
        c = cliente or self.cliente
        c.get("/api/auth/csrf/")
        return c.post(ruta, datos or {}, content_type="application/json", HTTP_X_CSRFTOKEN=c.cookies["csrftoken"].value)

    def _cuenta(self, usuario=None):
        usuario = usuario or self.encargada
        return next(c for c in self.cliente.get("/api/recuperacion/cuentas/").json() if c["id"] == usuario.pk)


class EstadosYAccionesTests(GestionBase):
    def test_lista_muestra_datos_completos_sin_enmascarar(self):
        self._login()
        cuenta = self._cuenta()
        self.assertEqual(cuenta["correo"], "encargada-demo@ejemplo.com")
        self.assertEqual((cuenta["nombre"], cuenta["apellido"]), ("Ana", "Pérez"))
        self.assertEqual(cuenta["rol"], "Encargada de productos")
        self.assertEqual(cuenta["estado"], "activa")
        self.assertEqual(cuenta["activacion"], "pendiente")
        self.assertIsNone(cuenta["ultimo_acceso"])

    def test_cuenta_pendiente_solo_ofrece_reenviar_invitacion(self):
        self._login()
        self.assertEqual(self._cuenta()["acciones"], ["reenviar_invitacion"])

    def test_cuenta_activada_ofrece_recuperacion_temporal_y_cambio_obligatorio(self):
        self.encargada.set_password("clave-encargada-larga-2026")
        self.encargada.save()
        self._login()
        self.assertEqual(self._cuenta()["acciones"], ["enviar_recuperacion", "clave_temporal", "exigir_cambio"])

    def test_cuenta_con_cambio_pendiente_no_repite_la_accion(self):
        self.encargada.set_password("clave-encargada-larga-2026")
        self.encargada.must_change_password = True
        self.encargada.save()
        self._login()
        self.assertNotIn("exigir_cambio", self._cuenta()["acciones"])

    def test_accion_fuera_de_estado_se_rechaza(self):
        self._login()
        respuesta = self._post(f"/api/recuperacion/cuentas/{self.encargada.pk}/clave-temporal/",
                               {"clave": NUEVA_TEMPORAL, "confirmar": NUEVA_TEMPORAL, "clave_admin": PASSWORD})
        self.assertEqual(respuesta.status_code, 409)

    def test_el_administrador_no_ve_contrasenas(self):
        self._login()
        texto = self.cliente.get("/api/recuperacion/cuentas/").content.decode()
        self.assertNotIn("password", texto)
        self.assertNotIn("pbkdf2", texto.lower())
        self.assertNotIn("argon2", texto.lower())


class InvitacionTests(GestionBase):
    def test_reenviar_invitacion_envia_y_no_duplica_la_cuenta(self):
        self._login()
        mail.outbox.clear()
        self.assertEqual(self._post(f"/api/recuperacion/cuentas/{self.encargada.pk}/reenviar-invitacion/",
                                    {"confirmar": True}).status_code, 200)
        self.assertEqual([m.to for m in mail.outbox], [["encargada-demo@ejemplo.com"]])
        self.assertEqual(Usuario.objects.filter(email=self.encargada.email).count(), 1)
        self.assertFalse(Usuario.objects.get(pk=self.encargada.pk).has_usable_password())

    def test_invitacion_vencida_se_puede_reenviar(self):
        self._login()
        mail.outbox.clear()
        self.assertEqual(self._post(f"/api/recuperacion/cuentas/{self.encargada.pk}/reenviar-invitacion/",
                                    {"confirmar": True}).status_code, 200)
        self.assertEqual(len(mail.outbox), 1)

    def test_reenviar_requiere_confirmacion(self):
        self._login()
        self.assertEqual(self._post(f"/api/recuperacion/cuentas/{self.encargada.pk}/reenviar-invitacion/").status_code, 400)
        self.assertEqual(len(mail.outbox), 0)


class ClaveTemporalTests(GestionBase):
    def setUp(self):
        super().setUp()
        self.encargada.set_password("clave-encargada-larga-2026")
        self.encargada.save()
        self.sesion_encargada = Client(enforce_csrf_checks=True)
        self._post("/api/auth/login/", {"email": self.encargada.email, "password": "clave-encargada-larga-2026"},
                   cliente=self.sesion_encargada)
        self._login()

    def _temporal(self, **extra):
        datos = {"clave": NUEVA_TEMPORAL, "confirmar": NUEVA_TEMPORAL, "clave_admin": PASSWORD, **extra}
        return self._post(f"/api/recuperacion/cuentas/{self.encargada.pk}/clave-temporal/", datos)

    def test_requiere_la_contrasena_del_administrador(self):
        self.assertEqual(self._temporal(clave_admin="incorrecta").status_code, 403)
        self.encargada.refresh_from_db()
        self.assertFalse(self.encargada.must_change_password)

    def test_requiere_confirmacion_coincidente(self):
        self.assertEqual(self._temporal(confirmar="otra-clave-distinta-2026").status_code, 400)

    def test_guarda_hash_marca_cambio_y_vencimiento_de_24_horas(self):
        self.assertEqual(self._temporal().status_code, 200)
        self.encargada.refresh_from_db()
        self.assertTrue(self.encargada.check_password(NUEVA_TEMPORAL))
        self.assertNotEqual(self.encargada.password, NUEVA_TEMPORAL)
        self.assertTrue(self.encargada.must_change_password)
        vence = self.encargada.clave_temporal_vence_en - timezone.now()
        self.assertTrue(timedelta(hours=23, minutes=59) < vence <= timedelta(hours=24))

    def test_invalida_clave_anterior_sesiones_y_enlaces(self):
        enlace_token = default_token_generator.make_token(self.encargada)
        self.assertEqual(self.sesion_encargada.get("/api/auth/me/").status_code, 200)
        self._temporal()
        self.encargada.refresh_from_db()
        self.assertFalse(self.encargada.check_password("clave-encargada-larga-2026"))
        self.assertFalse(default_token_generator.check_token(self.encargada, enlace_token))
        self.assertIn(self.sesion_encargada.get("/api/auth/me/").status_code, (401, 403))

    def test_avisa_por_correo_sin_incluir_la_contrasena(self):
        mail.outbox.clear()
        self._temporal()
        self.assertEqual(len(mail.outbox), 1)
        cuerpo = mail.outbox[0].body + "".join(a.content if isinstance(a.content, str) else "" for a in [])
        self.assertNotIn(NUEVA_TEMPORAL, cuerpo)
        self.assertNotIn(NUEVA_TEMPORAL, mail.outbox[0].alternatives[0][0])

    def test_la_encargada_con_clave_temporal_queda_bloqueada_del_panel(self):
        self._temporal()
        self.assertEqual(self._post("/api/auth/login/", {"email": self.encargada.email, "password": NUEVA_TEMPORAL}, cliente=Client(enforce_csrf_checks=True)).status_code, 200)
        nueva = Client(enforce_csrf_checks=True)
        self._post("/api/auth/login/", {"email": self.encargada.email, "password": NUEVA_TEMPORAL}, cliente=nueva)
        self.assertEqual(nueva.get("/api/admin/productos/").status_code, 403)
        self.assertEqual(nueva.get("/api/auth/me/").json()["must_change_password"], True)

    def test_temporal_vencida_no_permite_ingresar(self):
        self._temporal()
        self.encargada.refresh_from_db()
        self.encargada.clave_temporal_vence_en = timezone.now() - timedelta(minutes=1)
        self.encargada.save()
        respuesta = self._post("/api/auth/login/", {"email": self.encargada.email, "password": NUEVA_TEMPORAL},
                               cliente=Client(enforce_csrf_checks=True))
        self.assertEqual(respuesta.status_code, 403)

    def test_exigir_cambio_marca_la_cuenta(self):
        self.assertEqual(self._post(f"/api/recuperacion/cuentas/{self.encargada.pk}/exigir-cambio/",
                                    {"confirmar": True}).status_code, 200)
        self.encargada.refresh_from_db()
        self.assertTrue(self.encargada.must_change_password)
        self.assertTrue(self.encargada.check_password("clave-encargada-larga-2026"))


class CambioObligatorioTests(GestionBase):
    def setUp(self):
        super().setUp()
        self.encargada.set_password(NUEVA_TEMPORAL)
        self.encargada.must_change_password = True
        self.encargada.clave_temporal_vence_en = timezone.now() + timedelta(hours=24)
        self.encargada.save()
        self.cliente_enc = Client(enforce_csrf_checks=True)
        self._post("/api/auth/login/", {"email": self.encargada.email, "password": NUEVA_TEMPORAL}, cliente=self.cliente_enc)

    def _cambiar(self, **extra):
        datos = {"actual": NUEVA_TEMPORAL, "nueva": "nueva-definitiva-larga-2026", "confirmar": "nueva-definitiva-larga-2026", **extra}
        return self._post("/api/auth/cambiar-clave/", datos, cliente=self.cliente_enc)

    def test_no_puede_usar_productos_hasta_cambiar_la_clave(self):
        self.assertEqual(self.cliente_enc.get("/api/admin/productos/").status_code, 403)
        self.assertEqual(self.cliente_enc.get("/api/admin/exportar-pdf/").status_code, 403)

    def test_la_nueva_clave_debe_ser_distinta_de_la_temporal(self):
        self.assertEqual(self._cambiar(nueva=NUEVA_TEMPORAL, confirmar=NUEVA_TEMPORAL).status_code, 400)

    def test_la_actual_debe_ser_correcta(self):
        self.assertEqual(self._cambiar(actual="otra-equivocada-2026").status_code, 400)

    def test_cambio_correcto_desactiva_el_cambio_cierra_sesion_y_avisa(self):
        mail.outbox.clear()
        self.assertEqual(self._cambiar().status_code, 204)
        self.encargada.refresh_from_db()
        self.assertFalse(self.encargada.must_change_password)
        self.assertIsNone(self.encargada.clave_temporal_vence_en)
        self.assertTrue(self.encargada.check_password("nueva-definitiva-larga-2026"))
        self.assertFalse(self.encargada.check_password(NUEVA_TEMPORAL))
        self.assertIn(self.cliente_enc.get("/api/auth/me/").status_code, (401, 403))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Cambiaste tu contraseña", mail.outbox[0].subject)

    def test_la_temporal_ya_no_sirve_tras_el_cambio(self):
        self._cambiar()
        respuesta = self._post("/api/auth/login/", {"email": self.encargada.email, "password": NUEVA_TEMPORAL},
                               cliente=Client(enforce_csrf_checks=True))
        self.assertEqual(respuesta.status_code, 401)

    def test_administrador_cambia_su_propia_clave(self):
        self._login()
        respuesta = self._post("/api/auth/cambiar-clave/", {"actual": PASSWORD, "nueva": "admin-nueva-larga-2026",
                                                            "confirmar": "admin-nueva-larga-2026"})
        self.assertEqual(respuesta.status_code, 204)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.check_password("admin-nueva-larga-2026"))


class ProductosPublicosTests(GestionBase):
    def test_borrador_y_pausado_no_aparecen_en_publico(self):
        Producto.objects.create(nombre="Borrador", presentacion="1", foto="x.webp", precio_lista=100, estado="borrador")
        Producto.objects.create(nombre="Pausado", presentacion="1", foto="x.webp", precio_lista=100, estado="pausado")
        self.assertEqual(Client().get("/api/publico/productos/").json(), [])


class ContactarAdministracionTests(GestionBase):
    def setUp(self):
        super().setUp()
        self.encargada.set_password("clave-encargada-larga-2026")
        self.encargada.nombre = "Ana"
        self.encargada.save()
        self.cliente_enc = Client(enforce_csrf_checks=True)
        self._post("/api/auth/login/", {"email": self.encargada.email, "password": "clave-encargada-larga-2026"}, cliente=self.cliente_enc)

    def test_envia_correo_a_la_administracion_sin_datos_sensibles(self):
        mail.outbox.clear()
        respuesta = self._post("/api/auth/contactar-administracion/", {}, cliente=self.cliente_enc)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["administracion@ejemplo.com"])
        self.assertIn("Ana", mail.outbox[0].body)
        self.assertNotIn("clave-encargada", mail.outbox[0].body)

    def test_tiene_limite_de_envios(self):
        for _ in range(3):
            self.assertEqual(self._post("/api/auth/contactar-administracion/", {}, cliente=self.cliente_enc).status_code, 200)
        self.assertEqual(self._post("/api/auth/contactar-administracion/", {}, cliente=self.cliente_enc).status_code, 429)

    def test_la_administracion_no_puede_contactarse_a_si_misma(self):
        self._login()
        self.assertEqual(self._post("/api/auth/contactar-administracion/", {}).status_code, 403)

    def test_visitante_no_puede_contactar(self):
        self.assertIn(Client().post("/api/auth/contactar-administracion/", {}, content_type="application/json").status_code, (401, 403))
