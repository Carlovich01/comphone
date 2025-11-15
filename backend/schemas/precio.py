"""
Precio (Price) Pydantic schemas
"""
from pydantic import BaseModel
from datetime import datetime


class Precio(BaseModel):
    """Price model"""
    id: int
    variante_id: int
    tienda: str
    nombre_tienda_vendedora: str | None = None
    nombre_producto: str
    precio: float | None = None
    precio_texto: str | None = None
    url_producto: str
    imagen_url: str | None = None
    fecha_scraping: datetime


class PrecioActual(BaseModel):
    """Current price by store"""
    id: int
    tienda: str
    nombre_tienda_vendedora: str | None = None
    nombre_producto: str | None = None
    precio: float | None = None
    precio_texto: str | None = None
    url_producto: str
    imagen_url: str | None = None
    fecha_scraping: datetime


class PrecioHistorico(BaseModel):
    """Historical price point"""
    fecha: datetime
    precio: float
    tienda: str
    nombre_tienda_vendedora: str | None = None


class ResumenPrecios(BaseModel):
    """Price summary for a variant"""
    variante_id: int
    precio_actual_min: float | None = None
    precio_actual_max: float | None = None
    tienda_mas_barata: str | None = None
    precios_por_tienda: list[PrecioActual] = []
    historico: list[PrecioHistorico] = []
