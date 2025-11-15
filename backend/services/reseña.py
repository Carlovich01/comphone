"""
Reseña service layer
Business logic for user reviews
"""
from typing import List
from fastapi import HTTPException, status

from config.database import db
from schemas.reseña import Reseña, ReseñaCreate, ReseñaUpdate, ReseñaDetallada


async def get_reseñas_variante(variante_id: int) -> List[ReseñaDetallada]:
    """Get all reviews for a variant with user and phone details"""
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

    query = """
        SELECT r.*, u.nombre_usuario, c.nombre as celular_nombre, v.modelo as variante_modelo,
               p.puntaje as puntaje_usuario
        FROM reseñas r
        INNER JOIN usuarios u ON u.id = r.usuario_id
        INNER JOIN variantes v ON v.id = r.variante_id
        INNER JOIN celulares c ON c.id = v.celular_id
        LEFT JOIN puntajes_usuarios p ON p.usuario_id = r.usuario_id AND p.variante_id = r.variante_id
        WHERE r.variante_id = :variante_id
        ORDER BY r.created_at DESC
    """

    rows = await db.fetch_all(query=query, values={"variante_id": variante_id})
    return [ReseñaDetallada(**dict(row)) for row in rows]


async def get_reseñas_usuario(usuario_id: int) -> List[ReseñaDetallada]:
    """Get all reviews by a user"""
    query = """
        SELECT r.*, u.nombre_usuario, c.nombre as celular_nombre, v.modelo as variante_modelo,
               p.puntaje as puntaje_usuario
        FROM reseñas r
        INNER JOIN usuarios u ON u.id = r.usuario_id
        INNER JOIN variantes v ON v.id = r.variante_id
        INNER JOIN celulares c ON c.id = v.celular_id
        LEFT JOIN puntajes_usuarios p ON p.usuario_id = r.usuario_id AND p.variante_id = r.variante_id
        WHERE r.usuario_id = :usuario_id
        ORDER BY r.created_at DESC
    """

    rows = await db.fetch_all(query=query, values={"usuario_id": usuario_id})
    return [ReseñaDetallada(**dict(row)) for row in rows]


async def create_reseña(usuario_id: int, reseña_data: ReseñaCreate) -> Reseña:
    """Create a new review"""
    # Check if variant exists
    variant_check = await db.fetch_one(
        "SELECT id FROM variantes WHERE id = :id",
        values={"id": reseña_data.variante_id}
    )

    if not variant_check:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Variante no encontrada"
        )

    # Check if user already reviewed this variant
    existing = await db.fetch_one(
        "SELECT id FROM reseñas WHERE usuario_id = :usuario_id AND variante_id = :variante_id",
        values={"usuario_id": usuario_id, "variante_id": reseña_data.variante_id}
    )

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ya has escrito una reseña para este celular"
        )

    # Insert review
    query = """
        INSERT INTO reseñas (usuario_id, variante_id, titulo, contenido)
        VALUES (:usuario_id, :variante_id, :titulo, :contenido)
    """

    reseña_id = await db.execute(
        query=query,
        values={
            "usuario_id": usuario_id,
            "variante_id": reseña_data.variante_id,
            "titulo": reseña_data.titulo,
            "contenido": reseña_data.contenido
        }
    )

    # Get created review
    select_query = "SELECT * FROM reseñas WHERE id = :id"
    row = await db.fetch_one(select_query, values={"id": reseña_id})

    return Reseña(**dict(row))


async def update_reseña(usuario_id: int, reseña_id: int, reseña_data: ReseñaUpdate) -> Reseña:
    """Update a review"""
    # Check if review exists and belongs to user
    existing = await db.fetch_one(
        "SELECT id FROM reseñas WHERE id = :id AND usuario_id = :usuario_id",
        values={"id": reseña_id, "usuario_id": usuario_id}
    )

    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reseña no encontrada"
        )

    # Build update query dynamically
    update_fields = []
    values = {"id": reseña_id}

    if reseña_data.titulo is not None:
        update_fields.append("titulo = :titulo")
        values["titulo"] = reseña_data.titulo

    if reseña_data.contenido is not None:
        update_fields.append("contenido = :contenido")
        values["contenido"] = reseña_data.contenido

    if not update_fields:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No hay campos para actualizar"
        )

    query = f"UPDATE reseñas SET {', '.join(update_fields)} WHERE id = :id"
    await db.execute(query=query, values=values)

    # Get updated review
    select_query = "SELECT * FROM reseñas WHERE id = :id"
    row = await db.fetch_one(select_query, values={"id": reseña_id})

    return Reseña(**dict(row))


async def delete_reseña(usuario_id: int, reseña_id: int) -> dict:
    """Delete a review"""
    # Check if review exists and belongs to user
    existing = await db.fetch_one(
        "SELECT id FROM reseñas WHERE id = :id AND usuario_id = :usuario_id",
        values={"id": reseña_id, "usuario_id": usuario_id}
    )

    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reseña no encontrada"
        )

    # Delete
    query = "DELETE FROM reseñas WHERE id = :id"
    await db.execute(query=query, values={"id": reseña_id})

    return {"message": "Reseña eliminada correctamente"}
