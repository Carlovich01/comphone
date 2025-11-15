"""
Favorito service layer
Business logic for user favorites
"""
from typing import List
from fastapi import HTTPException, status

from config.database import db
from schemas.favorito import Favorito, FavoritoDetallado, FavoritoCreate


async def get_favoritos_usuario(usuario_id: int) -> List[FavoritoDetallado]:
    """Get all favorites for a user with phone details"""
    query = """
        SELECT f.*, c.nombre as celular_nombre, v.modelo as variante_modelo,
               v.ram_gb, v.almacenamiento_gb, c.imagen_url,
               MIN(p.precio) as precio_actual
        FROM favoritos f
        INNER JOIN variantes v ON v.id = f.variante_id
        INNER JOIN celulares c ON c.id = v.celular_id
        LEFT JOIN precios p ON p.variante_id = v.id
        WHERE f.usuario_id = :usuario_id
        GROUP BY f.id
        ORDER BY f.fecha_guardado DESC
    """

    rows = await db.fetch_all(query=query, values={"usuario_id": usuario_id})
    return [FavoritoDetallado(**dict(row)) for row in rows]


async def add_favorito(usuario_id: int, favorito_data: FavoritoCreate) -> Favorito:
    """Add a variant to user's favorites"""
    # Check if variant exists
    variant_check = await db.fetch_one(
        "SELECT id FROM variantes WHERE id = :id",
        values={"id": favorito_data.variante_id}
    )

    if not variant_check:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Variante no encontrada"
        )

    # Check if already in favorites
    existing = await db.fetch_one(
        "SELECT id FROM favoritos WHERE usuario_id = :usuario_id AND variante_id = :variante_id",
        values={"usuario_id": usuario_id, "variante_id": favorito_data.variante_id}
    )

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Este celular ya está en favoritos"
        )

    # Insert favorite
    query = """
        INSERT INTO favoritos (usuario_id, variante_id)
        VALUES (:usuario_id, :variante_id)
    """

    favorito_id = await db.execute(
        query=query,
        values={"usuario_id": usuario_id, "variante_id": favorito_data.variante_id}
    )

    # Get created favorite
    select_query = "SELECT * FROM favoritos WHERE id = :id"
    row = await db.fetch_one(select_query, values={"id": favorito_id})

    return Favorito(**dict(row))


async def remove_favorito(usuario_id: int, favorito_id: int) -> dict:
    """Remove a favorite"""
    # Check if favorite exists and belongs to user
    existing = await db.fetch_one(
        "SELECT id FROM favoritos WHERE id = :id AND usuario_id = :usuario_id",
        values={"id": favorito_id, "usuario_id": usuario_id}
    )

    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Favorito no encontrado"
        )

    # Delete
    query = "DELETE FROM favoritos WHERE id = :id"
    await db.execute(query=query, values={"id": favorito_id})

    return {"message": "Favorito eliminado correctamente"}
