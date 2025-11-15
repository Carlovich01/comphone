"""
Puntaje service layer
Business logic for user ratings
"""
from fastapi import HTTPException, status

from config.database import db
from schemas.puntaje import Puntaje, PuntajeCreate, PuntajePromedio


async def get_puntaje_promedio(variante_id: int) -> PuntajePromedio:
    """Get average rating for a variant"""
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
        SELECT AVG(puntaje) as puntaje_promedio, COUNT(*) as total_votos
        FROM puntajes_usuarios
        WHERE variante_id = :variante_id
    """

    row = await db.fetch_one(query=query, values={"variante_id": variante_id})

    puntaje_promedio = round(float(row["puntaje_promedio"]), 1) if row["puntaje_promedio"] else 0.0
    total_votos = row["total_votos"] if row["total_votos"] else 0

    return PuntajePromedio(
        variante_id=variante_id,
        puntaje_promedio=puntaje_promedio,
        total_votos=total_votos
    )


async def get_puntaje_usuario(usuario_id: int, variante_id: int) -> Puntaje | None:
    """Get user's rating for a variant"""
    query = """
        SELECT * FROM puntajes_usuarios
        WHERE usuario_id = :usuario_id AND variante_id = :variante_id
    """

    row = await db.fetch_one(
        query=query,
        values={"usuario_id": usuario_id, "variante_id": variante_id}
    )

    if row:
        return Puntaje(**dict(row))
    return None


async def crear_o_actualizar_puntaje(usuario_id: int, puntaje_data: PuntajeCreate) -> Puntaje:
    """Create or update a user's rating for a variant"""
    # Check if variant exists
    variant_check = await db.fetch_one(
        "SELECT id FROM variantes WHERE id = :id",
        values={"id": puntaje_data.variante_id}
    )

    if not variant_check:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Variante no encontrada"
        )

    # Check if user already rated this variant
    existing = await db.fetch_one(
        "SELECT id FROM puntajes_usuarios WHERE usuario_id = :usuario_id AND variante_id = :variante_id",
        values={"usuario_id": usuario_id, "variante_id": puntaje_data.variante_id}
    )

    if existing:
        # Update existing rating
        query = """
            UPDATE puntajes_usuarios
            SET puntaje = :puntaje
            WHERE usuario_id = :usuario_id AND variante_id = :variante_id
        """

        await db.execute(
            query=query,
            values={
                "usuario_id": usuario_id,
                "variante_id": puntaje_data.variante_id,
                "puntaje": puntaje_data.puntaje
            }
        )

        puntaje_id = existing["id"]

    else:
        # Insert new rating
        query = """
            INSERT INTO puntajes_usuarios (usuario_id, variante_id, puntaje)
            VALUES (:usuario_id, :variante_id, :puntaje)
        """

        puntaje_id = await db.execute(
            query=query,
            values={
                "usuario_id": usuario_id,
                "variante_id": puntaje_data.variante_id,
                "puntaje": puntaje_data.puntaje
            }
        )

    # Get created/updated rating
    select_query = "SELECT * FROM puntajes_usuarios WHERE id = :id"
    row = await db.fetch_one(select_query, values={"id": puntaje_id})

    return Puntaje(**dict(row))
