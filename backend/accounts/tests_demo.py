"""Modo demostración: el comando sólo corre en desarrollo con el modo activo, y no duplica datos."""

import tempfile
from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from catalog.models import Producto

from .models import Usuario

MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=MEDIA, DEBUG=True, SEL_MODO_DEMO=True)
class CargaDemoTests(TestCase):
    def test_carga_cuentas_y_productos_ficticios(self):
        call_command("cargar_demo", stdout=StringIO())
        self.assertTrue(Usuario.objects.filter(email="admin@slp.com", rol="recuperacion").exists())
        self.assertTrue(Usuario.objects.get(email="encargado@slp.com").check_password("ModeloPrueba2112"))
        self.assertEqual(Producto.objects.count(), 6)
        self.assertEqual(Producto.objects.filter(estado="publicado").count(), 6)
        self.assertEqual(Producto.objects.filter(en_oferta=True).count(), 2)

    def test_es_idempotente(self):
        call_command("cargar_demo", stdout=StringIO())
        call_command("cargar_demo", stdout=StringIO())
        self.assertEqual(Producto.objects.count(), 6)
        self.assertEqual(Usuario.objects.filter(email="admin@slp.com").count(), 1)

    @override_settings(SEL_MODO_DEMO=False)
    def test_se_niega_sin_modo_demo(self):
        with self.assertRaises(CommandError):
            call_command("cargar_demo", stdout=StringIO())

    @override_settings(DEBUG=False)
    def test_se_niega_fuera_de_desarrollo(self):
        with self.assertRaises(CommandError):
            call_command("cargar_demo", stdout=StringIO())
