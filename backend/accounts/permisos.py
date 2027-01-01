"""Permisos por rol. Se verifican en el servidor en cada petición.

Denegado por defecto: una cuenta sin rol, o con otro rol, no entra a ninguna API privada.
"""

from datetime import timedelta

from django.utils import timezone
from rest_framework.permissions import BasePermission

from .models import Usuario

# Para reenviar un enlace, el administrador tiene que haber ingresado hace poco.
VENTANA_SESION_RECIENTE = timedelta(minutes=15)


def temporal_vencida(usuario) -> bool:
    return bool(usuario.clave_temporal_vence_en and timezone.now() >= usuario.clave_temporal_vence_en)


def puede_operar(usuario) -> bool:
    """Una contraseña temporal bloquea todo el panel hasta que la persona la cambie."""
    return not usuario.must_change_password and not temporal_vencida(usuario)


def _con_rol(rol):
    class PermisoPorRol(BasePermission):
        message = "Tu cuenta no tiene permiso para esta acción."

        def has_permission(self, request, view):
            usuario = request.user
            return bool(
                usuario and usuario.is_authenticated and usuario.rol == rol and usuario.is_active and puede_operar(usuario)
            )

    PermisoPorRol.__name__ = f"Es_{rol}"
    return PermisoPorRol


EsEncargada = _con_rol(Usuario.Rol.ENCARGADA)
EsRecuperacion = _con_rol(Usuario.Rol.RECUPERACION)


def registrar_ingreso(session) -> None:
    """Guarda el momento del ingreso en la sesión (timestamp UTC)."""
    session["ingreso_en"] = timezone.now().timestamp()


def ingreso_reciente(session) -> bool:
    marca = session.get("ingreso_en")
    if marca is None:
        return False
    return timezone.now().timestamp() - float(marca) <= VENTANA_SESION_RECIENTE.total_seconds()
