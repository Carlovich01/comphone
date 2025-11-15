"""
Reseña (Review) Pydantic schemas
"""
from pydantic import BaseModel, Field
from datetime import datetime


class ReseñaCreate(BaseModel):
    """Create review input"""
    variante_id: int
    titulo: str = Field(..., min_length=1, max_length=150)
    contenido: str = Field(..., min_length=10, max_length=5000)


class ReseñaUpdate(BaseModel):
    """Update review input"""
    titulo: str | None = Field(None, min_length=1, max_length=150)
    contenido: str | None = Field(None, min_length=10, max_length=5000)


class Reseña(BaseModel):
    """Review model"""
    id: int
    usuario_id: int
    variante_id: int
    titulo: str | None = None
    contenido: str
    verificado: bool = False
    votos_util: int = 0
    created_at: datetime
    updated_at: datetime


class ReseñaDetallada(Reseña):
    """Review with user and variant details"""
    nombre_usuario: str
    celular_nombre: str
    variante_modelo: str | None = None
    puntaje_usuario: int | None = None
