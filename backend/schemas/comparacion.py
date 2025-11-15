"""
Comparación (Comparison) Pydantic schemas
"""
from pydantic import BaseModel
from typing import Any


class ComparacionRequest(BaseModel):
    """Request to compare two variants"""
    variante_id_1: int
    variante_id_2: int


class EspecComparada(BaseModel):
    """Compared specification"""
    nombre: str
    valor_1: Any
    valor_2: Any
    mejor: int | None = None  # 1, 2, or None if equal/not comparable


class ComparacionResponse(BaseModel):
    """Comparison result"""
    variante_1: dict
    variante_2: dict
    especificaciones: list[EspecComparada]
    precios_1: list[dict] = []
    precios_2: list[dict] = []
    ganador_precio: int | None = None  # 1, 2, or None
    puntuacion_calidad_precio_1: float | None = None
    puntuacion_calidad_precio_2: float | None = None
