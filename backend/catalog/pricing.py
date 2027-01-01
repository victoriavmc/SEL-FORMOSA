"""Reglas de precio de SEL. Único lugar donde se calculan sugerencias, ahorro y porcentajes.

El 25 % de referencia es solo una ayuda del panel: el administrador puede usar cualquier importe
válido. Los importes guardados son pesos enteros; las sugerencias se calculan con decimales exactos.
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Optional

FACTOR_EFECTIVO = Decimal("0.75")  # efectivo = lista × 0,75 (25 % de referencia)
CENTAVO = Decimal("0.01")
UNO_DECIMAL = Decimal("0.1")


class ErrorPrecio(ValueError):
    pass


def _centavos(valor: Decimal) -> Decimal:
    return valor.quantize(CENTAVO, rounding=ROUND_HALF_UP)


def sugerir_efectivo(lista: int) -> Decimal:
    return _centavos(Decimal(lista) * FACTOR_EFECTIVO)


def sugerir_lista(efectivo: int) -> Decimal:
    return _centavos(Decimal(efectivo) / FACTOR_EFECTIVO)


def opciones_centenas(valor: Decimal) -> list[int]:
    """Importes terminados en 00 alrededor del sugerido: la centena inferior y la superior.
    Si el sugerido ya termina en 00, se conserva."""
    entero = int(valor)  # valores positivos: truncar equivale a redondear hacia abajo
    if Decimal(entero) == valor and entero % 100 == 0:
        return [entero]
    inferior = (entero // 100) * 100
    return [inferior, inferior + 100]


def validar_precios(lista: int, efectivo: Optional[int]) -> None:
    if not isinstance(lista, int) or lista <= 0:
        raise ErrorPrecio("El precio de lista debe ser mayor a cero.")
    if efectivo is None:
        return
    if not isinstance(efectivo, int) or efectivo <= 0:
        raise ErrorPrecio("El precio en efectivo debe ser mayor a cero.")
    if efectivo >= lista:
        raise ErrorPrecio("El precio en efectivo debe ser menor al precio de lista.")


@dataclass(frozen=True)
class Resumen:
    lista: int
    efectivo: Optional[int]
    ahorro: Optional[int]
    porcentaje_ahorro: Optional[Decimal]


def resumen(lista: int, efectivo: Optional[int]) -> Resumen:
    """Ahorro y porcentaje calculados con los valores guardados, nunca con la sugerencia."""
    if efectivo is None:
        return Resumen(lista=lista, efectivo=None, ahorro=None, porcentaje_ahorro=None)
    ahorro = lista - efectivo
    porcentaje = (Decimal(ahorro) * 100 / Decimal(lista)).quantize(UNO_DECIMAL, rounding=ROUND_HALF_UP)
    return Resumen(lista=lista, efectivo=efectivo, ahorro=ahorro, porcentaje_ahorro=porcentaje)
