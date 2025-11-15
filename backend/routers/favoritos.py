"""
Favoritos router
Protected endpoints for user favorites
"""
from fastapi import APIRouter, Depends, status
from typing import List, Annotated

from schemas.favorito import Favorito, FavoritoDetallado, FavoritoCreate
from schemas.auth import UsuarioInDB
from services import favorito as favorito_service
from services.auth import get_current_user

router = APIRouter(
    prefix="/favoritos",
    tags=["Favoritos"],
    dependencies=[Depends(get_current_user)]
)


@router.get("/", response_model=List[FavoritoDetallado])
async def get_favoritos(
    current_user: Annotated[UsuarioInDB, Depends(get_current_user)]
):
    """
    Get all favorites for the current user

    Requires authentication
    """
    return await favorito_service.get_favoritos_usuario(current_user.id)


@router.post("/", response_model=Favorito, status_code=status.HTTP_201_CREATED)
async def add_favorito(
    favorito_data: FavoritoCreate,
    current_user: Annotated[UsuarioInDB, Depends(get_current_user)]
):
    """
    Add a phone variant to favorites

    Requires authentication
    """
    return await favorito_service.add_favorito(current_user.id, favorito_data)


@router.delete("/{favorito_id}", status_code=status.HTTP_200_OK)
async def remove_favorito(
    favorito_id: int,
    current_user: Annotated[UsuarioInDB, Depends(get_current_user)]
):
    """
    Remove a phone variant from favorites

    Requires authentication
    """
    return await favorito_service.remove_favorito(current_user.id, favorito_id)
