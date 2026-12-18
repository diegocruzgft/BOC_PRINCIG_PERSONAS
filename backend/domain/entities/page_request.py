"""Solicitud de pagina de una grilla (MPP_002): objeto de valor del dominio, sin SQL ni HTTP. Lo arma el caso de uso a partir de
la consulta y lo consume el repositorio, que resuelve filtro, orden y pagina en la base (OFFSET/FETCH)."""
from dataclasses import dataclass


@dataclass
class PageRequest:
    page: int        # >= 1
    size: int        # 10 | 30 | 50 (config.PAGE_SIZES); lo valida el caso de uso
    sort: str        # atributo logico del campo de orden principal (lista blanca de las columnas del repositorio)
    direction: str   # 'asc' | 'desc'; solo del campo principal: el resto del orden por defecto se mantiene como desempate
