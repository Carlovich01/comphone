"""
Favorito (Favorite) Pydantic schemas
"""
from pydantic import BaseModel
from datetime import datetime


class FavoritoCreate(BaseModel):
    """Create favorite input"""
    variante_id: int


class Favorito(BaseModel):
    """Favorite model"""
    id: int
    usuario_id: int
    variante_id: int
    fecha_guardado: datetime


class FavoritoDetallado(Favorito):
    """Favorite with variant details"""
    celular_nombre: str
    variante_modelo: str | None = None
    ram_gb: int | None = None
    almacenamiento_gb: int | None = None
    imagen_url: str | None = None
    precio_actual: float | None = None
