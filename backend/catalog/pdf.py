"""Catálogo en PDF, generado en memoria bajo demanda.

No se guarda ningún archivo: cada pedido genera el PDF y lo devuelve.
Solo recibe productos ya filtrados como publicados (ver ExportarPdfView).
"""

from io import BytesIO
from pathlib import Path

from django.conf import settings
from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from config import marca

from . import pricing

MAX_PRODUCTOS = 200
LOGO = Path(__file__).resolve().parent / "assets" / "logo-sel.png"
LOGO_BLANCO = Path(__file__).resolve().parent / "assets" / "logo-sel-blanco.png"

AZUL_MARINO = HexColor("#0a1f4d")
AZUL_ACCION = HexColor("#0050c8")
VIOLETA = HexColor("#7b3fe4")
ROJO_DESCUENTO = HexColor("#a4001d")
VERDE_EFECTIVO = HexColor("#0b6b32")
GRIS = HexColor("#4a5468")

MARGEN = 15 * mm
FILA = 52 * mm
FOTO = 40 * mm
CABECERA = 18 * mm
PIE = 14 * mm


def _precio(valor: int) -> str:
    return "$" + f"{valor:,}".replace(",", ".")


def _foto(ruta: str):
    """Devuelve la foto como ImageReader, sólo si está dentro de MEDIA_ROOT."""
    base = Path(settings.MEDIA_ROOT).resolve()
    destino = (base / ruta).resolve()
    if base not in destino.parents or not destino.is_file():
        return None
    with Image.open(destino) as imagen:
        # Con transparencia se pone sobre blanco: si no, el fondo se vuelve negro al convertir.
        imagen = imagen.convert("RGBA")
        fondo = Image.new("RGBA", imagen.size, (255, 255, 255, 255))
        fondo.alpha_composite(imagen)
        imagen = fondo.convert("RGB")
        imagen.thumbnail((480, 480))
        buffer = BytesIO()
        imagen.save(buffer, format="JPEG", quality=85)
    buffer.seek(0)
    return ImageReader(buffer)


def _marco(pdf, ancho, alto, con_cabecera=True):
    """Cabecera y pie de SEL. La portada ya tiene su propia cabecera: sólo lleva el pie."""
    if con_cabecera:
        pdf.setFillColor(AZUL_MARINO)
        pdf.rect(0, alto - CABECERA, ancho, CABECERA, stroke=0, fill=1)
        if LOGO_BLANCO.is_file():
            pdf.drawImage(str(LOGO_BLANCO), MARGEN, alto - CABECERA + 3 * mm, width=30 * mm, height=12 * mm, mask="auto")
    pdf.setFillColor(HexColor("#5fe3f5"))
    pdf.rect(0, PIE - 2 * mm, ancho, 0.8 * mm, stroke=0, fill=1)
    pdf.setFillColor(AZUL_MARINO)
    pdf.setFont("Helvetica", 9)
    pdf.drawString(MARGEN, 7 * mm, marca.SLOGAN)
    pdf.setFont("Helvetica-Bold", 10)
    pdf.setFillColor(AZUL_ACCION)
    pdf.drawRightString(ancho - MARGEN, 7 * mm, f"WhatsApp: {marca.WHATSAPP_MOSTRAR}")


def _portada(pdf, ancho, alto):
    pdf.setFillColor(AZUL_MARINO)
    pdf.rect(0, alto - 70 * mm, ancho, 70 * mm, stroke=0, fill=1)
    if LOGO_BLANCO.is_file():
        pdf.drawImage(str(LOGO_BLANCO), MARGEN, alto - 50 * mm, width=60 * mm, height=24 * mm, mask="auto")
    pdf.setFillColor(HexColor("#ffffff"))
    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawString(MARGEN, alto - 60 * mm, marca.SLOGAN)

    pdf.setFillColor(AZUL_MARINO)
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(MARGEN, alto - 90 * mm, "Servicios")
    pdf.setFont("Helvetica", 13)
    pdf.setFillColor(GRIS)
    y = alto - 100 * mm
    for servicio in marca.SERVICIOS_PORTADA:
        pdf.drawString(MARGEN + 4 * mm, y, "•  " + servicio)
        y -= 8 * mm

    pdf.setFillColor(AZUL_ACCION)
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(MARGEN, 40 * mm, f"WhatsApp: {marca.WHATSAPP_MOSTRAR}")
    _marco(pdf, ancho, alto, con_cabecera=False)
    pdf.showPage()


def _fila(pdf, producto, x, y_top, ancho):
    foto = _foto(producto.foto)
    if foto is not None:
        pdf.drawImage(foto, x, y_top - FOTO, width=FOTO, height=FOTO, preserveAspectRatio=True, anchor="c")
    else:
        pdf.setStrokeColor(HexColor("#d0d7e6"))
        pdf.rect(x, y_top - FOTO, FOTO, FOTO, stroke=1, fill=0)

    texto_x = x + FOTO + 6 * mm
    y = y_top - 4 * mm
    pdf.setFillColor(AZUL_MARINO)
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(texto_x, y, producto.nombre[:60])
    y -= 6 * mm
    pdf.setFillColor(GRIS)
    pdf.setFont("Helvetica", 11)
    detalle = producto.presentacion + (f"  ·  {producto.marca}" if producto.marca else "")
    pdf.drawString(texto_x, y, detalle[:80])
    y -= 7 * mm

    resumen = pricing.resumen(producto.precio_lista, producto.precio_efectivo)
    pdf.setFont("Helvetica", 11)
    if resumen.efectivo is None:
        pdf.setFillColor(AZUL_MARINO)
        pdf.drawString(texto_x, y, f"Precio: {_precio(resumen.lista)}")
    else:
        pdf.setFillColor(ROJO_DESCUENTO)
        pdf.drawString(texto_x, y, f"Precio de lista: {_precio(resumen.lista)}")
        y -= 6 * mm
        pdf.setFillColor(VERDE_EFECTIVO)
        pdf.setFont("Helvetica-Bold", 13)
        pdf.drawString(texto_x, y, f"En efectivo: {_precio(resumen.efectivo)}")
        y -= 6 * mm
        pdf.setFillColor(GRIS)
        pdf.setFont("Helvetica", 10)
        pdf.drawString(texto_x, y, f"Ahorrás {_precio(resumen.ahorro)} ({resumen.porcentaje_ahorro} %)")

    if producto.en_oferta:
        pdf.setFillColor(VIOLETA)
        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawRightString(x + ancho, y_top - 4 * mm, "OFERTA")


def generar(productos: list, *, portada: bool) -> bytes:
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    ancho, alto = A4
    pdf.setTitle("Catálogo SEL")
    pdf.setAuthor(marca.NOMBRE)

    inicio = alto - CABECERA - 10 * mm
    if portada:
        _portada(pdf, ancho, alto)  # la portada termina con salto de página
    # Cada hoja de productos (también la primera, después de la portada) lleva cabecera y pie.
    _marco(pdf, ancho, alto)

    y_top = inicio
    for producto in productos:
        if y_top - FILA < PIE + 8 * mm:
            pdf.showPage()
            _marco(pdf, ancho, alto)
            y_top = inicio
        _fila(pdf, producto, MARGEN, y_top, ancho - 2 * MARGEN)
        y_top -= FILA
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()
