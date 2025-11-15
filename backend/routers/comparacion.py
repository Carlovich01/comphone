"""
Comparación router
Endpoints for comparing two phone variants
"""
from fastapi import APIRouter

from schemas.comparacion import ComparacionRequest, ComparacionResponse
from services import comparacion as comparacion_service

router = APIRouter(prefix="/comparacion", tags=["Comparacion"])


@router.post("/compare", response_model=ComparacionResponse)
async def comparar_variantes(request: ComparacionRequest):
    """
    Compare two phone variants side-by-side

    Returns comprehensive comparison including:
    - Detailed specifications for both variants
    - Side-by-side spec comparison with "winner" indicators
    - Current prices from all stores
    - Price comparison
    - Quality-price scores

    Public endpoint - no authentication required
    """
    return await comparacion_service.comparar_variantes(request)
