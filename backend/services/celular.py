"""
Celular service layer
Business logic for phones: listing, search, filters, details
"""
from typing import List, Dict, Any, Tuple
from fastapi import HTTPException, status

from config.database import db
from schemas.celular import (
    Celular,
    CelularConVariantes,
    CelularDetallado,
    FiltrosBusqueda,
    VarianteSimple,
    VarianteDetallada,
    TipoPantalla,
    ProteccionPantalla,
    SistemaOperativo,
    CertificadoIP
)
from utils.score_calculator import score_calculator


async def get_all_celulares_simple() -> List[Celular]:
    """Get all phones (simple list without variants)"""
    query = "SELECT * FROM celulares ORDER BY nombre"
    rows = await db.fetch_all(query=query)
    return [Celular(**dict(row)) for row in rows]


async def get_celulares_with_variants() -> List[CelularConVariantes]:
    """Get all phones with their variants"""
    # Get all phones
    celulares = await get_all_celulares_simple()

    result = []
    for celular in celulares:
        # Get variants for this phone (no filters)
        variantes = await _get_variantes_simples(celular.id, filtros=None)
        result.append(CelularConVariantes(**celular.dict(), variantes=variantes))

    return result


async def search_celulares(filtros: FiltrosBusqueda) -> Tuple[List[CelularConVariantes], int]:
    """
    Search phones with filters and pagination

    Returns:
        Tuple of (list of phones, total count)
    """
    # If sistema_operativo is provided, get its ID
    so_id = filtros.so_id
    if filtros.sistema_operativo and not so_id:
        so_query = "SELECT id FROM sistemas_operativos WHERE nombre = :so_nombre"
        so_result = await db.fetch_one(so_query, {"so_nombre": filtros.sistema_operativo})
        if so_result:
            so_id = so_result["id"]

    # Build WHERE clause
    where_conditions = []
    params = {}

    # Text search (nombre del celular o modelo de variante)
    if filtros.q:
        where_conditions.append(
            "(c.nombre LIKE :q OR v.modelo LIKE :q)"
        )
        params["q"] = f"%{filtros.q}%"

    # Brand filter
    if filtros.marca:
        where_conditions.append("c.nombre LIKE :marca")
        params["marca"] = f"{filtros.marca}%"

    # Price filters (based on current prices)
    if filtros.precio_min is not None:
        where_conditions.append("precio_actual >= :precio_min")
        params["precio_min"] = filtros.precio_min

    if filtros.precio_max is not None:
        where_conditions.append("precio_actual <= :precio_max")
        params["precio_max"] = filtros.precio_max

    # RAM filters
    if filtros.ram_min is not None:
        where_conditions.append("v.ram_gb >= :ram_min")
        params["ram_min"] = filtros.ram_min

    if filtros.ram_max is not None:
        where_conditions.append("v.ram_gb <= :ram_max")
        params["ram_max"] = filtros.ram_max

    # Storage filters
    if filtros.almacenamiento_min is not None:
        where_conditions.append("v.almacenamiento_gb >= :almacenamiento_min")
        params["almacenamiento_min"] = filtros.almacenamiento_min

    if filtros.almacenamiento_max is not None:
        where_conditions.append("v.almacenamiento_gb <= :almacenamiento_max")
        params["almacenamiento_max"] = filtros.almacenamiento_max

    # Battery filter
    if filtros.bateria_min is not None:
        where_conditions.append("v.bateria_capacidad_mah >= :bateria_min")
        params["bateria_min"] = filtros.bateria_min

    # 5G filter
    if filtros.tiene_5g is not None:
        where_conditions.append("v.tiene_5g = :tiene_5g")
        params["tiene_5g"] = filtros.tiene_5g

    # Screen size filters
    if filtros.pantalla_min is not None:
        where_conditions.append("v.pantalla_pulgadas >= :pantalla_min")
        params["pantalla_min"] = filtros.pantalla_min

    if filtros.pantalla_max is not None:
        where_conditions.append("v.pantalla_pulgadas <= :pantalla_max")
        params["pantalla_max"] = filtros.pantalla_max

    # Operating system filter
    if so_id is not None:
        where_conditions.append("v.so_id = :so_id")
        params["so_id"] = so_id

    # Build WHERE clause
    where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"

    # Get unique celular IDs matching filters
    query_ids = f"""
        SELECT DISTINCT c.id
        FROM celulares c
        INNER JOIN variantes v ON v.celular_id = c.id
        LEFT JOIN (
            SELECT variante_id, MIN(precio) as precio_actual
            FROM precios
            WHERE precio IS NOT NULL
            GROUP BY variante_id
        ) p ON p.variante_id = v.id
        WHERE {where_clause}
    """

    celular_ids_rows = await db.fetch_all(query=query_ids, values=params)
    celular_ids = [row["id"] for row in celular_ids_rows]

    if not celular_ids:
        return [], 0

    # Get total count
    total = len(celular_ids)

    # Apply sorting
    order_clause = "c.nombre ASC"
    if filtros.ordenar_por == "precio_asc":
        order_clause = "precio_min ASC"
    elif filtros.ordenar_por == "precio_desc":
        order_clause = "precio_min DESC"
    elif filtros.ordenar_por == "fecha":
        order_clause = "c.created_at DESC"

    # Apply pagination
    offset = (filtros.pagina - 1) * filtros.limite

    # Get celulares
    ids_placeholder = ",".join([str(id) for id in celular_ids])

    query_celulares = f"""
        SELECT c.*, MIN(p.precio) as precio_min
        FROM celulares c
        LEFT JOIN variantes v ON v.celular_id = c.id
        LEFT JOIN precios p ON p.variante_id = v.id
        WHERE c.id IN ({ids_placeholder})
        GROUP BY c.id
        ORDER BY {order_clause}
        LIMIT :limit OFFSET :offset
    """

    # Solo pasar los parámetros que la query necesita
    pagination_params = {
        "limit": filtros.limite,
        "offset": offset
    }

    celulares_rows = await db.fetch_all(query=query_celulares, values=pagination_params)

    # Get variants for each phone (with filters applied)
    result = []
    for row in celulares_rows:
        celular_dict = dict(row)
        celular_id = celular_dict["id"]

        # Get variants with filters applied
        variantes = await _get_variantes_simples(celular_id, filtros)

        # Skip celular if no variants match after applying filters
        if not variantes:
            continue

        celular = CelularConVariantes(
            id=celular_dict["id"],
            nombre=celular_dict["nombre"],
            imagen_url=celular_dict["imagen_url"],
            created_at=celular_dict["created_at"],
            updated_at=celular_dict["updated_at"],
            variantes=variantes
        )
        result.append(celular)

    return result, total


