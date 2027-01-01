"""Campos públicos explícitos y cantidad de consultas a la base (sin consultas por producto)."""

from django.db import connection
from django.test import Client, TestCase
from django.test.utils import CaptureQueriesContext

from accounts.models import Usuario

from .models import Producto

CAMPOS_PUBLICOS = {
    "id", "nombre", "presentacion", "marca", "descripcion", "foto_url",
    "precio_lista", "precio_efectivo", "en_oferta", "resumen",
}


def _crear(n, estado="publicado"):
    return Producto.objects.bulk_create(
        [Producto(nombre=f"P{i:03}", presentacion="1 u", foto=f"productos/p{i}.webp",
                  precio_lista=10000, precio_efectivo=7500, estado=estado) for i in range(n)]
    )


class CamposPublicosTests(TestCase):
    def test_el_publico_solo_recibe_los_campos_de_venta(self):
        _crear(1)
        respuesta = Client().get("/api/publico/productos/")
        self.assertEqual(respuesta.status_code, 200)
        for producto in respuesta.json():
            self.assertEqual(set(producto), CAMPOS_PUBLICOS)

    def test_la_ruta_de_foto_es_la_publica_y_no_expone_el_campo_interno(self):
        _crear(1)
        producto = Client().get("/api/publico/productos/").json()[0]
        self.assertEqual(producto["foto_url"], "/media/productos/p0.webp")
        self.assertNotIn("foto", producto)

    def test_campos_internos_nunca_aparecen(self):
        _crear(1)
        texto = Client().get("/api/publico/productos/").content.decode()
        for interno in ["estado", "creado_por", "actualizado_por", "creado_en", "actualizado_en", "eliminado_en"]:
            self.assertNotIn(f'"{interno}"', texto)


class ConsultasTests(TestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(email="encargada@ejemplo.test", password="clave-de-prueba-larga-2026", rol="encargada")

    def _consultas(self, cliente, ruta):
        with CaptureQueriesContext(connection) as captura:
            respuesta = cliente.get(ruta)
        self.assertEqual(respuesta.status_code, 200)
        return len(captura.captured_queries)

    def test_listado_publico_usa_una_consulta_sin_importar_la_cantidad(self):
        _crear(3)
        pocos = self._consultas(Client(), "/api/publico/productos/")
        _crear(40)
        muchos = self._consultas(Client(), "/api/publico/productos/")
        self.assertEqual(pocos, 1)
        self.assertEqual(muchos, 1)

    def test_listado_del_panel_no_consulta_por_producto(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.get("/api/auth/csrf/")
        token = cliente.cookies["csrftoken"].value
        cliente.post("/api/auth/login/", {"email": "encargada@ejemplo.test", "password": "clave-de-prueba-larga-2026"},
                     content_type="application/json", HTTP_X_CSRFTOKEN=token)
        _crear(3)
        pocos = self._consultas(cliente, "/api/admin/productos/")
        _crear(40)
        muchos = self._consultas(cliente, "/api/admin/productos/")
        # Sesión y usuario suman consultas fijas; lo que no puede crecer es el listado.
        self.assertEqual(pocos, muchos)
