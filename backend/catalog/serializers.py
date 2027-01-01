from django.conf import settings
from rest_framework import serializers

from . import pricing
from .models import Producto


class ProductoAdminSerializer(serializers.ModelSerializer):
    """Vista del panel: incluye estado y el resumen de precios calculado con los valores guardados."""

    foto_url = serializers.SerializerMethodField()
    resumen = serializers.SerializerMethodField()

    class Meta:
        model = Producto
        fields = [
            "id", "nombre", "presentacion", "marca", "descripcion", "foto_url",
            "precio_lista", "precio_efectivo", "en_oferta", "estado", "eliminado_en",
            "resumen", "orden_carrusel", "creado_en", "actualizado_en",
        ]
        read_only_fields = fields

    def get_foto_url(self, obj):
        return f"{settings.MEDIA_URL}{obj.foto}"

    def get_resumen(self, obj):
        r = pricing.resumen(obj.precio_lista, obj.precio_efectivo)
        return {
            "ahorro": r.ahorro,
            "porcentaje_ahorro": str(r.porcentaje_ahorro) if r.porcentaje_ahorro is not None else None,
        }


class ProductoEntradaSerializer(serializers.Serializer):
    """Datos que el panel envía al crear o editar. La foto viaja aparte, como archivo."""

    nombre = serializers.CharField(max_length=120)
    presentacion = serializers.CharField(max_length=120)
    marca = serializers.CharField(max_length=80, required=False, allow_blank=True, default="")
    descripcion = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
    precio_lista = serializers.IntegerField(min_value=1)
    precio_efectivo = serializers.IntegerField(min_value=1, required=False, allow_null=True, default=None)
    en_oferta = serializers.BooleanField(required=False, default=False)

    def validate(self, datos):
        try:
            pricing.validar_precios(datos["precio_lista"], datos.get("precio_efectivo"))
        except pricing.ErrorPrecio as error:
            raise serializers.ValidationError(str(error))
        return datos


class ProductoPublicoSerializer(serializers.ModelSerializer):
    """Lo que ve cualquier visitante: solo campos de venta, nunca estado ni auditoría."""

    foto_url = serializers.SerializerMethodField()
    resumen = serializers.SerializerMethodField()

    class Meta:
        model = Producto
        fields = [
            "id", "nombre", "presentacion", "marca", "descripcion", "foto_url",
            "precio_lista", "precio_efectivo", "en_oferta", "resumen",
        ]
        read_only_fields = fields

    def get_foto_url(self, obj):
        return f"{settings.MEDIA_URL}{obj.foto}"

    def get_resumen(self, obj):
        r = pricing.resumen(obj.precio_lista, obj.precio_efectivo)
        return {
            "ahorro": r.ahorro,
            "porcentaje_ahorro": str(r.porcentaje_ahorro) if r.porcentaje_ahorro is not None else None,
        }
