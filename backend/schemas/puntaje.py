"""
Puntaje (Rating) Pydantic schemas
"""
from pydantic import BaseModel, Field
from datetime import datetime


class PuntajeCreate(BaseModel):
    """Create/Update rating input"""
    variante_id: int
    puntaje: float = Field(..., ge=1.0, le=5.0, description="Rating from 1.0 to 5.0")


class Puntaje(BaseModel):
    """Rating model"""
    id: int
    usuario_id: int
    variante_id: int
    puntaje: float
    created_at: datetime
    updated_at: datetime


class PuntajePromedio(BaseModel):
    """Average rating for a variant"""
    variante_id: int
    puntaje_promedio: float
    total_votos: int