async def get_celular_by_id(celular_id: int) -> CelularDetallado:
    """Get detailed phone information including all variants"""
    # Get phone
    query = "SELECT * FROM celulares WHERE id = :id"
    row = await db.fetch_one(query=query, values={"id": celular_id})

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Celular no encontrado"
        )

    celular_dict = dict(row)

    # Get detailed variants
    variantes = await _get_variantes_detalladas(celular_id)

    # Calculate price range and average rating
    precio_desde = None
    precio_hasta = None
    puntuacion_promedio = None
    total_reseñas = 0

    if variantes:
        precios = [v.precio_actual for v in variantes if v.precio_actual]
        if precios:
            precio_desde = min(precios)
            precio_hasta = max(precios)

        # Get average rating from all variants
        variante_ids = [v.id for v in variantes]
        if variante_ids:
            ids_placeholder = ",".join([str(id) for id in variante_ids])
            rating_query = f"""
                SELECT AVG(puntaje) as promedio, COUNT(*) as total
                FROM puntajes_usuarios
                WHERE variante_id IN ({ids_placeholder})
            """
            rating_row = await db.fetch_one(rating_query)
            if rating_row and rating_row["promedio"]:
                puntuacion_promedio = round(float(rating_row["promedio"]), 1)
                total_reseñas = rating_row["total"]

    return CelularDetallado(
        **celular_dict,
        variantes=variantes,
        precio_desde=precio_desde,
        precio_hasta=precio_hasta,
        puntuacion_promedio=puntuacion_promedio,
        total_reseñas=total_reseñas
    )


