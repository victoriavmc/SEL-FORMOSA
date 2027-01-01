"""Límites de intentos compartidos entre todos los workers.

Cada intento suma en la tabla LimiteIntento dentro de una transacción corta.
Con SQLite en modo IMMEDIATE, dos workers no pueden contar el mismo intento a la vez.
Los límites son por ventana de tiempo: nunca bloquean una cuenta de forma permanente.
"""

import hashlib
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import LimiteIntento

# nombre: (intentos permitidos, ventana en segundos)
LIMITES = {
    "login_correo": (5, 15 * 60),
    "login_ip": (30, 15 * 60),
    "recuperar_correo": (3, 60 * 60),
    "recuperar_ip": (20, 60 * 60),
    "clave_ip": (20, 15 * 60),
    "reenvio_destino": (3, 60 * 60),
    "reenvio_admin": (10, 60 * 60),
    "contacto_usuario": (3, 60 * 60),
}


def _resumen(valor: str) -> str:
    return hashlib.sha256(valor.encode()).hexdigest()[:40]


def clave(nombre: str, valor: str) -> str:
    """Clave de la tabla. El valor (correo o IP) siempre va como hash."""
    return f"{nombre}:{_resumen(valor)}"


def ip_cliente(request) -> str:
    """IP del visitante. Detrás de Caddy se toma el último valor de X-Forwarded-For."""
    if settings.SEL_PROXY_CONFIABLE:
        reenviada = request.META.get("HTTP_X_FORWARDED_FOR", "")
        if reenviada:
            return reenviada.split(",")[-1].strip()
    return request.META.get("REMOTE_ADDR", "desconocida")


def permitir(nombre: str, valor: str) -> bool:
    """Cuenta un intento. Devuelve False si el límite de esa ventana ya se alcanzó."""
    limite, ventana = LIMITES[nombre]
    clave_limite = clave(nombre, valor)
    ahora = timezone.now()
    with transaction.atomic():
        registro, _ = LimiteIntento.objects.get_or_create(
            clave=clave_limite, defaults={"inicio": ahora, "cantidad": 0}
        )
        if ahora - registro.inicio > timedelta(seconds=ventana):
            registro.inicio = ahora
            registro.cantidad = 0
        if registro.cantidad >= limite:
            return False
        registro.cantidad += 1
        registro.save(update_fields=["inicio", "cantidad"])
        return True


def olvidar(nombre: str, valor: str) -> None:
    """Se usa tras un acceso correcto: el contador de ese correo vuelve a cero."""
    LimiteIntento.objects.filter(clave=clave(nombre, valor)).delete()


def purgar_vencidos() -> int:
    """Borra contadores cuya ventana ya pasó. Ninguna ventana supera un día."""
    limite = timezone.now() - timedelta(days=1)
    borrados, _ = LimiteIntento.objects.filter(inicio__lt=limite).delete()
    return borrados
