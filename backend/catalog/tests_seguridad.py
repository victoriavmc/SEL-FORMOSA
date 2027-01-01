"""Pruebas del catálogo: PDF bajo demanda, permisos de exportación y limpieza de fotos."""

import os
import shutil
import tempfile
from io import BytesIO
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, TransactionTestCase, override_settings
from PIL import Image

from accounts.models import Usuario

from . import pdf, servicios
from .models import Producto

PASSWORD = "clave-de-prueba-larga-2026"


def _imagen(ancho=900, alto=900):
    buffer = BytesIO()
    Image.new("RGB", (ancho, alto), (30, 120, 200)).save(buffer, "JPEG")
    return buffer.getvalue()


def _archivos(carpeta):
    return sorted(
        os.path.join(raiz, nombre) for raiz, _, nombres in os.walk(carpeta) for nombre in nombres
    )


@override_settings(MEDIA_ROOT=tempfile.mkdtemp(), FOTO_LADO_MINIMO=600)
class CatalogoBase(TestCase):
    def setUp(self):
        self.encargada = Usuario.objects.create_user(email="encargada@ejemplo.test", password=PASSWORD, rol="encargada")
        self.recuperacion = Usuario.objects.create_user(
            email="recuperacion@ejemplo.test", password=PASSWORD, rol="recuperacion"
        )
        self.client = Client(enforce_csrf_checks=True)

    def tearDown(self):
        from django.conf import settings

        shutil.rmtree(settings.MEDIA_ROOT, ignore_errors=True)

    def _login(self, email):
        self.client.get("/api/auth/csrf/")
        token = self.client.cookies["csrftoken"].value
        self.client.post(
            "/api/auth/login/", {"email": email, "password": PASSWORD}, content_type="application/json", HTTP_X_CSRFTOKEN=token
        )
        return self.client.cookies["csrftoken"].value

    def _producto(self, nombre, estado, ruta=None):
        return Producto.objects.create(
            nombre=nombre,
            presentacion="1 kg",
            foto=ruta or f"productos/{nombre}.webp",
            precio_lista=9500,
            estado=estado,
        )

    def _exportar(self, datos):
        token = self.client.cookies["csrftoken"].value
        return self.client.post("/api/admin/exportar-pdf/", datos, content_type="application/json", HTTP_X_CSRFTOKEN=token)


