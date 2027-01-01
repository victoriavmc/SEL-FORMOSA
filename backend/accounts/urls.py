from django.urls import path

from . import views
from .clave import ConfirmarClaveView, RecuperarClaveView, RevisarInvitacionView
from .codigos import ConfirmarCodigoView, PedirCodigoView
from .cuenta import CambiarClaveView, ContactarAdministracionView
from .recuperacion import (
    ClaveTemporalView,
    CuentasEncargadaView,
    EnviarRecuperacionView,
    ExigirCambioView,
    ReenviarInvitacionView,
)

urlpatterns = [
    path("auth/csrf/", views.csrf, name="auth-csrf"),
    path("auth/login/", views.LoginView.as_view(), name="auth-login"),
    path("auth/logout/", views.LogoutView.as_view(), name="auth-logout"),
    path("auth/me/", views.MeView.as_view(), name="auth-me"),
    path("auth/recuperar/", RecuperarClaveView.as_view(), name="auth-recuperar"),
    path("auth/clave/revisar/", RevisarInvitacionView.as_view(), name="auth-clave-revisar"),
    path("auth/clave/confirmar/", ConfirmarClaveView.as_view(), name="auth-clave-confirmar"),
    path("auth/codigo/pedir/", PedirCodigoView.as_view(), name="auth-codigo-pedir"),
    path("auth/codigo/confirmar/", ConfirmarCodigoView.as_view(), name="auth-codigo-confirmar"),
    path("auth/cambiar-clave/", CambiarClaveView.as_view(), name="auth-cambiar-clave"),
    path("auth/contactar-administracion/", ContactarAdministracionView.as_view(), name="auth-contactar-administracion"),
    path("recuperacion/cuentas/", CuentasEncargadaView.as_view(), name="gestion-cuentas"),
    path("recuperacion/cuentas/<int:pk>/reenviar-invitacion/", ReenviarInvitacionView.as_view(), name="gestion-invitacion"),
    path("recuperacion/cuentas/<int:pk>/enviar-recuperacion/", EnviarRecuperacionView.as_view(), name="gestion-recuperacion"),
    path("recuperacion/cuentas/<int:pk>/clave-temporal/", ClaveTemporalView.as_view(), name="gestion-clave-temporal"),
    path("recuperacion/cuentas/<int:pk>/exigir-cambio/", ExigirCambioView.as_view(), name="gestion-exigir-cambio"),
]