async def _get_variantes_simples(celular_id: int, filtros: FiltrosBusqueda = None) -> List[VarianteSimple]:
    """Get simplified variants for a phone, optionally filtered"""
    # Build WHERE conditions for filtering variants
    where_conditions = ["v.celular_id = :celular_id"]
    params = {"celular_id": celular_id}

    # Apply filters if provided
    if filtros:
        # Convert sistema_operativo to so_id if needed
        so_id = filtros.so_id
        if filtros.sistema_operativo and not so_id:
            so_query = "SELECT id FROM sistemas_operativos WHERE nombre = :so_nombre"
            so_result = await db.fetch_one(so_query, {"so_nombre": filtros.sistema_operativo})
            if so_result:
                so_id = so_result["id"]

        if filtros.ram_min is not None:
            where_conditions.append("v.ram_gb >= :ram_min")
            params["ram_min"] = filtros.ram_min

        if filtros.ram_max is not None:
            where_conditions.append("v.ram_gb <= :ram_max")
            params["ram_max"] = filtros.ram_max

        if filtros.almacenamiento_min is not None:
            where_conditions.append("v.almacenamiento_gb >= :almacenamiento_min")
            params["almacenamiento_min"] = filtros.almacenamiento_min

        if filtros.almacenamiento_max is not None:
            where_conditions.append("v.almacenamiento_gb <= :almacenamiento_max")
            params["almacenamiento_max"] = filtros.almacenamiento_max

        if filtros.bateria_min is not None:
            where_conditions.append("v.bateria_capacidad_mah >= :bateria_min")
            params["bateria_min"] = filtros.bateria_min

        if filtros.tiene_5g is not None:
            where_conditions.append("v.tiene_5g = :tiene_5g")
            params["tiene_5g"] = filtros.tiene_5g

        if filtros.pantalla_min is not None:
            where_conditions.append("v.pantalla_pulgadas >= :pantalla_min")
            params["pantalla_min"] = filtros.pantalla_min

        if filtros.pantalla_max is not None:
            where_conditions.append("v.pantalla_pulgadas <= :pantalla_max")
            params["pantalla_max"] = filtros.pantalla_max

        if so_id is not None:
            where_conditions.append("v.so_id = :so_id")
            params["so_id"] = so_id

    where_clause = " AND ".join(where_conditions)

    query = f"""
        SELECT v.id, v.modelo, v.ram_gb, v.almacenamiento_gb, v.tiene_5g,
               v.bateria_capacidad_mah, v.pantalla_pulgadas, v.tasa_refresco_hz,
               v.camara_principal_px_alto, v.camara_principal_px_ancho,
               v.benchmark_antutu,
               MIN(p.precio) as precio_minimo
        FROM variantes v
        LEFT JOIN precios p ON p.variante_id = v.id
        WHERE {where_clause}
        GROUP BY v.id
        ORDER BY v.ram_gb, v.almacenamiento_gb
    """
    rows = await db.fetch_all(query=query, values=params)

    variantes = []
    for row in rows:
        row_dict = dict(row)
        precio_minimo = row_dict.get("precio_minimo")

        # Apply price filters if provided
        if filtros:
            if filtros.precio_min is not None and (precio_minimo is None or precio_minimo < filtros.precio_min):
                continue
            if filtros.precio_max is not None and (precio_minimo is None or precio_minimo > filtros.precio_max):
                continue

        # Calculate quality-price score
        calidad_precio_score = score_calculator.calculate_quality_price_score(
            precio=precio_minimo,
            ram_gb=row_dict.get("ram_gb"),
            almacenamiento_gb=row_dict.get("almacenamiento_gb"),
            bateria_capacidad_mah=row_dict.get("bateria_capacidad_mah"),
            pantalla_pulgadas=row_dict.get("pantalla_pulgadas"),
            tasa_refresco_hz=row_dict.get("tasa_refresco_hz"),
            camara_principal_px_alto=row_dict.get("camara_principal_px_alto"),
            camara_principal_px_ancho=row_dict.get("camara_principal_px_ancho"),
            tiene_5g=row_dict.get("tiene_5g", False),
            benchmark_antutu=row_dict.get("benchmark_antutu")
        )

        variante = VarianteSimple(
            id=row_dict["id"],
            modelo=row_dict.get("modelo"),
            ram_gb=row_dict.get("ram_gb"),
            almacenamiento_gb=row_dict.get("almacenamiento_gb"),
            tiene_5g=row_dict.get("tiene_5g", False),
            precio_minimo=precio_minimo,
            calidad_precio_score=calidad_precio_score
        )
        variantes.append(variante)

    return variantes


