from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.utils import timezone


class UsuarioManager(BaseUserManager):
    def _crear(self, email, password, **extra):
        if not email:
            raise ValueError("El correo electrónico es obligatorio.")
        usuario = self.model(email=self.normalize_email(email).lower(), **extra)
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario

    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._crear(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra["is_staff"] = True
        extra["is_superuser"] = True
        return self._crear(email, password, **extra)


class Usuario(AbstractBaseUser, PermissionsMixin):
    """Cuenta de acceso al panel. Se identifica por correo.

    Las cuentas de SEL son pocas y se crean desde la línea de comandos
    (`python manage.py crear_usuario`). No hay registro público.
    """

    class Rol(models.TextChoices):
        # Sin rol la cuenta no tiene acceso a nada (denegado por defecto).
        ENCARGADA = "encargada", "Encargada de productos"
        RECUPERACION = "recuperacion", "Administrador de recuperación"

    email = models.EmailField("correo electrónico", unique=True)
    nombre = models.CharField("nombre", max_length=80, blank=True)
    apellido = models.CharField("apellido", max_length=80, blank=True)
    rol = models.CharField("rol", max_length=20, choices=Rol.choices, blank=True, default="")
    # Contraseña temporal: la persona debe cambiarla antes de usar el panel.
    must_change_password = models.BooleanField("debe cambiar la contraseña", default=False)
    clave_temporal_vence_en = models.DateTimeField("vencimiento de la contraseña temporal", null=True, blank=True)
    is_active = models.BooleanField("activa", default=True)
    is_staff = models.BooleanField("acceso a administración técnica", default=False)
    date_joined = models.DateTimeField("fecha de alta", default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UsuarioManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.email


class LimiteIntento(models.Model):
    """Contador de intentos por clave (IP, correo o cuenta) dentro de una ventana de tiempo.

    Vive en la base y no en memoria: así el límite es el mismo en todos los workers.
    La clave nunca guarda el correo en claro: es un hash (ver accounts/limites.py).
    """

    clave = models.CharField(max_length=80, unique=True)
    inicio = models.DateTimeField()
    cantidad = models.PositiveIntegerField(default=0)

    class Meta:
        indexes = [models.Index(fields=["inicio"])]

    def __str__(self):
        return self.clave


class CodigoAcceso(models.Model):
    """Código de 6 dígitos para que la administración cambie su contraseña. Se guarda sólo el hash."""

    usuario = models.ForeignKey("accounts.Usuario", on_delete=models.CASCADE, related_name="codigos_acceso")
    codigo_hash = models.CharField(max_length=128)
    creado_en = models.DateTimeField(auto_now_add=True)
    vence_en = models.DateTimeField()
    intentos = models.PositiveSmallIntegerField(default=0)
    usado = models.BooleanField(default=False)

    class Meta:
        ordering = ["-creado_en"]
