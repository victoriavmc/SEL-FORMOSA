"""Operaciones del catálogo. Cada cambio queda registrado en la auditoría dentro de la misma transacción.

La foto se procesa ANTES de abrir la transacción (es trabajo de CPU, no de base), así la
transacción SQLite queda corta. Si la base falla después, el archivo nuevo se borra.
"""

from django.db import transaction
from django.utils import timezone

from . import pricing
from .fotos import borrar_foto, procesar_foto
from .models import Producto, RegistroAuditoria

CAMPOS_EDITABLES = ["nombre", "presentacion", "marca", "descripcion", "precio_lista", "precio_efectivo", "en_oferta"]


def _auditar(usuario, accion, producto, detalle=None):
    RegistroAuditoria.objects.create(
        usuario=usuario if getattr(usuario, "pk", None) else None,
        accion=accion,
        producto_id=producto.pk,
        producto_nombre=producto.nombre,
        detalle=detalle or {},
    )


def _foto_en_uso(ruta: str) -> bool:
    return Producto.objects.filter(foto=ruta).exists()


def _borrar_si_no_se_usa(ruta: str) -> None:
    if ruta and not _foto_en_uso(ruta):
        borrar_foto(ruta)


def crear_producto(usuario, datos, archivo_foto):
    pricing.validar_precios(datos["precio_lista"], datos.get("precio_efectivo"))
    ruta = procesar_foto(archivo_foto)
    try:
        with transaction.atomic():
            producto = Producto.objects.create(
                **{campo: datos[campo] for campo in CAMPOS_EDITABLES if campo in datos},
                foto=ruta,
                estado=Producto.Estado.PUBLICADO,  # al guardar un producto nuevo, queda publicado
                creado_por=usuario,
                actualizado_por=usuario,
            )
            _auditar(usuario, "crear", producto)
    except Exception:
        borrar_foto(ruta)
        raise
    return producto


def editar_producto(usuario, producto, datos, archivo_foto=None):
    cambios = {campo: datos[campo] for campo in CAMPOS_EDITABLES if campo in datos}
    precio_lista = cambios.get("precio_lista", producto.precio_lista)
    precio_efectivo = cambios.get("precio_efectivo", producto.precio_efectivo)
    pricing.validar_precios(precio_lista, precio_efectivo)

    ruta_nueva = procesar_foto(archivo_foto) if archivo_foto is not None else None
    antigua_foto = producto.foto if ruta_nueva else None
    try:
        with transaction.atomic():
            if ruta_nueva:
                cambios["foto"] = ruta_nueva
            for campo, valor in cambios.items():
                setattr(producto, campo, valor)
            producto.actualizado_por = usuario
            producto.save()
            _auditar(usuario, "editar", producto, {"campos": sorted(cambios)})
    except Exception:
        if ruta_nueva:
            borrar_foto(ruta_nueva)
        raise

    # La foto anterior se borra sólo después de guardar, y si ningún otro producto la usa.
    if antigua_foto:
        _borrar_si_no_se_usa(antigua_foto)
    return producto


def cambiar_estado(usuario, producto, accion):
    """accion: publicar, pausar, borrador, eliminar (va a la papelera) o restaurar (vuelve en pausa).

    Borrador y pausado son estados independientes: ninguno implica el otro.
    """
    if accion == "pausar":
        producto.estado = Producto.Estado.PAUSADO
    elif accion == "borrador":
        if producto.estado == Producto.Estado.ELIMINADO:
            raise ValueError("Restaurá el producto antes de cambiarlo a borrador.")
        producto.estado = Producto.Estado.BORRADOR
    elif accion == "publicar":
        if producto.estado == Producto.Estado.ELIMINADO:
            raise ValueError("Restaurá el producto antes de publicarlo.")
        producto.estado = Producto.Estado.PUBLICADO
    elif accion == "eliminar":
        producto.estado = Producto.Estado.ELIMINADO
        producto.eliminado_en = timezone.now()
    elif accion == "restaurar":
        if producto.estado != Producto.Estado.ELIMINADO:
            raise ValueError("Solo se restauran productos de la papelera.")
        producto.estado = Producto.Estado.PAUSADO
        producto.eliminado_en = None
    else:
        raise ValueError("Acción no válida.")
    with transaction.atomic():
        producto.actualizado_por = usuario
        producto.save(update_fields=["estado", "eliminado_en", "actualizado_por", "actualizado_en"])
        _auditar(usuario, accion, producto)
    return producto


def cambiar_orden(usuario, producto, posicion):
    """Orden manual dentro del carrusel (después de las ofertas). Menor número = más arriba (aparece antes)."""
    if not isinstance(posicion, int) or isinstance(posicion, bool) or posicion < 0 or posicion > 10000:
        raise ValueError("El orden tiene que ser un número entre 0 y 10000.")
    with transaction.atomic():
        producto.orden_carrusel = posicion
        producto.actualizado_por = usuario
        producto.save(update_fields=["orden_carrusel", "actualizado_por", "actualizado_en"])
        _auditar(usuario, "orden", producto, {"orden_carrusel": posicion})
    return producto


def eliminar_definitivamente(usuario, producto):
    if producto.estado != Producto.Estado.ELIMINADO:
        raise ValueError("Primero mandá el producto a la papelera.")
    foto = producto.foto
    with transaction.atomic():
        _auditar(usuario, "eliminar_definitivo", producto)
        producto.delete()
    _borrar_si_no_se_usa(foto)
