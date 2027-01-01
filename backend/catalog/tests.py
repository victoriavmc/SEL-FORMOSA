import tempfile
from decimal import Decimal
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from PIL import Image

from accounts.models import Usuario

from . import pricing
from .fotos import ErrorFoto, procesar_foto
from .models import Producto, RegistroAuditoria


def _imagen(formato="JPEG", tamano=(1200, 900), color=(20, 120, 200)):
    buffer = BytesIO()
    Image.new("RGB", tamano, color).save(buffer, format=formato)
    return buffer.getvalue()


class PreciosTests(TestCase):
    def test_sugerencia_de_efectivo_desde_lista(self):
        self.assertEqual(pricing.sugerir_efectivo(13100), Decimal("9825.00"))

    def test_sugerencia_de_lista_desde_efectivo_con_centavos(self):
        self.assertEqual(pricing.sugerir_lista(10000), Decimal("13333.33"))

    def test_opciones_en_centenas_alrededor_del_sugerido(self):
        self.assertEqual(pricing.opciones_centenas(Decimal("13333.33")), [13300, 13400])
        self.assertEqual(pricing.opciones_centenas(Decimal("9825.00")), [9800, 9900])

    def test_si_el_sugerido_termina_en_00_se_conserva(self):
        self.assertEqual(pricing.opciones_centenas(Decimal("9800.00")), [9800])

    def test_efectivo_debe_ser_menor_que_lista(self):
        with self.assertRaises(pricing.ErrorPrecio):
            pricing.validar_precios(10000, 10000)
        with self.assertRaises(pricing.ErrorPrecio):
            pricing.validar_precios(10000, 12000)

    def test_lista_debe_ser_positiva(self):
        with self.assertRaises(pricing.ErrorPrecio):
            pricing.validar_precios(0, None)

    def test_ahorro_y_porcentaje_con_valores_guardados(self):
        r = pricing.resumen(13400, 10000)
        self.assertEqual(r.ahorro, 3400)
        self.assertEqual(r.porcentaje_ahorro, Decimal("25.4"))

    def test_sin_efectivo_no_hay_ahorro(self):
        r = pricing.resumen(9500, None)
        self.assertIsNone(r.ahorro)
        self.assertIsNone(r.porcentaje_ahorro)


@override_settings(MEDIA_ROOT=tempfile.mkdtemp(), FOTO_LADO_MINIMO=600)
class FotosTests(TestCase):
    def test_convierte_a_webp_y_quita_metadatos(self):
        buffer = BytesIO()
        Image.new("RGB", (1000, 800), (10, 200, 100)).save(buffer, format="JPEG", exif=b"Exif\x00\x00GPS-secreto")
        archivo = SimpleUploadedFile("foto.jpg", buffer.getvalue(), content_type="image/jpeg")
        ruta = procesar_foto(archivo)
        self.assertTrue(ruta.endswith(".webp"))
        from django.conf import settings
        import os
        salida = Image.open(os.path.join(settings.MEDIA_ROOT, ruta))
        self.assertEqual(salida.format, "WEBP")
        self.assertNotIn("exif", salida.info)

    def test_rechaza_archivo_que_no_es_imagen(self):
        archivo = SimpleUploadedFile("x.jpg", b"no soy una imagen", content_type="image/jpeg")
        with self.assertRaises(ErrorFoto):
            procesar_foto(archivo)

    def test_rechaza_imagen_chica(self):
        archivo = SimpleUploadedFile("chica.png", _imagen("PNG", (200, 200)), content_type="image/png")
        with self.assertRaises(ErrorFoto):
            procesar_foto(archivo)

    def test_rechaza_formato_no_permitido(self):
        archivo = SimpleUploadedFile("g.gif", _imagen("GIF", (800, 800)), content_type="image/gif")
        with self.assertRaises(ErrorFoto):
            procesar_foto(archivo)


