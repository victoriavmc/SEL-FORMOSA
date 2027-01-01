"""Correos de SEL: invitación, recuperación, restablecimiento por el administrador y confirmación.

Ningún correo contiene contraseñas. Los enlaces usan SEL_FRONTEND_URL (con puerto en local) y
vencen según PASSWORD_RESET_TIMEOUT (15 minutos). El logo va embebido (CID) para verse sin
depender de imágenes remotas.
"""

from email.mime.image import MIMEImage
from pathlib import Path

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

# Correos: logo blanco, porque el encabezado es azul marino (el azul se perdía).
LOGO = Path(__file__).resolve().parents[1] / "catalog" / "assets" / "logo-sel-blanco.png"


def enlace_para_clave(usuario) -> str:
    uid = urlsafe_base64_encode(force_bytes(usuario.pk))
    token = default_token_generator.make_token(usuario)
    return f"{settings.FRONTEND_URL}/clave/{uid}/{token}"


def _enviar(usuario, asunto: str, plantilla: str, texto: str, **contexto) -> None:
    contexto.update(
        asunto=asunto,
        nombre=usuario.nombre or "",
        minutos=settings.PASSWORD_RESET_TIMEOUT // 60,
        frontend=settings.FRONTEND_URL,
    )
    html = render_to_string(f"correo/{plantilla}.html", contexto)
    mensaje = EmailMultiAlternatives(asunto, texto, settings.DEFAULT_FROM_EMAIL, [usuario.email])
    mensaje.attach_alternative(html, "text/html")
    if LOGO.is_file():
        imagen = MIMEImage(LOGO.read_bytes(), _subtype="png")
        imagen.add_header("Content-ID", "<logo>")
        imagen.add_header("Content-Disposition", "inline", filename="logo-sel.png")
        mensaje.attach(imagen)
    mensaje.send()


def enviar_invitacion(usuario) -> None:
    enlace = enlace_para_clave(usuario)
    texto = (
        "Te creamos una cuenta para el panel de SEL.\n\n"
        f"Para activarla, creá tu contraseña en este enlace (vence en "
        f"{settings.PASSWORD_RESET_TIMEOUT // 60} minutos y se usa una sola vez):\n{enlace}\n\n"
        "Por seguridad, no te enviamos ninguna contraseña por correo."
    )
    _enviar(usuario, "Activá tu cuenta del panel de SEL", "bienvenida", texto, enlace=enlace)


def enviar_recuperacion(usuario) -> None:
    enlace = enlace_para_clave(usuario)
    texto = (
        "Recibimos un pedido para restablecer tu contraseña. Si fuiste vos, usá este enlace "
        f"(vence en {settings.PASSWORD_RESET_TIMEOUT // 60} minutos y se usa una sola vez):\n{enlace}\n\n"
        "Si no lo pediste, ignorá este correo: tu contraseña no cambia."
    )
    _enviar(usuario, "Restablecer tu contraseña de SEL", "recuperacion", texto, enlace=enlace)


def enviar_restablecimiento(usuario) -> None:
    """Aviso tras una contraseña temporal. No incluye la contraseña."""
    texto = (
        "Un administrador restableció tu contraseña. Ingresá con la contraseña temporal que te "
        "pasaron por otro medio y elegí una nueva al entrar. La temporal vence en 24 horas."
    )
    _enviar(usuario, "Tu contraseña de SEL fue restablecida", "restablecimiento", texto,
            ingreso=f"{settings.FRONTEND_URL}/ingresar")


def enviar_confirmacion_cambio(usuario) -> None:
    texto = "Cambiaste tu contraseña de SEL. Si no fuiste vos, avisá de inmediato a la administración."
    _enviar(usuario, "Cambiaste tu contraseña de SEL", "cambio_confirmado", texto,
            ingreso=f"{settings.FRONTEND_URL}/ingresar")


def enviar_enlace_clave(usuario, *, alta: bool) -> None:
    """Compatibilidad: la invitación inicial o la recuperación según el caso."""
    if alta:
        enviar_invitacion(usuario)
    else:
        enviar_recuperacion(usuario)
