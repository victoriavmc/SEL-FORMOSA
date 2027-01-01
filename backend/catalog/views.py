from decimal import Decimal

from django.conf import settings
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.http import HttpResponse
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts import auditoria
from accounts.permisos import EsEncargada

from . import pdf, pricing, servicios
from .fotos import ErrorFoto
from .models import Producto
from .serializers import ProductoAdminSerializer, ProductoEntradaSerializer, ProductoPublicoSerializer


def _error(mensaje, codigo=status.HTTP_400_BAD_REQUEST):
    return Response({"detail": mensaje}, status=codigo)


def _objeto(pk):
    return get_object_or_404(Producto, pk=pk)


class ProductosView(APIView):
    """Listado del panel (sin la papelera) y alta de productos."""

    permission_classes = [EsEncargada]
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request):
        qs = Producto.objects.exclude(estado=Producto.Estado.ELIMINADO)
        estado = request.query_params.get("estado")
        if estado in {Producto.Estado.PUBLICADO, Producto.Estado.BORRADOR, Producto.Estado.PAUSADO}:
            qs = qs.filter(estado=estado)
        texto = (request.query_params.get("q") or "").strip()
        if texto:
            qs = qs.filter(Q(nombre__icontains=texto) | Q(marca__icontains=texto))
        return Response(ProductoAdminSerializer(qs, many=True).data)

    def post(self, request):
        entrada = ProductoEntradaSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        foto = request.FILES.get("foto")
        if foto is None:
            return _error("Cargá una foto del producto.")
        try:
            producto = servicios.crear_producto(request.user, entrada.validated_data, foto)
        except (pricing.ErrorPrecio, ErrorFoto) as error:
            return _error(str(error))
        return Response(ProductoAdminSerializer(producto).data, status=status.HTTP_201_CREATED)


class ProductoDetalleView(APIView):
    permission_classes = [EsEncargada]
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request, pk):
        return Response(ProductoAdminSerializer(_objeto(pk)).data)

    def patch(self, request, pk):
        producto = _objeto(pk)
        if producto.estado == Producto.Estado.ELIMINADO:
            return _error("Restaurá el producto antes de editarlo.")
        entrada = ProductoEntradaSerializer(data={**ProductoAdminSerializer(producto).data, **request.data.dict()}, partial=False)
        entrada.is_valid(raise_exception=True)
        try:
            producto = servicios.editar_producto(request.user, producto, entrada.validated_data, request.FILES.get("foto"))
        except (pricing.ErrorPrecio, ErrorFoto) as error:
            return _error(str(error))
        return Response(ProductoAdminSerializer(producto).data)


class AccionProductoView(APIView):
    """publicar, pausar, borrador, eliminar (a la papelera) o restaurar."""

    permission_classes = [EsEncargada]
    parser_classes = [JSONParser, FormParser, MultiPartParser]

    def post(self, request, pk, accion):
        producto = _objeto(pk)
        try:
            producto = servicios.cambiar_estado(request.user, producto, accion)
        except ValueError as error:
            return _error(str(error))
        return Response(ProductoAdminSerializer(producto).data)


class PapeleraView(APIView):
    permission_classes = [EsEncargada]

    def get(self, request):
        qs = Producto.objects.filter(estado=Producto.Estado.ELIMINADO)
        return Response(ProductoAdminSerializer(qs, many=True).data)


class EliminarDefinitivoView(APIView):
    permission_classes = [EsEncargada]

    def delete(self, request, pk):
        producto = _objeto(pk)
        try:
            servicios.eliminar_definitivamente(request.user, producto)
        except ValueError as error:
            return _error(str(error))
        return Response(status=status.HTTP_204_NO_CONTENT)


class SugerenciaPrecioView(APIView):
    """Ayuda para el panel: dado un precio, devuelve el sugerido del otro y las opciones en centenas."""

    permission_classes = [EsEncargada]

    def get(self, request):
        lista = request.query_params.get("lista")
        efectivo = request.query_params.get("efectivo")
        try:
            if lista:
                valor = int(lista)
                pricing.validar_precios(valor, None)
                sugerido = pricing.sugerir_efectivo(valor)
                campo = "efectivo"
            elif efectivo:
                valor = int(efectivo)
                if valor <= 0:
                    raise pricing.ErrorPrecio("El precio debe ser mayor a cero.")
                sugerido = pricing.sugerir_lista(valor)
                campo = "lista"
            else:
                return _error("Indicá el precio de lista o el precio en efectivo.")
        except (ValueError, pricing.ErrorPrecio) as error:
            return _error(str(error))
        return Response({
            "campo": campo,
            "sugerido": str(sugerido),
            "opciones": pricing.opciones_centenas(sugerido),
            "factor": str(pricing.FACTOR_EFECTIVO),
        })


class ProductosPublicadosView(ListAPIView):
    """Público: solo productos publicados. Pausados y eliminados nunca salen de acá."""

    permission_classes = [AllowAny]
    authentication_classes: list = []
    serializer_class = ProductoPublicoSerializer

    def get_queryset(self):
        # Ofertas primero; después el orden manual; por último el nombre.
        return Producto.objects.filter(estado=Producto.Estado.PUBLICADO).order_by("-en_oferta", "orden_carrusel", "nombre", "id")


class OrdenProductoView(APIView):
    """Orden manual del producto en el carrusel público."""

    permission_classes = [EsEncargada]
    parser_classes = [JSONParser, FormParser]

    def post(self, request, pk):
        producto = _objeto(pk)
        try:
            posicion = int(request.data.get("orden"))
        except (TypeError, ValueError):
            return _error("El orden tiene que ser un número.")
        try:
            producto = servicios.cambiar_orden(request.user, producto, posicion)
        except ValueError as error:
            return _error(str(error))
        return Response(ProductoAdminSerializer(producto).data)


class ExportarPdfView(APIView):
    """PDF del catálogo. Solo productos publicados: borradores y pausados nunca salen.

    Se genera en memoria y se devuelve en la misma respuesta: no queda ningún archivo en el servidor.
    """

    permission_classes = [EsEncargada]
    parser_classes = [JSONParser]

    def post(self, request):
        todos = request.data.get("todos") is True
        portada = request.data.get("portada") is True
        qs = Producto.objects.filter(estado=Producto.Estado.PUBLICADO)
        if not todos:
            ids = request.data.get("ids")
            if not isinstance(ids, list) or not ids or not all(isinstance(pk, int) for pk in ids):
                return _error("Elegí al menos un producto publicado o pedí todos.")
            qs = qs.filter(pk__in=ids)

        productos = list(qs.order_by("nombre", "id")[: pdf.MAX_PRODUCTOS + 1])
        if not productos:
            return _error("No hay productos publicados para exportar.")
        if len(productos) > pdf.MAX_PRODUCTOS:
            return _error(f"Un PDF puede tener hasta {pdf.MAX_PRODUCTOS} productos. Elegí menos.")

        contenido = pdf.generar(productos, portada=portada)
        auditoria.registrar("exportar_pdf", usuario=request.user, productos=len(productos), portada=portada)
        respuesta = HttpResponse(contenido, content_type="application/pdf")
        respuesta["Content-Disposition"] = 'attachment; filename="catalogo-sel.pdf"'
        return respuesta
