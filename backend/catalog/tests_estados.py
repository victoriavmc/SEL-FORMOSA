"""Borrador y Pausado son estados independientes. Solo lo publicado llega al público y al PDF."""

from django.test import Client, TestCase

from accounts.models import Usuario

from .models import Producto

PASSWORD = "clave-de-prueba-larga-2026"


class EstadosTests(TestCase):
    def setUp(self):
        Usuario.objects.create_user(email="encargada@ejemplo.test", password=PASSWORD, rol="encargada")
        self.cliente = Client(enforce_csrf_checks=True)
        self.cliente.get("/api/auth/csrf/")
        token = self.cliente.cookies["csrftoken"].value
        self.cliente.post("/api/auth/login/", {"email": "encargada@ejemplo.test", "password": PASSWORD},
                          content_type="application/json", HTTP_X_CSRFTOKEN=token)
        self.producto = Producto.objects.create(nombre="Cloro", presentacion="1 kg", foto="productos/c.webp",
                                                precio_lista=9500, estado="borrador")

    def _accion(self, accion):
        token = self.cliente.cookies["csrftoken"].value
        return self.cliente.post(f"/api/admin/productos/{self.producto.pk}/{accion}/", HTTP_X_CSRFTOKEN=token)

    def _estado(self):
        self.producto.refresh_from_db()
        return self.producto.estado

    def test_borrador_y_pausado_son_independientes(self):
        self._accion("pausar")
        self.assertEqual(self._estado(), "pausado")
        self._accion("borrador")
        self.assertEqual(self._estado(), "borrador")

    def test_solo_publicado_llega_al_publico(self):
        for estado in ["borrador", "pausado"]:
            self._accion("pausar" if estado == "pausado" else "borrador")
            self.assertEqual(Client().get("/api/publico/productos/").json(), [], estado)
        self._accion("publicar")
        self.assertEqual(len(Client().get("/api/publico/productos/").json()), 1)

    def test_filtro_por_borrador(self):
        respuesta = self.cliente.get("/api/admin/productos/?estado=borrador").json()
        self.assertEqual([p["nombre"] for p in respuesta], ["Cloro"])

    def test_restaurar_y_borrador_no_aplican_a_papelera_sin_restaurar(self):
        self._accion("eliminar")
        self.assertEqual(self._accion("borrador").status_code, 400)


class OrdenCarruselTests(TestCase):
    def test_las_ofertas_van_primero_en_el_publico(self):
        Producto.objects.create(nombre="Alfa", presentacion="1", foto="a.webp", precio_lista=100, estado="publicado")
        Producto.objects.create(nombre="Zeta", presentacion="1", foto="z.webp", precio_lista=100, estado="publicado", en_oferta=True)
        nombres = [p["nombre"] for p in Client().get("/api/publico/productos/").json()]
        self.assertEqual(nombres, ["Zeta", "Alfa"])


class OrdenManualTests(TestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(email="encargada@ejemplo.test", password=PASSWORD, rol="encargada")
        self.cliente = Client(enforce_csrf_checks=True)
        self.cliente.get("/api/auth/csrf/")
        self.cliente.post("/api/auth/login/", {"email": "encargada@ejemplo.test", "password": PASSWORD},
                          content_type="application/json", HTTP_X_CSRFTOKEN=self.cliente.cookies["csrftoken"].value)

    def _publicar(self, nombre, oferta=False):
        return Producto.objects.create(nombre=nombre, presentacion="1", foto="x.webp", precio_lista=100,
                                       estado="publicado", en_oferta=oferta)

    def _orden(self, producto, valor):
        return self.cliente.post(f"/api/admin/productos/{producto.pk}/orden/", {"orden": valor},
                                 content_type="application/json", HTTP_X_CSRFTOKEN=self.cliente.cookies["csrftoken"].value)

    def test_ofertas_primero_y_despues_orden_manual(self):
        a = self._publicar("Alfa")
        b = self._publicar("Beta")
        oferta = self._publicar("Zeta", oferta=True)
        self._orden(a, 2)
        self._orden(b, 1)
        nombres = [p["nombre"] for p in Client().get("/api/publico/productos/").json()]
        self.assertEqual(nombres, ["Zeta", "Beta", "Alfa"])

    def test_orden_invalido_se_rechaza(self):
        a = self._publicar("Alfa")
        self.assertEqual(self._orden(a, -1).status_code, 400)
        self.assertEqual(self._orden(a, "x").status_code, 400)

    def test_el_cambio_de_orden_queda_auditado(self):
        from catalog.models import RegistroAuditoria
        a = self._publicar("Alfa")
        self._orden(a, 5)
        self.assertTrue(RegistroAuditoria.objects.filter(accion="orden", producto_id=a.pk).exists())
