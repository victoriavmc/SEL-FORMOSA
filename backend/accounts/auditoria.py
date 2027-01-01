"""Registro de accesos, recuperaciones y exportaciones.

Solo se guarda: acción, cuenta (identificador interno, si se conoce) y un resultado.
Nunca se guardan contraseñas, tokens, enlaces, cookies ni correos en claro.
La purga a los 30 días la hace el comando `mantenimiento_sel`.
"""

from datetime import timedelta

from django.utils import timezone

from catalog.models import RegistroAuditoria


def registrar(accion: str, usuario=None, **detalle) -> None:
    RegistroAuditoria.objects.create(
        usuario=usuario if getattr(usuario, "pk", None) else None,  # AnonymousUser no tiene pk
        accion=accion,
        detalle=detalle,
    )


RETENCION = timedelta(days=30)


def purgar(ahora=None) -> int:
    """Borra registros con más de 30 días (medidos en UTC). Devuelve cuántos borró."""
    ahora = ahora or timezone.now()
    borrados, _ = RegistroAuditoria.objects.filter(creado_en__lt=ahora - RETENCION).delete()
    return borrados
