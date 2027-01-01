import logging
import threading

from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from rest_framework import serializers, status
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from . import auditoria, limites
from .correo import enviar_confirmacion_cambio, enviar_enlace_clave
from .models import Usuario

logger = logging.getLogger(__name__)

MENSAJE_RECUPERAR = (
    "Si el correo está registrado, vas a recibir un enlace para restablecer tu contraseña."
)
MENSAJE_ENLACE_INVALIDO = "El enlace no es válido o ya venció. Pedí uno nuevo con «Olvidé mi contraseña»."
MENSAJE_BLOQUEADO = "Hubo demasiados intentos. Probá de nuevo en unos minutos."


class RecuperarSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)


class RevisarInvitacionSerializer(serializers.Serializer):
    uid = serializers.CharField(max_length=64)
    token = serializers.CharField(max_length=128)


class ConfirmarClaveSerializer(serializers.Serializer):
    uid = serializers.CharField(max_length=64)
    token = serializers.CharField(max_length=128)
    # Nombre y apellido: obligatorios sólo al activar una cuenta nueva (ver ConfirmarClaveView).
    nombre = serializers.CharField(max_length=80, required=False, allow_blank=True, default="")
    apellido = serializers.CharField(max_length=80, required=False, allow_blank=True, default="")
    password = serializers.CharField(write_only=True, max_length=256, trim_whitespace=False)
    confirmar = serializers.CharField(write_only=True, max_length=256, trim_whitespace=False)


def _enviar_en_segundo_plano(usuario, alta: bool) -> None:
    """El correo sale en otro hilo: la respuesta tarda lo mismo exista o no la cuenta."""

    def tarea():
        try:
            enviar_enlace_clave(usuario, alta=alta)
        except Exception:
            # No se revela el error al visitante. El detalle queda en el registro del servidor.
            logger.exception("Falló el envío de un enlace de contraseña.")

    threading.Thread(target=tarea, daemon=True).start()


# Permite reemplazar el envío por uno síncrono en las pruebas.
programar_envio = _enviar_en_segundo_plano


class RecuperarClaveView(APIView):
    """Pide un enlace por correo. Responde igual exista o no la cuenta."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        SessionAuthentication().enforce_csrf(request)
        serializer = RecuperarSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()

        if not limites.permitir("recuperar_ip", limites.ip_cliente(request)) or not limites.permitir(
            "recuperar_correo", email
        ):
            auditoria.registrar("recuperacion_bloqueada")
            return Response({"detail": MENSAJE_BLOQUEADO}, status=status.HTTP_429_TOO_MANY_REQUESTS)

        usuario = Usuario.objects.filter(email=email, is_active=True).first()
        if usuario is not None:
            programar_envio(usuario, alta=not usuario.has_usable_password())
            auditoria.registrar("recuperacion", usuario=usuario, resultado="enlace_programado")
        else:
            auditoria.registrar("recuperacion", resultado="sin_cuenta")
        return Response({"detail": MENSAJE_RECUPERAR}, status=status.HTTP_202_ACCEPTED)


class ConfirmarClaveView(APIView):
    """Guarda la contraseña nueva si el enlace es válido y la contraseña cumple las reglas."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        SessionAuthentication().enforce_csrf(request)
        if not limites.permitir("clave_ip", limites.ip_cliente(request)):
            return Response({"detail": MENSAJE_BLOQUEADO}, status=status.HTTP_429_TOO_MANY_REQUESTS)

        serializer = ConfirmarClaveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        datos = serializer.validated_data

        usuario = _usuario_desde_uid(datos["uid"])
        if usuario is None or not default_token_generator.check_token(usuario, datos["token"]):
            return Response({"detail": MENSAJE_ENLACE_INVALIDO}, status=status.HTTP_400_BAD_REQUEST)
        if datos["password"] != datos["confirmar"]:
            return Response({"detail": "Las contraseñas no coinciden."}, status=status.HTTP_400_BAD_REQUEST)
        activacion = not usuario.has_usable_password()
        if activacion and (not datos["nombre"].strip() or not datos["apellido"].strip()):
            return Response({"detail": "Completá tu nombre y tu apellido para activar la cuenta."},
                            status=status.HTTP_400_BAD_REQUEST)

        try:
            validate_password(datos["password"], user=usuario)
        except ValidationError as error:
            return Response({"detail": " ".join(error.messages)}, status=status.HTTP_400_BAD_REQUEST)

        # Cambiar la clave invalida el enlace (el token depende de la clave) y las sesiones
        # anteriores: Django compara un hash de la clave en cada petición.
        usuario.set_password(datos["password"])
        if activacion:
            usuario.nombre = datos["nombre"].strip()
            usuario.apellido = datos["apellido"].strip()
        usuario.must_change_password = False
        usuario.clave_temporal_vence_en = None
        usuario.save(update_fields=["password", "nombre", "apellido", "must_change_password", "clave_temporal_vence_en"])
        auditoria.registrar("clave_cambiada", usuario=usuario, origen="enlace")
        _avisar_cambio(usuario)
        return Response(status=status.HTTP_204_NO_CONTENT)


class RevisarInvitacionView(APIView):
    """Muestra el correo (solo lectura), nombre y apellido para el enlace. No cambia nada."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        SessionAuthentication().enforce_csrf(request)
        if not limites.permitir("clave_ip", limites.ip_cliente(request)):
            return Response({"detail": MENSAJE_BLOQUEADO}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        serializer = RevisarInvitacionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        datos = serializer.validated_data
        usuario = _usuario_desde_uid(datos["uid"])
        if usuario is None or not default_token_generator.check_token(usuario, datos["token"]):
            return Response({"detail": MENSAJE_ENLACE_INVALIDO}, status=status.HTTP_400_BAD_REQUEST)
        return Response({
            "correo": usuario.email,
            "nombre": usuario.nombre,
            "apellido": usuario.apellido,
            "activada": usuario.has_usable_password(),
        })


def _avisar_cambio(usuario):
    try:
        enviar_confirmacion_cambio(usuario)
    except Exception:
        logger.exception("Falló el aviso de cambio de contraseña.")


def _usuario_desde_uid(uid: str):
    try:
        pk = force_str(urlsafe_base64_decode(uid))
        return Usuario.objects.get(pk=pk, is_active=True)
    except (ValueError, TypeError, OverflowError, Usuario.DoesNotExist):
        return None
