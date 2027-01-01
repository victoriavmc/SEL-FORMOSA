from django.contrib.auth import authenticate, login, logout
from django.http import HttpResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET
from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from . import auditoria, limites
from .permisos import registrar_ingreso, temporal_vencida
from .serializers import LoginSerializer, UsuarioSerializer

MENSAJE_LOGIN_INVALIDO = "El correo o la contraseña no son correctos."
MENSAJE_BLOQUEADO = "Hubo demasiados intentos. Probá de nuevo en unos minutos."
MENSAJE_TEMPORAL_VENCIDA = "Tu contraseña temporal venció. Pedí un enlace de recuperación con tu correo."


@require_GET
@ensure_csrf_cookie
def csrf(request):
    """Entrega la cookie CSRF que el frontend necesita antes de cualquier POST."""
    return HttpResponse(status=204)


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        # Sin sesión previa DRF no valida CSRF; se exige explícitamente para evitar login CSRF.
        SessionAuthentication().enforce_csrf(request)

        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        correo = serializer.validated_data["email"].strip().lower()

        # Cada intento cuenta, exista o no la cuenta.
        if not limites.permitir("login_ip", limites.ip_cliente(request)) or not limites.permitir("login_correo", correo):
            auditoria.registrar("acceso_bloqueado")
            return Response({"detail": MENSAJE_BLOQUEADO}, status=status.HTTP_429_TOO_MANY_REQUESTS)

        usuario = authenticate(request, username=correo, password=serializer.validated_data["password"])
        if usuario is None or not usuario.rol:
            auditoria.registrar("acceso_fallido")
            return Response({"detail": MENSAJE_LOGIN_INVALIDO}, status=status.HTTP_401_UNAUTHORIZED)

        if temporal_vencida(usuario):
            auditoria.registrar("acceso_bloqueado", usuario=usuario, motivo="temporal_vencida")
            return Response({"detail": MENSAJE_TEMPORAL_VENCIDA}, status=status.HTTP_403_FORBIDDEN)

        # login() rota la clave de sesión y evita fijación de sesión.
        login(request, usuario)
        registrar_ingreso(request.session)
        limites.olvidar("login_correo", correo)
        auditoria.registrar("acceso", usuario=usuario)
        return Response(UsuarioSerializer(usuario).data)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UsuarioSerializer(request.user).data)
