"""Carga datos de demostración ficticios: cuentas de prueba y productos de ejemplo.

Sólo funciona con SEL_MODO_DEMO=True y DJANGO_DEBUG=True. Es idempotente: ejecutarlo
de nuevo no duplica cuentas ni productos.
"""

import io
import json
import random
from pathlib import Path

from django.conf import settings
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand, CommandError
from PIL import Image, ImageDraw

from accounts.models import Usuario
from catalog import servicios
from catalog.models import Producto

CARPETA_DEMO = Path(__file__).resolve().parents[3] / "demo"
ARCHIVO = CARPETA_DEMO / "datos_demo.json"


def _marcador(color, semilla):
    """Imagen neutra de marcador, generada en memoria (no depende de fotos reales)."""
    rnd = random.Random(semilla)
    imagen = Image.new("RGB", (900, 900), tuple(color))
    dibujo = ImageDraw.Draw(imagen)
    dibujo.ellipse((200, 200, 700, 700), fill=(255, 255, 255))
    dibujo.rectangle((330, 330, 570, 570), fill=(rnd.randint(0, 120), rnd.randint(0, 120), rnd.randint(0, 120)))
    buffer = io.BytesIO()
    imagen.save(buffer, "WEBP", quality=82)
    return buffer.getvalue()


class Command(BaseCommand):
    help = "Carga datos de demostración ficticios (sólo en modo demo y desarrollo)."

    def handle(self, *args, **options):
        if not (settings.SEL_MODO_DEMO and settings.DEBUG):
            raise CommandError("Negado: los datos de demostración sólo se cargan con SEL_MODO_DEMO=True y DJANGO_DEBUG=True.")

        datos = json.loads(ARCHIVO.read_text(encoding="utf-8"))
        for cuenta in datos["usuarios"]:
            usuario, creado = Usuario.objects.get_or_create(
                email=cuenta["email"],
                defaults={"nombre": cuenta["nombre"], "apellido": cuenta["apellido"], "rol": cuenta["rol"]},
            )
            if creado:
                usuario.set_password(cuenta["password"])
                usuario.save()
        # Los productos de demostración los crea el administrador de la demo.
        admin = Usuario.objects.get(email=datos["usuarios"][0]["email"])

        creados = 0
        for indice, p in enumerate(datos["productos"]):
            if Producto.objects.filter(nombre=p["nombre"], marca="MKD").exists():
                continue
            ruta = f"productos/demo-{indice}.webp"  # ruta interna de la demo
            # Fotos propias de la demostración (ya en WebP); si falta el archivo, se usa un marcador.
            if p.get("foto") and (CARPETA_DEMO / "fotos" / p["foto"]).is_file():
                contenido = (CARPETA_DEMO / "fotos" / p["foto"]).read_bytes()
            else:
                contenido = _marcador(p.get("color", [120, 120, 120]), indice)
            default_storage.save(ruta, io.BytesIO(contenido))
            producto = Producto.objects.create(
                nombre=p["nombre"], presentacion=p["presentacion"], marca=p["marca"], descripcion=p["descripcion"],
                foto=ruta, precio_lista=p["precio_lista"], precio_efectivo=p["precio_efectivo"],
                en_oferta=p["en_oferta"], estado=Producto.Estado.PAUSADO, creado_por=admin, actualizado_por=admin,
            )
            if p["estado"] == "publicado":
                servicios.cambiar_estado(admin, producto, "publicar")
            creados += 1
        self.stdout.write(self.style.SUCCESS(f"Demostración lista: {creados} productos nuevos, cuentas de prueba verificadas."))
