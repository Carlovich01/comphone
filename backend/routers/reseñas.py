"""
Reseñas router
Endpoints for user reviews (protected for write operations)
"""
from fastapi import APIRouter, Depends, status
from typing import List, Annotated

from schemas.reseña import Reseña, ReseñaCreate, ReseñaUpdate, ReseñaDetallada
from schemas.auth import UsuarioInDB
from services import reseña as reseña_service
from services.auth import get_current_user

router = APIRouter(prefix="/resenas", tags=["Resenas"])


@router.get("/variante/{variante_id}", response_model=List[ReseñaDetallada])
async def get_reseñas_variante(variante_id: int):
    """
    Get all reviews for a phone variant

    Public endpoint - no authentication required
    """
    return await reseña_service.get_reseñas_variante(variante_id)


@router.get("/mis-resenas", response_model=List[ReseñaDetallada])
async def get_mis_reseñas(
    current_user: Annotated[UsuarioInDB, Depends(get_current_user)]
):
    """
    Get all reviews written by the current user

    Requires authentication
    """
    return await reseña_service.get_reseñas_usuario(current_user.id)


@router.post("/", response_model=Reseña, status_code=status.HTTP_201_CREATED)
async def create_reseña(
    reseña_data: ReseñaCreate,
    current_user: Annotated[UsuarioInDB, Depends(get_current_user)]
):
    """
    Create a new review for a phone variant

    Requires authentication
    User can only have one review per variant
    """
    return await reseña_service.create_reseña(current_user.id, reseña_data)


@router.put("/{resena_id}", response_model=Reseña)
async def update_reseña(
    resena_id: int,
    reseña_data: ReseñaUpdate,
    current_user: Annotated[UsuarioInDB, Depends(get_current_user)]
):
    """
    Update an existing review

    Requires authentication
    User can only update their own reviews
    """
    return await reseña_service.update_reseña(current_user.id, resena_id, reseña_data)


@router.delete("/{resena_id}", status_code=status.HTTP_200_OK)
async def delete_reseña(
    resena_id: int,
    current_user: Annotated[UsuarioInDB, Depends(get_current_user)]
):
    """
    Delete a review

    Requires authentication
    User can only delete their own reviews
    """
    return await reseña_service.delete_reseña(current_user.id, resena_id)
