"""Declaracion de una columna de un parametro de Vivienda: encabezado del Excel, atributo de la entidad, tipo y reglas
(rango, llave, filtro). Es la regla de negocio de cada HU; la declara su caso de uso de cargue (COLUMNS) y la reutilizan
la consulta y la edicion. Sin SQL: el nombre fisico de la columna lo mapea solo el repositorio.

Tipos (kind):
  catalog      texto validado contra un catalogo leido de la base (nunca listas fijas)
  int          entero en [lo, hi]
  pct          porcentaje guardado como FRACCION decimal (0.125 = 12,5 %), rango [lo, hi], 4 decimales
  pct_points   porcentaje en PUNTOS (12.5 = 12,5 %): solo el piloto VIV_018, que se conserva tal cual
  bool         Si / No"""
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

INT32_MAX = 2**31 - 1
INT64_MAX = 2**63 - 1


def D(x):
    return Decimal(str(x))


@dataclass(frozen=True)
class HomeLoanParamColumn:
    header: str                      # encabezado del Excel, tal cual la HU
    attr: str                        # atributo de la entidad (mismo nombre en API, caso de uso, repositorio y dominio)
    kind: str
    label: Optional[str] = None      # titulo visible de la grilla
    catalog: Optional[str] = None    # nombre del catalogo (kind catalog)
    lo: Optional[Decimal] = None
    hi: Optional[Decimal] = None
    key: bool = False                # forma parte de la llave unica
    filter: bool = False             # filtro de la grilla
    plazo_de_producto: bool = False  # el valor debe existir en los plazos del producto fijo (PRODUCTO_VIVIENDA)
    plazo_con: Optional[str] = None  # atributo Producto de la misma fila: el par (producto, plazo) debe existir
    round4: bool = False             # pct: redondear a 4 decimales en lugar de rechazar (solo si la HU lo dice)

    @property
    def title(self):
        return self.label or self.header.replace("_", " ")
