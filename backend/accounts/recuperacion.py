"""Gestión de accesos del administrador de recuperación.

El administrador ve las cuentas de encargada con datos completos (correo sin enmascarar) y sólo
recibe las acciones que corresponden al estado de cada cuenta. Nunca ve contraseñas: ni las
actuales ni las de las personas. Toda acción queda en auditoría y las que cambian credenciales
exigen confirmación y, cuando corresponde, la contraseña del propio administrador.
"""

import logging
from datetime import timedelta

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from . import auditoria, limites
from .clave import MENSAJE_BLOQUEADO
from .correo import enviar_invitacion, enviar_recuperacion, enviar_restablecimiento
from .models import Usuario
from .permisos import EsRecuperacion, ingreso_reciente

logger = logging.getLogger(__name__)

VIGENCIA_CLAVE_TEMPORAL = timedelta(hours=24)
MENSAJE_INGRESO_VENCIDO = "Volvé a ingresar para hacer esta acción."
MENSAJE_SIN_CONFIRMAR = "Confirmá la acción antes de continuar."
MENSAJE_CLAVE_ADMIN = "La contraseña de tu cuenta no es correcta."


def _encargadas():
    return Usuario.objects.filter(rol=Usuario.Rol.ENCARGADA).order_by("apellido", "nombre", "pk")


def _encargada(pk):
    return _encargadas().filter(pk=pk).first()


def _acciones(usuario):
    if not usuario.is_active:
        return []
    if not usuario.has_usable_password():
        return ["reenviar_invitacion"]
    acciones = ["enviar_recuperacion", "clave_temporal"]
    if not usuario.must_change_password:
        acciones.append("exigir_cambio")
    return acciones


def _datos(usuario):
    if not usuario.is_active:
        estado = "inactiva"
    else:
        estado = "activa"
    return {
        "id": usuario.pk,
        "nombre": usuario.nombre,
        "apellido": usuario.apellido,
        "correo": usuario.email,
        "rol": usuario.get_rol_display(),
        "estado": estado,
        "activacion": "activada" if usuario.has_usable_password() else "pendiente",
        "ultimo_acceso": usuario.last_login.isoformat() if usuario.last_login else None,
        "debe_cambiar_clave": usuario.must_change_password,
        "acciones": _acciones(usuario),
    }


class CuentasEncargadaView(APIView):
    permission_classes = [EsRecuperacion]

    def get(self, request):
        return Response([_datos(u) for u in _encargadas()])


