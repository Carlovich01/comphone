"""
Variantes router
Endpoints for phone variants
"""
from fastapi import APIRouter, HTTPException, Query, status

from config.database import db
from services.comparacion import _get_variante_completa
from utils.score_calculator import score_calculator

router = APIRouter(prefix="/variantes", tags=["Variantes"])


@router.get("/search")
async def search_variantes(
    q: str | None = Query(None, description="Search query"),
    marca: str | None = Query(None, description="Filter by brand (e.g., Samsung, Apple)"),
    sistema_operativo: str | None = Query(None, description="Filter by OS name (e.g., Android, iOS)"),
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
    Search phone variants with filters and pagination

    Returns all phone variants (different RAM/storage combinations) matching the criteria
    """
    offset = (pagina - 1) * limite

    # If sistema_operativo is provided, get its ID
    if sistema_operativo and not so_id:
        so_query = "SELECT id FROM sistemas_operativos WHERE nombre = :so_nombre"
        so_result = await db.fetch_one(so_query, {"so_nombre": sistema_operativo})
        if so_result:
            so_id = so_result["id"]

    # Build query
    conditions = []
    params = {}

    if q:
        conditions.append("c.nombre LIKE :q")
        params["q"] = f"%{q}%"

    if marca:
        conditions.append("c.nombre LIKE :marca")
        params["marca"] = f"{marca}%"

    if precio_min is not None:
        conditions.append("precio_actual >= :precio_min")
        params["precio_min"] = precio_min

    if precio_max is not None:
        conditions.append("precio_actual <= :precio_max")
        params["precio_max"] = precio_max

    if ram_min is not None:
        conditions.append("v.ram_gb >= :ram_min")
        params["ram_min"] = ram_min

    if ram_max is not None:
        conditions.append("v.ram_gb <= :ram_max")
        params["ram_max"] = ram_max

    if almacenamiento_min is not None:
        conditions.append("v.almacenamiento_gb >= :almacenamiento_min")
        params["almacenamiento_min"] = almacenamiento_min

    if almacenamiento_max is not None:
        conditions.append("v.almacenamiento_gb <= :almacenamiento_max")
        params["almacenamiento_max"] = almacenamiento_max

    if bateria_min is not None:
        conditions.append("v.bateria_capacidad_mah >= :bateria_min")
        params["bateria_min"] = bateria_min

    if tiene_5g is not None:
        conditions.append("v.tiene_5g = :tiene_5g")
        params["tiene_5g"] = 1 if tiene_5g else 0

    if pantalla_min is not None:
        conditions.append("v.pantalla_pulgadas >= :pantalla_min")
        params["pantalla_min"] = pantalla_min

    if pantalla_max is not None:
        conditions.append("v.pantalla_pulgadas <= :pantalla_max")
        params["pantalla_max"] = pantalla_max

    if so_id is not None:
        conditions.append("v.so_id = :so_id")
        params["so_id"] = so_id

    where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""

    # Order by
    order_map = {
        "nombre": "c.nombre ASC, v.ram_gb DESC, v.almacenamiento_gb DESC",
        "precio_asc": "precio_actual ASC",
        "precio_desc": "precio_actual DESC",
        "fecha": "v.fecha_lanzamiento DESC"
    }
    order_clause = order_map.get(ordenar_por, order_map["nombre"])

    # Count query
    count_query = f"""
        SELECT COUNT(DISTINCT v.id)
        FROM variantes v
        INNER JOIN celulares c ON c.id = v.celular_id
        LEFT JOIN (
            SELECT variante_id, MIN(precio) as precio_actual
            FROM precios
            GROUP BY variante_id
        ) p ON p.variante_id = v.id
        {where_clause}
    """

    # Data query
    data_query = f"""
        SELECT v.id, c.nombre as celular_nombre, v.modelo,
               v.ram_gb, v.almacenamiento_gb, v.bateria_capacidad_mah,
               v.pantalla_pulgadas, v.tiene_5g, v.fecha_lanzamiento,
               v.benchmark_antutu,
               p.precio_actual,
               so.nombre as sistema_operativo_nombre,
               tp.nombre as tipo_pantalla_nombre,
               c.imagen_url
        FROM variantes v
        INNER JOIN celulares c ON c.id = v.celular_id
        LEFT JOIN sistemas_operativos so ON so.id = v.so_id
        LEFT JOIN tipos_pantalla tp ON tp.id = v.tipo_pantalla_id
        LEFT JOIN (
            SELECT variante_id, MIN(precio) as precio_actual
            FROM precios
            GROUP BY variante_id
        ) p ON p.variante_id = v.id
        {where_clause}
        ORDER BY {order_clause}
        LIMIT :limite OFFSET :offset
    """

    # Execute queries
    total_result = await db.fetch_one(count_query, params)
    total = total_result[0] if total_result else 0

    # Add pagination params for data query
    params_with_pagination = {**params, "limite": limite, "offset": offset}
    data_results = await db.fetch_all(data_query, params_with_pagination)

    # Format results
    variantes = []
    for row in data_results:
        # Extract marca from celular_nombre (first word typically is the brand)
        celular_nombre = row["celular_nombre"]
        marca = celular_nombre.split()[0] if celular_nombre else None

        # Calculate quality-price score
        calidad_precio_score = score_calculator.calculate_quality_price_score(
            precio=row["precio_actual"],
            ram_gb=row["ram_gb"],
            almacenamiento_gb=row["almacenamiento_gb"],
            bateria_capacidad_mah=row["bateria_capacidad_mah"],
            pantalla_pulgadas=row["pantalla_pulgadas"],
            tasa_refresco_hz=None,  # Not fetched in this query
            camara_principal_px_alto=None,  # Not fetched in this query
            camara_principal_px_ancho=None,  # Not fetched in this query
            tiene_5g=bool(row["tiene_5g"]),
            benchmark_antutu=row["benchmark_antutu"]
        )

        variantes.append({
            "id": row["id"],
            "marca": marca,
            "celular_nombre": celular_nombre,
            "modelo": row["modelo"],
            "ram_gb": row["ram_gb"],
            "almacenamiento_gb": row["almacenamiento_gb"],
            "bateria_capacidad_mah": row["bateria_capacidad_mah"],
            "pantalla_pulgadas": row["pantalla_pulgadas"],
            "tiene_5g": bool(row["tiene_5g"]),
            "fecha_lanzamiento": row["fecha_lanzamiento"].isoformat() if row["fecha_lanzamiento"] else None,
            "benchmark_antutu": row["benchmark_antutu"],
            "calidad_precio_score": calidad_precio_score,
            "precio_actual": row["precio_actual"],
            "sistema_operativo_nombre": row["sistema_operativo_nombre"],
            "tipo_pantalla_nombre": row["tipo_pantalla_nombre"],
            "imagen_url": row["imagen_url"],
        })

    return {
        "data": variantes,
        "total": total,
        "pagina": pagina,
        "limite": limite,
        "total_paginas": (total + limite - 1) // limite
    }


@router.get("/{variante_id}")
async def get_variante_detalle(variante_id: int):
    """
    Get complete details of a phone variant by variant ID

    Returns all variant specifications, phone name, and calculated scores
    """
    try:
        variante = await _get_variante_completa(variante_id)
        return variante
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Variante con ID {variante_id} no encontrada"
        )
