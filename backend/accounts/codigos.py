"""Código de acceso por correo para la administración (en lugar de enlace)."""

import logging
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
import threading

from django.utils import timezone
from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from . import auditoria, limites
from .clave import MENSAJE_BLOQUEADO
from .correo import enviar_confirmacion_cambio
from .models import CodigoAcceso, Usuario

logger = logging.getLogger(__name__)

VIGENCIA = timedelta(minutes=15)
MAX_INTENTOS = 3
MENSAJE_PEDIDO = "Si el correo corresponde a la administración, te enviamos un código de 6 dígitos."
MENSAJE_CODIGO = "El código no es válido o ya venció. Pedí uno nuevo."


def _administracion(email):
    return Usuario.objects.filter(email=email, rol=Usuario.Rol.RECUPERACION, is_active=True).first()


def _enviar_codigo(usuario, codigo):
    texto = f"Tu código para cambiar la contraseña de SEL es {codigo}. Vence en 15 minutos y se usa una sola vez."
    html = render_to_string("correo/codigo.html", {
        "asunto": "Tu código para cambiar la contraseña de SEL",
        "nombre": usuario.nombre or "",
        "codigo": codigo,
        "minutos": int(VIGENCIA.total_seconds() // 60),
        "frontend": settings.FRONTEND_URL,
    })
    mensaje = EmailMultiAlternatives("Tu código para cambiar la contraseña de SEL", texto,
                                     settings.DEFAULT_FROM_EMAIL, [usuario.email])
    mensaje.attach_alternative(html, "text/html")
    mensaje.send()


def _enviar_en_segundo_plano(usuario, codigo):
    """El correo sale en otro hilo: la respuesta tarda lo mismo exista o no la cuenta."""

    def tarea():
        try:
            _enviar_codigo(usuario, codigo)
        except Exception:
            logger.exception("Falló el envío del código de acceso.")

    threading.Thread(target=tarea, daemon=True).start()


# Permite reemplazar el envío por uno síncrono en las pruebas.
programar_codigo = _enviar_en_segundo_plano


class PedirCodigoView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        SessionAuthentication().enforce_csrf(request)
        email = str(request.data.get("email") or "").strip().lower()
        if not limites.permitir("recuperar_ip", limites.ip_cliente(request)) or not limites.permitir("recuperar_correo", email):
            return Response({"detail": MENSAJE_BLOQUEADO}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        usuario = _administracion(email)
        if usuario is not None:
            # Un pedido nuevo invalida los códigos anteriores.
            CodigoAcceso.objects.filter(usuario=usuario, usado=False).update(usado=True)
            codigo = f"{secrets.randbelow(1000000):06d}"
            CodigoAcceso.objects.create(usuario=usuario, codigo_hash=make_password(codigo),
                                        vence_en=timezone.now() + VIGENCIA)
            programar_codigo(usuario, codigo)
            auditoria.registrar("codigo_acceso_pedido", usuario=usuario)
        else:
            # Mismo costo de cómputo que el caso con cuenta, para no revelar si el correo existe.
            make_password(secrets.token_urlsafe(8))
        return Response({"detail": MENSAJE_PEDIDO}, status=status.HTTP_202_ACCEPTED)


class ConfirmarCodigoView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        SessionAuthentication().enforce_csrf(request)
        if not limites.permitir("clave_ip", limites.ip_cliente(request)):
            return Response({"detail": MENSAJE_BLOQUEADO}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        datos = request.data
        email = str(datos.get("email") or "").strip().lower()
        codigo = str(datos.get("codigo") or "").strip()
        clave = str(datos.get("password") or "")
        confirmar = str(datos.get("confirmar") or "")
        usuario = _administracion(email)
        registro = (CodigoAcceso.objects.filter(usuario=usuario, usado=False, vence_en__gt=timezone.now()).first()
                    if usuario else None)
        if registro is None or registro.intentos >= MAX_INTENTOS or not check_password(codigo, registro.codigo_hash):
            if registro is not None:
                registro.intentos += 1
                registro.save(update_fields=["intentos"])
            return Response({"detail": MENSAJE_CODIGO}, status=status.HTTP_400_BAD_REQUEST)
        if clave != confirmar:
            return Response({"detail": "Las contraseñas no coinciden."}, status=status.HTTP_400_BAD_REQUEST)
        from django.contrib.auth.password_validation import validate_password
        from django.core.exceptions import ValidationError
        try:
            validate_password(clave, user=usuario)
        except ValidationError as error:
            return Response({"detail": " ".join(error.messages)}, status=status.HTTP_400_BAD_REQUEST)
        usuario.set_password(clave)
        usuario.must_change_password = False
        usuario.clave_temporal_vence_en = None
        usuario.save(update_fields=["password", "must_change_password", "clave_temporal_vence_en"])
        CodigoAcceso.objects.filter(usuario=usuario, usado=False).update(usado=True)
        auditoria.registrar("clave_cambiada", usuario=usuario, origen="codigo")
        try:
            enviar_confirmacion_cambio(usuario)
        except Exception:
            logger.exception("Falló el aviso de cambio de contraseña.")
        return Response(status=status.HTTP_204_NO_CONTENT)
