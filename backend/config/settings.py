"""Configuración de SEL. Todos los valores sensibles vienen de variables de entorno.

Desarrollo local: copiar .env.example a .env (no versionado).
Producción: las variables se definen en el servidor; DEBUG debe ser False.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_str(name: str, default: str) -> str:
    """Variable presente pero vacía = se usa el default (nunca queda en blanco)."""
    return (os.environ.get(name) or "").strip() or default


def env_bool(name: str, default: bool = False) -> bool:
    valor = (os.environ.get(name) or "").strip().lower()
    if not valor:
        return default
    return valor in {"1", "true", "yes", "on"}


def env_list(name: str, default: str = "") -> list[str]:
    valor = env_str(name, default)
    return [item.strip() for item in valor.split(",") if item.strip()]


DEBUG = env_bool("DJANGO_DEBUG", False)

# Dirección pública del frontend. Los enlaces de contraseña apuntan acá.
FRONTEND_URL = env_str("SEL_FRONTEND_URL", "http://localhost:5173").rstrip("/")

SECRET_KEY = env_str("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if DEBUG:
        # Solo para desarrollo local. En producción la clave es obligatoria.
        SECRET_KEY = "desarrollo-local-no-usar-en-produccion"
    else:
        raise RuntimeError("Falta la variable DJANGO_SECRET_KEY.")

ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
if not DEBUG:
    # En producción estas variables son obligatorias: no se aceptan los valores por defecto de desarrollo.
    if not (os.environ.get("DJANGO_ALLOWED_HOSTS") or "").strip():
        raise RuntimeError("Falta DJANGO_ALLOWED_HOSTS en producción.")
    if not (os.environ.get("SEL_FRONTEND_URL") or "").strip():
        raise RuntimeError("Falta SEL_FRONTEND_URL en producción (base de los enlaces de recuperación).")

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "django.contrib.sessions",
    "django.contrib.staticfiles",
    "rest_framework",
    "accounts",
    "catalog",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "config.middleware.SecurityHeadersMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

# Plantillas: sólo para los correos HTML de SEL (accounts/templates/correo).
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": []},
    }
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": env_str("SQLITE_PATH", str(BASE_DIR / "data" / "sel.sqlite3")),
        "OPTIONS": {
            # WAL: lecturas sin bloquear escrituras. journal_size_limit recorta el archivo WAL
            # tras cada checkpoint, así no crece sin límite. synchronous=NORMAL es seguro en WAL.
            "init_command": (
                "PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL; PRAGMA foreign_keys=ON;"
                " PRAGMA busy_timeout=5000; PRAGMA journal_size_limit=67108864;"
            ),
            "transaction_mode": "IMMEDIATE",
        },
    }
}

AUTH_USER_MODEL = "accounts.Usuario"

# Argon2id explícito (ver config/hashers.py). Argon2 queda para validar hashes anteriores.
PASSWORD_HASHERS = [
    "config.hashers.Argon2idHasher",
    "django.contrib.auth.hashers.Argon2PasswordHasher",
]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "es-ar"
TIME_ZONE = "America/Argentina/Buenos_Aires"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"

# Fotos de productos: se guardan en disco, ya convertidas a WebP.
MEDIA_URL = "/media/"
MEDIA_ROOT = env_str("MEDIA_ROOT", str(BASE_DIR / "media"))
FOTO_TAMANO_MAXIMO_BYTES = 5 * 1024 * 1024
FOTO_LADO_MINIMO = 600
FOTO_LADO_MAXIMO = 1600
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Sesiones: cookie HttpOnly, sin localStorage. Vence tras 8 horas de inactividad.
SESSION_ENGINE = "django.contrib.sessions.backends.db"
SESSION_COOKIE_NAME = "sel_sesion"
SESSION_COOKIE_AGE = 8 * 60 * 60
SESSION_SAVE_EVERY_REQUEST = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_EXPIRE_AT_BROWSER_CLOSE = True

CSRF_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_HTTPONLY = False  # El frontend lee el token y lo envía en X-CSRFToken.

PRODUCTION = not DEBUG

# Modo demostración: datos ficticios, sin correos reales. Nunca junto con DEBUG apagado.
SEL_MODO_DEMO = env_bool("SEL_MODO_DEMO", False)
if SEL_MODO_DEMO and not DEBUG:
    raise RuntimeError("SEL_MODO_DEMO no puede estar activo en producción (DJANGO_DEBUG=False).")
SESSION_COOKIE_SECURE = PRODUCTION
CSRF_COOKIE_SECURE = PRODUCTION
SECURE_SSL_REDIRECT = PRODUCTION
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https") if PRODUCTION else None
# HSTS progresivo: 5 minutos al principio; subir a un año sólo tras validar HTTPS en el VPS
# (ver deploy/VALIDACION-VPS.md). Nunca se activa preload.
SECURE_HSTS_SECONDS = int(env_str("SEL_HSTS_SEGUNDOS", "300")) if PRODUCTION else 0
# Sin subdominios: si el dominio tiene otros servicios por HTTP, no deben quedar bloqueados.
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"

CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS", "")

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.SessionAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "UNAUTHENTICATED_USER": None,
}

# Límites de intentos: se guardan en la base (ver accounts/limites.py), así son
# compartidos entre todos los workers de Gunicorn. No se usa el throttling de DRF.

# Correo: en desarrollo se imprime en consola. En producción se configura SMTP en el .env.
# Variables de correo: SOLO EMAIL_* (no existe MAIL_*). Gmail exige que el remitente sea la
# cuenta autenticada, así que EMAIL_REMITENTE se completa con EMAIL_HOST_USER por defecto.
EMAIL_BACKEND = env_str("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
if SEL_MODO_DEMO:
    # En demostración no sale ningún correo real, aunque EMAIL_BACKEND esté configurado.
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
EMAIL_HOST = env_str("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(env_str("EMAIL_PORT", "587"))
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
# Si el proveedor no responde, el envío falla rápido y se registra, sin bloquear al visitante.
EMAIL_TIMEOUT = int(env_str("EMAIL_TIMEOUT", "20"))
EMAIL_HOST_USER = env_str("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = env_str("EMAIL_HOST_PASSWORD", "")
DEFAULT_FROM_EMAIL = env_str("EMAIL_REMITENTE", "") or EMAIL_HOST_USER or "SEL <no-responder@localhost>"

# Los enlaces para crear o restablecer la contraseña vencen a los 15 minutos y son de un solo uso.
PASSWORD_RESET_TIMEOUT = 900

# Detrás de Caddy, la IP real del visitante llega en X-Forwarded-For.
# Activar sólo cuando el servidor esté detrás de ese proxy (producción).
SEL_PROXY_CONFIABLE = env_bool("SEL_PROXY_CONFIABLE", False)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"consola": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["consola"], "level": "INFO"},
}
