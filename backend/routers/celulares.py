"""
Celulares router
Public endpoints for browsing and searching phones
"""
from fastapi import APIRouter, Depends, Query
from typing import List

from schemas.celular import (
    Celular,
    CelularConVariantes,
    CelularDetallado,
    FiltrosBusqueda
)
from services import celular as celular_service

router = APIRouter(prefix="/celulares", tags=["Celulares"])


@router.get("/", response_model=List[CelularConVariantes])
async def list_celulares():
    """
    Get all phones with their variants (no filters)

    Returns list of phones with basic variant information
    """
    return await celular_service.get_celulares_with_variants()


@router.get("/search", response_model=dict)
async def search_celulares(
    q: str | None = Query(None, description="Search query"),
    marca: str | None = Query(None, description="Filter by brand name"),
    sistema_operativo: str | None = Query(None, description="Filter by operating system name"),
    precio_min: float | None = Query(None, ge=0),
    precio_max: float | None = Query(None, ge=0),
    ram_min: int | None = Query(None, ge=0),
    ram_max: int | None = Query(None, ge=0),
    almacenamiento_min: float | None = Query(None, ge=0),
    almacenamiento_max: float | None = Query(None, ge=0),
    bateria_min: int | None = Query(None, ge=0),
    tiene_5g: bool | None = Query(None),
    pantalla_min: float | None = Query(None, ge=0),
    pantalla_max: float | None = Query(None, ge=0),
    so_id: int | None = Query(None),
    ordenar_por: str = Query("nombre", description="nombre, precio_asc, precio_desc, fecha"),
    pagina: int = Query(1, ge=1),
    limite: int = Query(20, ge=1, le=100)
):
    """
    Search phones with filters and pagination

    Returns:
    - **data**: List of phones
    - **total**: Total count of results
    - **pagina**: Current page
    - **limite**: Results per page
    - **total_paginas**: Total pages
    """
    filtros = FiltrosBusqueda(
        q=q,
        marca=marca,
        sistema_operativo=sistema_operativo,
        precio_min=precio_min,
        precio_max=precio_max,
        ram_min=ram_min,
        ram_max=ram_max,
        almacenamiento_min=almacenamiento_min,
        almacenamiento_max=almacenamiento_max,
        bateria_min=bateria_min,
        tiene_5g=tiene_5g,
        pantalla_min=pantalla_min,
        pantalla_max=pantalla_max,
        so_id=so_id,
        ordenar_por=ordenar_por,
        pagina=pagina,
        limite=limite
    )

    celulares, total = await celular_service.search_celulares(filtros)

    return {
        "data": celulares,
        "total": total,
        "pagina": pagina,
        "limite": limite,
        "total_paginas": (total + limite - 1) // limite  # Ceiling division
    }


@router.get("/{celular_id}", response_model=CelularDetallado)
async def get_celular(celular_id: int):
    """
    Get detailed phone information including all variants, prices, and ratings

    Returns complete phone details with:
    - All variants with detailed specifications
    - Price range
    - Average user rating
    - Quality-price scores
    """
    return await celular_service.get_celular_by_id(celular_id)
