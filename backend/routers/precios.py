"""
Precios router
Public endpoints for price information and history
"""
from fastapi import APIRouter

from schemas.precio import ResumenPrecios
from services import precio as precio_service

router = APIRouter(prefix="/precios", tags=["Precios"])


@router.get("/variante/{variante_id}", response_model=ResumenPrecios)
async def get_precios_variante(variante_id: int):
    """
    Get current prices and price history for a phone variant

    Returns:
    - Current prices from all available stores
    - Price range (min/max)
    - Cheapest store
    - Complete price history for historical charts
    """
    return await precio_service.get_precios_variante(variante_id)
