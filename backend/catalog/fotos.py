"""Fotos de productos: se valida el contenido real del archivo, se limita tamaño y dimensiones,
se convierte a WebP y se descartan todos los metadatos (EXIF, GPS, etc.)."""

import uuid
from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.core.files.storage import default_storage
from PIL import Image, UnidentifiedImageError

FORMATOS_PERMITIDOS = {"JPEG", "PNG", "WEBP"}
MAX_PIXELES = 30_000_000


class ErrorFoto(ValueError):
    pass


def procesar_foto(archivo) -> str:
    """Devuelve la ruta relativa (dentro de MEDIA_ROOT) de la foto ya convertida."""
    if archivo.size > settings.FOTO_TAMANO_MAXIMO_BYTES:
        raise ErrorFoto("La foto supera el tamaño máximo de 5 MB.")

    try:
        origen = Image.open(archivo)
        formato = origen.format
        origen.verify()  # detecta archivos corruptos o truncados
    except (UnidentifiedImageError, OSError, SyntaxError):
        raise ErrorFoto("El archivo no es una imagen válida. Usá JPG, PNG o WebP.")

    if formato not in FORMATOS_PERMITIDOS:
        raise ErrorFoto("Formato no permitido. Usá JPG, PNG o WebP.")

    archivo.seek(0)
    imagen = Image.open(archivo)
    ancho, alto = imagen.size
    if ancho * alto > MAX_PIXELES:
        raise ErrorFoto("La imagen tiene demasiados píxeles.")
    if min(ancho, alto) < settings.FOTO_LADO_MINIMO:
        raise ErrorFoto(f"La foto es muy chica. Cada lado debe medir al menos {settings.FOTO_LADO_MINIMO} px.")

    # Copia limpia de los píxeles: no arrastra metadatos del archivo original.
    modo = "RGBA" if "A" in imagen.getbands() or "transparency" in imagen.info else "RGB"
    limpia = Image.frombytes(modo, imagen.size, imagen.convert(modo).tobytes())
    limpia.thumbnail((settings.FOTO_LADO_MAXIMO, settings.FOTO_LADO_MAXIMO), Image.LANCZOS)

    buffer = BytesIO()
    limpia.save(buffer, format="WEBP", quality=82, method=6)
    ruta = f"productos/{uuid.uuid4().hex}.webp"
    default_storage.save(ruta, buffer)
    return ruta


def borrar_foto(ruta: str) -> None:
    if not ruta:
        return
    destino = Path(settings.MEDIA_ROOT) / ruta
    if destino.is_file():
        destino.unlink()
