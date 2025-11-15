"""
Precio service layer
Business logic for prices and price history
"""
from typing import List
from fastapi import HTTPException, status

from config.database import db
from schemas.precio import Precio, PrecioActual, PrecioHistorico, ResumenPrecios


async def get_precios_variante(variante_id: int) -> ResumenPrecios:
    """
    Get current prices and price history for a variant

    Args:
        variante_id: Variant ID

    Returns:
        Price summary with current prices by store and historical data
    """
    # Verify variant exists
    variant_check = await db.fetch_one(
        "SELECT id FROM variantes WHERE id = :id",
        values={"id": variante_id}
    )

    if not variant_check:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Variante no encontrada"
        )

    # Get latest price from each store
    query_current = """
        SELECT p1.*
        FROM precios p1
        INNER JOIN (
            SELECT tienda, MAX(fecha_scraping) as max_fecha
            FROM precios
            WHERE variante_id = :variante_id
            GROUP BY tienda
        ) p2 ON p1.tienda = p2.tienda AND p1.fecha_scraping = p2.max_fecha
        WHERE p1.variante_id = :variante_id
        ORDER BY p1.precio ASC
    """

    current_rows = await db.fetch_all(query_current, values={"variante_id": variante_id})

    precios_actuales = [
        PrecioActual(
            id=row["id"],
            tienda=row["tienda"],
            nombre_tienda_vendedora=row["nombre_tienda_vendedora"],
            nombre_producto=row["nombre_producto"],
            precio=row["precio"],
            precio_texto=row["precio_texto"],
            url_producto=row["url_producto"],
            imagen_url=row["imagen_url"],
            fecha_scraping=row["fecha_scraping"]
        )
        for row in current_rows
    ]

    # Calculate min/max and cheapest store
    precio_min = None
    precio_max = None
    tienda_mas_barata = None

    if precios_actuales:
        precios_validos = [p.precio for p in precios_actuales if p.precio]
        if precios_validos:
            precio_min = min(precios_validos)
            precio_max = max(precios_validos)

            # Find cheapest store
            for p in precios_actuales:
                if p.precio == precio_min:
                    tienda_mas_barata = p.tienda
                    break

    # Get price history
    query_history = """
        SELECT fecha_scraping as fecha, precio, tienda, nombre_tienda_vendedora
        FROM precios
        WHERE variante_id = :variante_id AND precio IS NOT NULL
        ORDER BY fecha_scraping ASC
    """

    history_rows = await db.fetch_all(query_history, values={"variante_id": variante_id})

    historico = [
        PrecioHistorico(
            fecha=row["fecha"],
            precio=row["precio"],
            tienda=row["tienda"],
            nombre_tienda_vendedora=row["nombre_tienda_vendedora"]
        )
        for row in history_rows
    ]

    return ResumenPrecios(
        variante_id=variante_id,
        precio_actual_min=precio_min,
        precio_actual_max=precio_max,
        tienda_mas_barata=tienda_mas_barata,
        precios_por_tienda=precios_actuales,
        historico=historico
    )
