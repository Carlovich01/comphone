"""
Puntajes router
Endpoints for user ratings
"""
from fastapi import APIRouter, Depends, status
from typing import Annotated

from schemas.puntaje import Puntaje, PuntajeCreate, PuntajePromedio
from schemas.auth import UsuarioInDB
from services import puntaje as puntaje_service
from services.auth import get_current_user

router = APIRouter(prefix="/puntajes", tags=["Puntajes"])


@router.get("/variante/{variante_id}", response_model=PuntajePromedio)
async def get_puntaje_promedio(variante_id: int):
    """
    Get average rating for a phone variant

    Public endpoint - no authentication required
    Returns average rating and total number of votes
    """
    return await puntaje_service.get_puntaje_promedio(variante_id)


@router.get("/mi-puntaje/{variante_id}", response_model=Puntaje | None)
async def get_mi_puntaje(
    variante_id: int,
    current_user: Annotated[UsuarioInDB, Depends(get_current_user)]
):
    """
    Get current user's rating for a phone variant

    Requires authentication
    Returns None if user hasn't rated this variant
    """
    return await puntaje_service.get_puntaje_usuario(current_user.id, variante_id)


@router.post("/", response_model=Puntaje, status_code=status.HTTP_201_CREATED)
async def crear_o_actualizar_puntaje(
    puntaje_data: PuntajeCreate,
    current_user: Annotated[UsuarioInDB, Depends(get_current_user)]
):
    """
    Create or update rating for a phone variant

    Requires authentication
    If user already rated this variant, updates the existing rating
    Rating must be between 1.0 and 5.0
    """
    return await puntaje_service.crear_o_actualizar_puntaje(current_user.id, puntaje_data)