class ExportarPdfTests(CatalogoBase):
    def setUp(self):
        super().setUp()
        self._login("encargada@ejemplo.test")
        self.publicado = self._producto("Cloro", Producto.Estado.PUBLICADO)
        self.pausado = self._producto("Alguicida", Producto.Estado.PAUSADO)
        self.papelera = self._producto("Viejo", Producto.Estado.ELIMINADO)

    def _capturar(self):
        """Espía el generador para ver qué productos recibió, sin parsear el PDF."""
        return mock.patch("catalog.pdf.generar", wraps=pdf.generar)

    def test_devuelve_pdf_valido_y_no_cachea(self):
        respuesta = self._exportar({"todos": True, "portada": True})
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta["Content-Type"], "application/pdf")
        self.assertTrue(respuesta.content.startswith(b"%PDF"))
        self.assertIn("attachment", respuesta["Content-Disposition"])
        self.assertEqual(respuesta["Cache-Control"], "no-store")

    def test_solo_incluye_publicados_aunque_se_pidan_por_id(self):
        with self._capturar() as espia:
            respuesta = self._exportar({"ids": [self.publicado.pk, self.pausado.pk, self.papelera.pk]})
        self.assertEqual(respuesta.status_code, 200)
        enviados = espia.call_args.args[0]
        self.assertEqual([p.pk for p in enviados], [self.publicado.pk])

    def test_todos_excluye_pausados_y_papelera(self):
        with self._capturar() as espia:
            self._exportar({"todos": True})
        self.assertEqual([p.nombre for p in espia.call_args.args[0]], ["Cloro"])

    def test_sin_seleccion_da_error(self):
        self.assertEqual(self._exportar({}).status_code, 400)
        self.assertEqual(self._exportar({"ids": []}).status_code, 400)
        self.assertEqual(self._exportar({"ids": ["x"]}).status_code, 400)

    def test_sin_productos_publicados_da_error(self):
        self.publicado.delete()
        self.assertEqual(self._exportar({"todos": True}).status_code, 400)

    def test_limite_de_productos(self):
        Producto.objects.bulk_create(
            [Producto(nombre=f"P{i:03}", presentacion="x", foto="x.webp", precio_lista=100, estado="publicado") for i in range(200)]
        )
        self.assertEqual(self._exportar({"todos": True}).status_code, 400)

    def test_no_deja_archivos_en_el_servidor(self):
        from django.conf import settings

        antes = _archivos(settings.MEDIA_ROOT)
        self._exportar({"todos": True, "portada": True})
        self.assertEqual(_archivos(settings.MEDIA_ROOT), antes)

    def test_la_exportacion_queda_auditada(self):
        from catalog.models import RegistroAuditoria

        self._exportar({"todos": True, "portada": False})
        registro = RegistroAuditoria.objects.get(accion="exportar_pdf")
        self.assertEqual(registro.usuario, self.encargada)
        self.assertEqual(registro.detalle, {"productos": 1, "portada": False})

    def test_recuperacion_no_puede_exportar(self):
        self.client = Client(enforce_csrf_checks=True)
        token = self._login("recuperacion@ejemplo.test")
        respuesta = self.client.post("/api/admin/exportar-pdf/", {"todos": True}, content_type="application/json", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(respuesta.status_code, 403)

    def test_visitante_no_puede_exportar(self):
        anonimo = Client()
        self.assertIn(anonimo.get("/api/admin/exportar-pdf/").status_code, (401, 403, 405))


class FotosTests(CatalogoBase):
    def _alta(self, nombre="Cloro"):
        datos = {"nombre": nombre, "presentacion": "1 kg", "precio_lista": 9500, "en_oferta": False}
        archivo = SimpleUploadedFile(f"{nombre}.jpg", _imagen(), content_type="image/jpeg")
        return servicios.crear_producto(self.encargada, datos, archivo)

    def _reemplazar(self, producto, nombre_archivo="nueva.jpg"):
        archivo = SimpleUploadedFile(nombre_archivo, _imagen(), content_type="image/jpeg")
        return servicios.editar_producto(self.encargada, producto, {}, archivo)

    def test_foto_reemplazada_se_borra_si_nadie_mas_la_usa(self):
        from django.conf import settings

        producto = self._alta()
        antigua = producto.foto
        self._reemplazar(producto)
        producto.refresh_from_db()
        self.assertNotEqual(producto.foto, antigua)
        self.assertFalse(os.path.exists(os.path.join(settings.MEDIA_ROOT, antigua)))

    def test_foto_compartida_no_se_borra(self):
        from django.conf import settings

        producto = self._alta()
        antigua = producto.foto
        # Otro producto apunta a la misma foto: no puede quedar sin archivo.
        Producto.objects.create(nombre="Otro", presentacion="x", foto=antigua, precio_lista=100, estado="pausado")
        self._reemplazar(producto)
        self.assertTrue(os.path.exists(os.path.join(settings.MEDIA_ROOT, antigua)))

    def test_si_la_base_falla_la_foto_nueva_no_queda_huerfana(self):
        from django.conf import settings

        antes = _archivos(settings.MEDIA_ROOT)
        datos = {"nombre": "Cloro", "presentacion": "1 kg", "precio_lista": 9500, "en_oferta": False}
        archivo = SimpleUploadedFile("c.jpg", _imagen(), content_type="image/jpeg")
        with mock.patch.object(Producto.objects, "create", side_effect=RuntimeError("falla simulada")):
            with self.assertRaises(RuntimeError):
                servicios.crear_producto(self.encargada, datos, archivo)
        self.assertEqual(_archivos(settings.MEDIA_ROOT), antes)


@override_settings(MEDIA_ROOT=tempfile.mkdtemp(), FOTO_LADO_MINIMO=600)
class OrdenTransaccionTests(TransactionTestCase):
    """TransactionTestCase usa autocommit, como en producción: ahí se puede medir la transacción."""

    def test_la_foto_se_procesa_antes_de_abrir_la_transaccion(self):
        from django.db import connection

        usuario = Usuario.objects.create_user(email="encargada@ejemplo.test", password=PASSWORD, rol="encargada")
        dentro = []
        original = servicios.procesar_foto

        def espia(archivo):
            dentro.append(connection.in_atomic_block)
            return original(archivo)

        datos = {"nombre": "Cloro", "presentacion": "1 kg", "precio_lista": 9500, "en_oferta": False}
        archivo = SimpleUploadedFile("c.jpg", _imagen(), content_type="image/jpeg")
        with mock.patch.object(servicios, "procesar_foto", side_effect=espia):
            servicios.crear_producto(usuario, datos, archivo)
        self.assertEqual(dentro, [False])