@override_settings(MEDIA_ROOT=tempfile.mkdtemp(), FOTO_LADO_MINIMO=600)
class ApiProductosTests(TestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(email="duena@ejemplo.test", password="clave-de-prueba-larga-2026", rol="encargada")
        self.client = Client(enforce_csrf_checks=True)
        self.client.get("/api/auth/csrf/")
        self.csrf = self.client.cookies["csrftoken"].value
        self.client.post(
            "/api/auth/login/",
            {"email": "duena@ejemplo.test", "password": "clave-de-prueba-larga-2026"},
            content_type="application/json",
            HTTP_X_CSRFTOKEN=self.csrf,
        )
        self.csrf = self.client.cookies["csrftoken"].value

    def _alta(self, **extra):
        datos = {"nombre": "Cloro", "presentacion": "1 kg", "precio_lista": "9500", "en_oferta": "false"}
        datos.update(extra)
        datos.setdefault("foto", SimpleUploadedFile("cloro.jpg", _imagen(), content_type="image/jpeg"))
        return self.client.post("/api/admin/productos/", datos, HTTP_X_CSRFTOKEN=self.csrf)

    def test_visitante_no_accede_al_panel(self):
        anonimo = Client()
        self.assertIn(anonimo.get("/api/admin/productos/").status_code, (401, 403))
        self.assertIn(anonimo.get("/api/admin/papelera/").status_code, (401, 403))

    def test_alta_queda_publicada_y_se_audita(self):
        respuesta = self._alta()
        self.assertEqual(respuesta.status_code, 201)
        self.assertEqual(respuesta.json()["estado"], "publicado")
        self.assertTrue(RegistroAuditoria.objects.filter(accion="crear", usuario=self.usuario).exists())

    def test_alta_sin_foto_se_rechaza(self):
        respuesta = self.client.post(
            "/api/admin/productos/", {"nombre": "Cloro", "presentacion": "1 kg", "precio_lista": "9500"},
            HTTP_X_CSRFTOKEN=self.csrf,
        )
        self.assertEqual(respuesta.status_code, 400)

    def test_efectivo_mayor_a_lista_se_rechaza(self):
        respuesta = self._alta(precio_efectivo="12000")
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(Producto.objects.count(), 0)

    def test_publico_solo_ve_publicados(self):
        pausado = self._alta(nombre="Pausado").json()
        self.client.post(f"/api/admin/productos/{pausado['id']}/pausar/", HTTP_X_CSRFTOKEN=self.csrf)
        publicado = self._alta(nombre="Publicado").json()
        self.client.post(f"/api/admin/productos/{publicado['id']}/publicar/", HTTP_X_CSRFTOKEN=self.csrf)
        publico = Client().get("/api/publico/productos/").json()
        nombres = [p["nombre"] for p in publico]
        self.assertIn("Publicado", nombres)
        self.assertNotIn("Pausado", nombres)
        self.assertNotIn("estado", publico[0])

    def test_eliminar_manda_a_papelera_y_restaurar_vuelve_en_pausa(self):
        producto = self._alta().json()
        self.client.post(f"/api/admin/productos/{producto['id']}/publicar/", HTTP_X_CSRFTOKEN=self.csrf)
        self.client.post(f"/api/admin/productos/{producto['id']}/eliminar/", HTTP_X_CSRFTOKEN=self.csrf)
        self.assertEqual(Client().get("/api/publico/productos/").json(), [])
        papelera = self.client.get("/api/admin/papelera/").json()
        self.assertEqual(len(papelera), 1)
        self.client.post(f"/api/admin/productos/{producto['id']}/restaurar/", HTTP_X_CSRFTOKEN=self.csrf)
        self.assertEqual(Producto.objects.get(pk=producto["id"]).estado, "pausado")

    def test_borrado_definitivo_solo_desde_papelera(self):
        producto = self._alta().json()
        respuesta = self.client.delete(f"/api/admin/papelera/{producto['id']}/", HTTP_X_CSRFTOKEN=self.csrf)
        self.assertEqual(respuesta.status_code, 400)
        self.client.post(f"/api/admin/productos/{producto['id']}/eliminar/", HTTP_X_CSRFTOKEN=self.csrf)
        respuesta = self.client.delete(f"/api/admin/papelera/{producto['id']}/", HTTP_X_CSRFTOKEN=self.csrf)
        self.assertEqual(respuesta.status_code, 204)
        self.assertFalse(Producto.objects.filter(pk=producto["id"]).exists())
        self.assertTrue(RegistroAuditoria.objects.filter(accion="eliminar_definitivo").exists())

    def test_sugerencia_de_precios(self):
        respuesta = self.client.get("/api/admin/precios/sugerir/?lista=13100")
        self.assertEqual(respuesta.json()["sugerido"], "9825.00")
        self.assertEqual(respuesta.json()["opciones"], [9800, 9900])
        respuesta = self.client.get("/api/admin/precios/sugerir/?efectivo=10000")
        self.assertEqual(respuesta.json()["opciones"], [13300, 13400])

    def test_busqueda_por_nombre(self):
        self._alta(nombre="Cloro granulado")
        self._alta(nombre="Alguicida")
        resultado = self.client.get("/api/admin/productos/?q=cloro").json()
        self.assertEqual([p["nombre"] for p in resultado], ["Cloro granulado"])