async def _get_variantes_detalladas(celular_id: int) -> List[VarianteDetallada]:
    """Get detailed variants for a phone with all specifications"""
    query = """
        SELECT v.*,
               tp.id as tipo_pantalla_id, tp.nombre as tipo_pantalla_nombre,
               pp.id as proteccion_pantalla_id, pp.nombre as proteccion_pantalla_nombre,
               so.id as so_id, so.nombre as so_nombre,
               cip.id as certificado_ip_id, cip.codigo as certificado_ip_codigo,
               cip.descripcion as certificado_ip_descripcion,
               MIN(p.precio) as precio_actual
        FROM variantes v
        LEFT JOIN tipos_pantalla tp ON tp.id = v.tipo_pantalla_id
        LEFT JOIN proteccion_pantalla pp ON pp.id = v.proteccion_pantalla_id
        LEFT JOIN sistemas_operativos so ON so.id = v.so_id
        LEFT JOIN certificados_ip cip ON cip.id = v.certificado_ip_id
        LEFT JOIN precios p ON p.variante_id = v.id
        WHERE v.celular_id = :celular_id
        GROUP BY v.id
        ORDER BY v.ram_gb, v.almacenamiento_gb
    """
    rows = await db.fetch_all(query=query, values={"celular_id": celular_id})

    variantes = []
    for row in rows:
        row_dict = dict(row)

        # Build related objects
        tipo_pantalla = None
        if row_dict.get("tipo_pantalla_id"):
            tipo_pantalla = TipoPantalla(
                id=row_dict["tipo_pantalla_id"],
                nombre=row_dict["tipo_pantalla_nombre"]
            )

        proteccion_pantalla = None
        if row_dict.get("proteccion_pantalla_id"):
            proteccion_pantalla = ProteccionPantalla(
                id=row_dict["proteccion_pantalla_id"],
                nombre=row_dict["proteccion_pantalla_nombre"]
            )

        sistema_operativo = None
        if row_dict.get("so_id"):
            sistema_operativo = SistemaOperativo(
                id=row_dict["so_id"],
                nombre=row_dict["so_nombre"]
            )

        certificado_ip = None
        if row_dict.get("certificado_ip_id"):
            certificado_ip = CertificadoIP(
                id=row_dict["certificado_ip_id"],
                codigo=row_dict["certificado_ip_codigo"],
                descripcion=row_dict.get("certificado_ip_descripcion")
            )

        # Calculate quality-price score
        puntuacion_calidad_precio = score_calculator.calculate_quality_price_score(
            precio=row_dict.get("precio_actual"),
            ram_gb=row_dict.get("ram_gb"),
            almacenamiento_gb=row_dict.get("almacenamiento_gb"),
            bateria_capacidad_mah=row_dict.get("bateria_capacidad_mah"),
            pantalla_pulgadas=row_dict.get("pantalla_pulgadas"),
            tasa_refresco_hz=row_dict.get("tasa_refresco_hz"),
            camara_principal_px_alto=row_dict.get("camara_principal_px_alto"),
            camara_principal_px_ancho=row_dict.get("camara_principal_px_ancho"),
            tiene_5g=row_dict.get("tiene_5g", False),
            benchmark_antutu=row_dict.get("benchmark_antutu")
        )

        variante = VarianteDetallada(
            id=row_dict["id"],
            celular_id=row_dict["celular_id"],
            url=row_dict["url"],
            modelo=row_dict.get("modelo"),
            fecha_lanzamiento=row_dict.get("fecha_lanzamiento"),
            certificado_ip=certificado_ip,
            tipo_pantalla=tipo_pantalla,
            pantalla_pulgadas=row_dict.get("pantalla_pulgadas"),
            resolucion_ancho=row_dict.get("resolucion_ancho"),
            resolucion_alto=row_dict.get("resolucion_alto"),
            proteccion_pantalla=proteccion_pantalla,
            tasa_refresco_hz=row_dict.get("tasa_refresco_hz"),
            sistema_operativo=sistema_operativo,
            so_version=row_dict.get("so_version"),
            benchmark_antutu=row_dict.get("benchmark_antutu"),
            benchmark_geekbench=row_dict.get("benchmark_geekbench"),
            ram_gb=row_dict.get("ram_gb"),
            almacenamiento_gb=row_dict.get("almacenamiento_gb"),
            tiene_2g=row_dict.get("tiene_2g", False),
            tiene_3g=row_dict.get("tiene_3g", False),
            tiene_4g=row_dict.get("tiene_4g", False),
            tiene_5g=row_dict.get("tiene_5g", False),
            camara_principal_px_ancho=row_dict.get("camara_principal_px_ancho"),
            camara_principal_px_alto=row_dict.get("camara_principal_px_alto"),
            camara_frontal_px_ancho=row_dict.get("camara_frontal_px_ancho"),
            camara_frontal_px_alto=row_dict.get("camara_frontal_px_alto"),
            bateria_capacidad_mah=row_dict.get("bateria_capacidad_mah"),
            carga_rapida_watts=row_dict.get("carga_rapida_watts"),
            otros_nombres=row_dict.get("otros_nombres"),
            chipset=row_dict.get("chipset"),
            cpu=row_dict.get("cpu"),
            gpu=row_dict.get("gpu"),
            calidad_precio_score=puntuacion_calidad_precio,
            precio_actual=row_dict.get("precio_actual"),
            created_at=row_dict["created_at"],
            updated_at=row_dict["updated_at"]
        )
        variantes.append(variante)

    return variantes
