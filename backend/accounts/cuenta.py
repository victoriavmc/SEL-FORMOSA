"""Cambio de contraseña de la propia cuenta (encargada o administrador).

Sirve para la contraseña temporal y para cambiar la propia. Al guardar, se cierra la sesión
y la persona vuelve a ingresar con la nueva clave.
"""

import logging

from django.conf import settings
from django.contrib.auth import logout
from django.core.mail import send_mail
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from . import auditoria, limites
from .clave import MENSAJE_BLOQUEADO
from .correo import enviar_confirmacion_cambio
from .models import Usuario
from .permisos import EsEncargada

logger = logging.getLogger(__name__)


class CambiarClaveView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        SessionAuthentication().enforce_csrf(request)
        if not limites.permitir("clave_ip", limites.ip_cliente(request)):
            return Response({"detail": MENSAJE_BLOQUEADO}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        usuario = request.user
        datos = request.data
        actual = datos.get("actual") or ""
        nueva = datos.get("nueva") or ""
        confirmar = datos.get("confirmar") or ""

        if not usuario.check_password(actual):
            return Response({"detail": "La contraseña actual no es correcta."}, status=status.HTTP_400_BAD_REQUEST)
        if nueva == actual:
            return Response({"detail": "La nueva contraseña tiene que ser distinta de la actual."},
                            status=status.HTTP_400_BAD_REQUEST)
        if nueva != confirmar:
            return Response({"detail": "Las contraseñas no coinciden."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            validate_password(nueva, user=usuario)
        except ValidationError as error:
            return Response({"detail": " ".join(error.messages)}, status=status.HTTP_400_BAD_REQUEST)

        usuario.set_password(nueva)
        usuario.must_change_password = False
        usuario.clave_temporal_vence_en = None
        usuario.save(update_fields=["password", "must_change_password", "clave_temporal_vence_en"])
        auditoria.registrar("cambio_clave", usuario=usuario, origen="propia")
        try:
            enviar_confirmacion_cambio(usuario)
        except Exception:
            logger.exception("Falló el aviso de cambio de contraseña.")
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ContactarAdministracionView(APIView):
    """Avisa por correo a la administración que la persona necesita ayuda con su acceso.

    El correo sale desde SEL a las cuentas de administración activas. No incluye contraseñas ni enlaces.
    """

    # Sólo la encargada pide ayuda a la administración.
    permission_classes = [EsEncargada]

    def post(self, request):
        SessionAuthentication().enforce_csrf(request)
        usuario = request.user
        if not limites.permitir("contacto_usuario", str(usuario.pk)):
            return Response({"detail": MENSAJE_BLOQUEADO}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        destinatarios = list(
            Usuario.objects.filter(rol=Usuario.Rol.RECUPERACION, is_active=True).values_list("email", flat=True)
        )
        if not destinatarios:
            return Response({"detail": "No hay una cuenta de administración disponible."},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)
        nombre = " ".join(filter(None, [usuario.nombre, usuario.apellido])) or "Sin nombre cargado"
        cuerpo = (
            f"Hola,\n\n{nombre} ({usuario.email}) necesita ayuda con su acceso al panel de SEL.\n"
            "Puede que tenga una contraseña temporal o que no pueda cambiarla.\n\n"
            "Ingresá a la gestión de accesos para revisar la cuenta.\n\nSEL"
        )
        try:
            send_mail("Necesitan ayuda con el acceso al panel de SEL", cuerpo, settings.DEFAULT_FROM_EMAIL, destinatarios)
        except Exception:
            logger.exception("Falló el aviso a la administración.")
            auditoria.registrar("contacto_administracion", usuario=usuario, resultado="fallido")
            return Response({"detail": "No se pudo enviar el correo. Probá de nuevo o avisá por WhatsApp."},
                            status=status.HTTP_502_BAD_GATEWAY)
        auditoria.registrar("contacto_administracion", usuario=usuario, resultado="enviado")
        return Response({"detail": "Correo enviado."})
