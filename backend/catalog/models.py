from django.conf import settings
from django.db import models
from django.db.models import F, Q


class Producto(models.Model):
    """Producto del catálogo. Los precios son pesos enteros; el ahorro y el porcentaje se calculan al leer."""

    class Estado(models.TextChoices):
        PUBLICADO = "publicado", "Publicado"
        BORRADOR = "borrador", "Borrador"
        PAUSADO = "pausado", "Pausado"
        ELIMINADO = "eliminado", "En papelera"

    nombre = models.CharField("nombre", max_length=120)
    presentacion = models.CharField("presentación", max_length=120)
    marca = models.CharField("marca", max_length=80, blank=True)
    descripcion = models.CharField("descripción", max_length=500, blank=True)
    foto = models.CharField("foto", max_length=255)  # ruta relativa a MEDIA_ROOT, ya en WebP
    precio_lista = models.PositiveIntegerField("precio de lista")
    precio_efectivo = models.PositiveIntegerField("precio en efectivo", null=True, blank=True)
    en_oferta = models.BooleanField("en oferta", default=False)
    orden_carrusel = models.PositiveIntegerField("orden en el carrusel", default=0)
    estado = models.CharField("estado", max_length=12, choices=Estado.choices, default=Estado.BORRADOR)
    eliminado_en = models.DateTimeField(null=True, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    actualizado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    class Meta:
        ordering = ["nombre", "id"]
        constraints = [
            models.CheckConstraint(check=Q(precio_lista__gt=0), name="producto_precio_lista_positivo"),
            models.CheckConstraint(
                check=Q(precio_efectivo__isnull=True)
                | (Q(precio_efectivo__gt=0) & Q(precio_efectivo__lt=F("precio_lista"))),
                name="producto_efectivo_menor_que_lista",
            ),
        ]
        indexes = [models.Index(fields=["estado"])]

    def __str__(self):
        return self.nombre


class RegistroAuditoria(models.Model):
    """Quién hizo qué con cada producto. Se conserva aunque el producto se borre definitivamente."""

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    accion = models.CharField(max_length=30)
    producto_id = models.PositiveIntegerField(null=True)
    producto_nombre = models.CharField(max_length=120, blank=True)
    detalle = models.JSONField(default=dict, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creado_en", "-id"]

    def __str__(self):
        return f"{self.accion} #{self.producto_id}"