class AccionCuentaView(APIView):
    """Base: valida rol de la cuenta objetivo, la acción permitida y la confirmación."""

    permission_classes = [EsRecuperacion]
    accion = ""

    def _objetivo(self, pk):
        usuario = _encargada(pk)
        if usuario is None:
            return None, Response({"detail": "No encontramos esa cuenta."}, status=status.HTTP_404_NOT_FOUND)
        if self.accion not in _acciones(usuario):
            return None, Response({"detail": "Esa acción no corresponde al estado de la cuenta."},
                                  status=status.HTTP_409_CONFLICT)
        return usuario, None

    def _limite(self, request, usuario):
        if not limites.permitir("reenvio_admin", str(request.user.pk)) or not limites.permitir(
            "reenvio_destino", str(usuario.pk)
        ):
            auditoria.registrar(self.accion, usuario=request.user, resultado="bloqueado", destino_id=usuario.pk)
            return Response({"detail": MENSAJE_BLOQUEADO}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        return None


class ReenviarInvitacionView(AccionCuentaView):
    accion = "reenviar_invitacion"

    def post(self, request, pk):
        if request.data.get("confirmar") is not True:
            return Response({"detail": MENSAJE_SIN_CONFIRMAR}, status=status.HTTP_400_BAD_REQUEST)
        usuario, error = self._objetivo(pk)
        if error:
            return error
        bloqueo = self._limite(request, usuario)
        if bloqueo:
            return bloqueo
        try:
            enviar_invitacion(usuario)
        except Exception:
            logger.exception("Falló el reenvío de la invitación.")
            auditoria.registrar(self.accion, usuario=request.user, resultado="fallido", destino_id=usuario.pk)
            return Response({"detail": "No se pudo enviar el correo. Probá de nuevo más tarde."},
                            status=status.HTTP_502_BAD_GATEWAY)
        auditoria.registrar(self.accion, usuario=request.user, resultado="enviado", destino_id=usuario.pk)
        return Response({"detail": f"Enviamos una nueva invitación a {usuario.email}."})


class EnviarRecuperacionView(AccionCuentaView):
    accion = "enviar_recuperacion"

    def post(self, request, pk):
        if not ingreso_reciente(request.session):
            return Response({"detail": MENSAJE_INGRESO_VENCIDO}, status=status.HTTP_403_FORBIDDEN)
        if request.data.get("confirmar") is not True:
            return Response({"detail": MENSAJE_SIN_CONFIRMAR}, status=status.HTTP_400_BAD_REQUEST)
        usuario, error = self._objetivo(pk)
        if error:
            return error
        bloqueo = self._limite(request, usuario)
        if bloqueo:
            return bloqueo
        try:
            enviar_recuperacion(usuario)
        except Exception:
            logger.exception("Falló el envío del enlace de recuperación.")
            auditoria.registrar(self.accion, usuario=request.user, resultado="fallido", destino_id=usuario.pk)
            return Response({"detail": "No se pudo enviar el correo. Probá de nuevo más tarde."},
                            status=status.HTTP_502_BAD_GATEWAY)
        auditoria.registrar(self.accion, usuario=request.user, resultado="enviado", destino_id=usuario.pk)
        return Response({"detail": f"Enviamos el enlace a {usuario.email}."})


class ClaveTemporalView(AccionCuentaView):
    """Contraseña temporal. Requiere la contraseña del propio administrador (nueva autenticación)."""

    accion = "clave_temporal"

    def post(self, request, pk):
        datos = request.data
        if not request.user.check_password(datos.get("clave_admin") or ""):
            auditoria.registrar(self.accion, usuario=request.user, resultado="clave_admin_incorrecta")
            return Response({"detail": MENSAJE_CLAVE_ADMIN}, status=status.HTTP_403_FORBIDDEN)
        clave = datos.get("clave") or ""
        if clave != (datos.get("confirmar") or ""):
            return Response({"detail": "Las contraseñas no coinciden."}, status=status.HTTP_400_BAD_REQUEST)
        usuario, error = self._objetivo(pk)
        if error:
            return error
        bloqueo = self._limite(request, usuario)
        if bloqueo:
            return bloqueo
        try:
            validate_password(clave, user=usuario)
        except ValidationError as error_validacion:
            return Response({"detail": " ".join(error_validacion.messages)}, status=status.HTTP_400_BAD_REQUEST)

        # Cambiar el hash invalida la clave anterior, los enlaces pendientes y las sesiones de la encargada.
        usuario.set_password(clave)
        usuario.must_change_password = True
        usuario.clave_temporal_vence_en = timezone.now() + VIGENCIA_CLAVE_TEMPORAL
        usuario.save(update_fields=["password", "must_change_password", "clave_temporal_vence_en"])
        auditoria.registrar(self.accion, usuario=request.user, resultado="aplicado", destino_id=usuario.pk)
        try:
            enviar_restablecimiento(usuario)
        except Exception:
            logger.exception("Falló el aviso de restablecimiento.")
        return Response({"detail": "Listo. La contraseña temporal quedó activa por 24 horas."})


class ExigirCambioView(AccionCuentaView):
    accion = "exigir_cambio"

    def post(self, request, pk):
        if request.data.get("confirmar") is not True:
            return Response({"detail": MENSAJE_SIN_CONFIRMAR}, status=status.HTTP_400_BAD_REQUEST)
        usuario, error = self._objetivo(pk)
        if error:
            return error
        usuario.must_change_password = True
        usuario.save(update_fields=["must_change_password"])
        auditoria.registrar(self.accion, usuario=request.user, resultado="aplicado", destino_id=usuario.pk)
        return Response({"detail": "La encargada deberá cambiar su contraseña al ingresar."})
