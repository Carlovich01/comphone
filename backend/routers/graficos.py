"""
Gráficos router
Endpoints for generating charts using matplotlib
"""
from fastapi import APIRouter, HTTPException, status, Path
from fastapi.responses import JSONResponse
from datetime import datetime, timedelta
from collections import defaultdict

from config.database import db
from utils.chart_generator import chart_generator
from services.precio import get_precios_variante
from services.comparacion import _get_variante_completa

router = APIRouter(prefix="/graficos", tags=["Graficos"])


@router.get("/precio-historico-productos/{variante_id}")
async def get_graficos_precio_historico_productos(variante_id: int):
    """
    Generate individual price history charts for each product of a phone variant

    Returns list of base64-encoded PNG images, one per product/store combination
    """
    # Get price data
    resumen_precios = await get_precios_variante(variante_id)

    # Get variant name for titles
    variant_query = """
        SELECT c.nombre, v.modelo
        FROM variantes v
        INNER JOIN celulares c ON c.id = v.celular_id
        WHERE v.id = :variante_id
    """
    variant_row = await db.fetch_one(variant_query, values={"variante_id": variante_id})

    if not variant_row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Variante no encontrada"
        )

    base_titulo = f"{variant_row['nombre']}"
    if variant_row['modelo']:
        base_titulo += f" ({variant_row['modelo']})"

    # Group prices by product (tienda + nombre_tienda_vendedora + nombre_producto)
    productos = {}
    
    if resumen_precios.historico:
        for p in resumen_precios.historico:
            # Create unique product key
            tienda_vendedora = f" - {p.nombre_tienda_vendedora}" if p.nombre_tienda_vendedora else ""
            product_key = f"{p.tienda}{tienda_vendedora}"
            
            if product_key not in productos:
                productos[product_key] = {
                    "tienda": p.tienda,
                    "nombre_tienda_vendedora": p.nombre_tienda_vendedora,
                    "historico": []
                }

            # Use real fecha_scraping from database
            productos[product_key]["historico"].append({
                "fecha": p.fecha,
                "precio": p.precio
            })

    # Generate a chart for each product
    charts = []
    for product_key, data in productos.items():
        # Create title for this product
        titulo = f"{base_titulo} - {data['tienda']}"
        if data['nombre_tienda_vendedora']:
            titulo += f" ({data['nombre_tienda_vendedora']})"

        chart_base64 = chart_generator.generate_price_history_by_product_chart(
            historico=data["historico"],
            title=titulo
        )

        charts.append({
            "tienda": data["tienda"],
            "nombre_tienda_vendedora": data["nombre_tienda_vendedora"],
            "image": chart_base64
        })

    return JSONResponse(content={"charts": charts})


@router.get("/especificacion/{spec_name}")
async def get_grafico_distribucion_especificacion(
    spec_name: str = Path(..., description="Specification name: ram, almacenamiento, bateria, pantalla, etc.")
):
    """
    Generate specification distribution chart (histogram for numeric, bar chart for categorical)

    Shows distribution of values for the given specification

    Supported specifications:
    - ram: RAM in GB (numeric - histogram)
    - almacenamiento: Storage in GB (numeric - histogram)
    - bateria: Battery capacity in mAh (numeric - histogram)
    - pantalla: Screen size in inches (numeric - histogram)
    - tasa_refresco: Refresh rate in Hz (numeric - histogram)
    - conectividad: Network type (categorical - bar chart)
    """
    # Map spec names to database columns
    spec_mapping = {
        "ram": {"column": "ram_gb", "display": "RAM (GB)", "unit": "GB", "is_numeric": True},
        "almacenamiento": {"column": "almacenamiento_gb", "display": "Almacenamiento (GB)", "unit": "GB", "is_numeric": True},
        "bateria": {"column": "bateria_capacidad_mah", "display": "Batería (mAh)", "unit": "mAh", "is_numeric": True},
        "pantalla": {"column": "pantalla_pulgadas", "display": "Tamaño Pantalla (pulgadas)", "unit": "pulgadas", "is_numeric": True},
        "tasa_refresco": {"column": "tasa_refresco_hz", "display": "Tasa de Refresco (Hz)", "unit": "Hz", "is_numeric": True},
    }

    if spec_name not in spec_mapping and spec_name != "conectividad":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Especificación no válida. Opciones: {', '.join(list(spec_mapping.keys()) + ['conectividad'])}"
        )

    # Special case for connectivity (categorical)
    if spec_name == "conectividad":
        # Count nulls (variants without any connectivity data)
        count_query = """
            SELECT
                COUNT(*) as total,
                COUNT(CASE WHEN tiene_2g = 1 OR tiene_3g = 1 OR tiene_4g = 1 OR tiene_5g = 1 THEN 1 END) as non_null
            FROM variantes
        """
        count_result = await db.fetch_one(count_query)
        total_registros = count_result['total']
        datos_no_nulos = count_result['non_null']
        datos_nulos = total_registros - datos_no_nulos

        query = """
            SELECT
                CASE
                    WHEN tiene_5g = 1 THEN '5G'
                    WHEN tiene_4g = 1 THEN '4G'
                    WHEN tiene_3g = 1 THEN '3G'
                    WHEN tiene_2g = 1 THEN '2G'
                    ELSE 'Sin datos'
                END as conectividad,
                COUNT(*) as count
            FROM variantes
            GROUP BY conectividad
            ORDER BY conectividad DESC
        """

        rows = await db.fetch_all(query)
        data = [(row["conectividad"], row["count"]) for row in rows]
        display_name = "Conectividad"
        is_numeric = False

    else:
        # Regular numeric specifications - get raw values
        spec_info = spec_mapping[spec_name]
        column = spec_info["column"]
        display_name = spec_info["display"]
        is_numeric = spec_info["is_numeric"]

        # Count total records and nulls
        count_query = f"""
            SELECT
                COUNT(*) as total,
                COUNT({column}) as non_null
            FROM variantes
        """
        count_result = await db.fetch_one(count_query)
        total_registros = count_result['total']
        datos_no_nulos = count_result['non_null']
        datos_nulos = total_registros - datos_no_nulos

        # Get all raw values for histogram
        query = f"""
            SELECT {column} as value
            FROM variantes
            WHERE {column} IS NOT NULL
            ORDER BY {column}
        """

        rows = await db.fetch_all(query)
        data = [row['value'] for row in rows]

    # Generate chart
    chart_base64 = chart_generator.generate_spec_distribution_chart(
        spec_name=display_name,
        data=data,
        is_numeric=is_numeric,
        datos_nulos=datos_nulos
    )

    return JSONResponse(content={"image": chart_base64})


@router.post("/comparacion-precios")
async def get_grafico_comparacion_precios(variante_id_1: int, variante_id_2: int):
    """
    Generate price comparison chart between two phone variants

    Returns base64-encoded PNG with:
    - Price evolution over time for both variants
    - Current price comparison by store
    """
    # Get price data for both variants
    precios_1 = await get_precios_variante(variante_id_1)
    precios_2 = await get_precios_variante(variante_id_2)

    # Convert to format expected by chart generator
    historico_1 = [
        {"fecha": p.fecha, "precio": p.precio, "tienda": p.tienda}
        for p in precios_1.historico
    ]
    historico_2 = [
        {"fecha": p.fecha, "precio": p.precio, "tienda": p.tienda}
        for p in precios_2.historico
    ]

    # Get variant names
    variant_1 = await _get_variant_name(variante_id_1)
    variant_2 = await _get_variant_name(variante_id_2)

    # Generate chart
    chart_base64 = chart_generator.generate_price_comparison_chart(
        variante_1_nombre=variant_1,
        variante_2_nombre=variant_2,
        historico_1=historico_1,
        historico_2=historico_2
    )

    return JSONResponse(content={"image": chart_base64})


@router.get("/comparacion/{variante_id}/{field}")
async def get_grafico_comparacion_campo(
    variante_id: int,
    field: str = Path(..., description="Field to compare: ram, almacenamiento, bateria, etc."),
    variante_id_2: int = None
):
    """
    Generate comparison chart showing how one or two specific variants compare to all others
    for a given field

    Returns base64-encoded PNG showing distribution with the selected variant(s) highlighted
    Uses histogram for numeric variables, bar chart for categorical variables
    
    If variante_id_2 is provided, both variants will be highlighted with different colors
    """
    # Map field names to database columns and specify if they are numeric or categorical
    field_mapping = {
        # Numeric variables (histogram)
        "fecha_lanzamiento": {"column": "v.fecha_lanzamiento", "display": "Fecha de Lanzamiento", "is_numeric": True, "convert_date": True, "table": None},
        "pantalla_pulgadas": {"column": "v.pantalla_pulgadas", "display": "Tamaño de Pantalla (pulgadas)", "is_numeric": True, "table": None},
        "resolucion_pantalla": {"column": "v.resolucion_ancho * v.resolucion_alto / 1000000.0", "display": "Resolución de Pantalla (MP)", "is_numeric": True, "table": None},
        "tasa_refresco": {"column": "v.tasa_refresco_hz", "display": "Tasa de Refresco (Hz)", "is_numeric": True, "table": None},
        "benchmark_antutu": {"column": "v.benchmark_antutu", "display": "Benchmark AnTuTu", "is_numeric": True, "table": None},
        "benchmark_geekbench": {"column": "v.benchmark_geekbench", "display": "Benchmark Geekbench", "is_numeric": True, "table": None},
        "ram": {"column": "v.ram_gb", "display": "RAM (GB)", "is_numeric": True, "table": None},
        "almacenamiento": {"column": "v.almacenamiento_gb", "display": "Almacenamiento (GB)", "is_numeric": True, "table": None},
        "camara_principal": {"column": "(v.camara_principal_px_ancho * v.camara_principal_px_alto) / 1000000.0", "display": "Cámara Principal (MP)", "is_numeric": True, "table": None},
        "camara_frontal": {"column": "(v.camara_frontal_px_ancho * v.camara_frontal_px_alto) / 1000000.0", "display": "Cámara Frontal (MP)", "is_numeric": True, "table": None},
        "bateria": {"column": "v.bateria_capacidad_mah", "display": "Batería (mAh)", "is_numeric": True, "table": None},
        "carga_watts": {"column": "v.carga_rapida_watts", "display": "Carga Rápida (Watts)", "is_numeric": True, "table": None},

        # Categorical variables (bar chart)
        "certificado_ip": {"column": "cip.codigo", "display": "Certificado IP", "is_numeric": False, "table": "certificados_ip cip", "join": "LEFT JOIN certificados_ip cip ON v.certificado_ip_id = cip.id"},
        "tipo_pantalla": {"column": "tp.nombre", "display": "Tipo de Pantalla", "is_numeric": False, "table": "tipos_pantalla tp", "join": "LEFT JOIN tipos_pantalla tp ON v.tipo_pantalla_id = tp.id"},
        "proteccion_pantalla": {"column": "pp.nombre", "display": "Protección de Pantalla", "is_numeric": False, "table": "proteccion_pantalla pp", "join": "LEFT JOIN proteccion_pantalla pp ON v.proteccion_pantalla_id = pp.id"},
        "sistema_operativo": {"column": "CONCAT(so.nombre, COALESCE(CONCAT(' ', v.so_version), ''))", "display": "Sistema Operativo", "is_numeric": False, "table": "sistemas_operativos so", "join": "LEFT JOIN sistemas_operativos so ON v.so_id = so.id"},
        "tiene_2g": {"column": "v.tiene_2g", "display": "Conectividad 2G", "is_numeric": False, "table": None},
        "tiene_3g": {"column": "v.tiene_3g", "display": "Conectividad 3G", "is_numeric": False, "table": None},
        "tiene_4g": {"column": "v.tiene_4g", "display": "Conectividad 4G", "is_numeric": False, "table": None},
        "tiene_5g": {"column": "v.tiene_5g", "display": "Conectividad 5G", "is_numeric": False, "table": None},
    }

    if field not in field_mapping:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Campo no válido: {field}"
        )

    field_info = field_mapping[field]
    column = field_info["column"]
    display_name = field_info["display"]
    is_numeric = field_info["is_numeric"]

    # Get variant name
    variant_name = await _get_variant_name(variante_id)

    # Get current variant value
    join_clause = field_info.get("join", "")
    variant_query = f"""
        SELECT {column} as value
        FROM variantes v
        {join_clause}
        WHERE v.id = :variante_id
    """
    variant_row = await db.fetch_one(variant_query, values={"variante_id": variante_id})

    if not variant_row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Variante no encontrada"
        )

    current_value = variant_row["value"]

    # If second variant is provided, get its value too
    current_value_2 = None
    variant_name_2 = None
    if variante_id_2 is not None:
        variant_name_2 = await _get_variant_name(variante_id_2)
        variant_row_2 = await db.fetch_one(variant_query, values={"variante_id": variante_id_2})
        if variant_row_2:
            current_value_2 = variant_row_2["value"]

    if is_numeric:
        # Count total records and nulls
        count_query = f"""
            SELECT
                COUNT(*) as total,
                COUNT({column}) as non_null
            FROM variantes v
            {join_clause}
        """
        count_result = await db.fetch_one(count_query)
        total_registros = count_result['total']
        datos_no_nulos = count_result['non_null']
        datos_nulos = total_registros - datos_no_nulos

        # For numeric variables: get all raw values for histogram
        query = f"""
            SELECT {column} as value
            FROM variantes v
            {join_clause}
            WHERE {column} IS NOT NULL
            ORDER BY {column}
        """

        rows = await db.fetch_all(query)
        data = [row["value"] for row in rows]

        # Special handling for dates - convert to timestamps for histogram
        if field_info.get("convert_date", False):
            # Convert dates to numeric timestamps (using UTC to avoid timezone issues)
            numeric_data = []
            for val in data:
                if isinstance(val, str):
                    try:
                        dt = datetime.strptime(val.split()[0] if ' ' in val else val, '%Y-%m-%d')
                        # Use UTC to avoid timezone shift
                        numeric_data.append(dt.replace(tzinfo=None).timestamp() + dt.replace(hour=12).utcoffset().total_seconds() if dt.replace(hour=12).utcoffset() else dt.timestamp())
                    except (ValueError, AttributeError):
                        continue
                elif hasattr(val, 'timestamp'):
                    # Add 12 hours to avoid timezone issues at midnight
                    dt = datetime.fromtimestamp(val.timestamp())
                    numeric_data.append(datetime(dt.year, dt.month, dt.day, 12, 0).timestamp())
                elif hasattr(val, 'year'):
                    # It's a date object, set time to noon to avoid timezone issues
                    dt = datetime(val.year, val.month, val.day, 12, 0)
                    numeric_data.append(dt.timestamp())
            data = numeric_data

            # Convert current_value to timestamp (with noon time to avoid timezone issues)
            if isinstance(current_value, str):
                try:
                    dt = datetime.strptime(current_value.split()[0] if ' ' in current_value else current_value, '%Y-%m-%d')
                    current_value = datetime(dt.year, dt.month, dt.day, 12, 0).timestamp()
                except (ValueError, AttributeError):
                    pass
            elif hasattr(current_value, 'timestamp'):
                dt = datetime.fromtimestamp(current_value.timestamp())
                current_value = datetime(dt.year, dt.month, dt.day, 12, 0).timestamp()
            elif hasattr(current_value, 'year'):
                current_value = datetime(current_value.year, current_value.month, current_value.day, 12, 0).timestamp()

            # Convert current_value_2 to timestamp if exists (with noon time to avoid timezone issues)
            if current_value_2 is not None:
                if isinstance(current_value_2, str):
                    try:
                        dt = datetime.strptime(current_value_2.split()[0] if ' ' in current_value_2 else current_value_2, '%Y-%m-%d')
                        current_value_2 = datetime(dt.year, dt.month, dt.day, 12, 0).timestamp()
                    except (ValueError, AttributeError):
                        pass
                elif hasattr(current_value_2, 'timestamp'):
                    dt = datetime.fromtimestamp(current_value_2.timestamp())
                    current_value_2 = datetime(dt.year, dt.month, dt.day, 12, 0).timestamp()
                elif hasattr(current_value_2, 'year'):
                    current_value_2 = datetime(current_value_2.year, current_value_2.month, current_value_2.day, 12, 0).timestamp()

    else:
        # For categorical variables: get grouped data for bar chart
        # Count total records and nulls
        count_query = f"""
            SELECT
                COUNT(*) as total,
                COUNT({column}) as non_null
            FROM variantes v
            {join_clause}
        """
        count_result = await db.fetch_one(count_query)
        total_registros = count_result['total']
        datos_no_nulos = count_result['non_null']
        datos_nulos = total_registros - datos_no_nulos

        query = f"""
            SELECT {column} as value, COUNT(*) as count
            FROM variantes v
            {join_clause}
            WHERE {column} IS NOT NULL
            GROUP BY {column}
            ORDER BY {column}
        """

        rows = await db.fetch_all(query)
        data = [(row["value"], row["count"]) for row in rows]
        
        # Convert boolean fields (0/1) to "Sí"/"No"
        if field in ["tiene_2g", "tiene_3g", "tiene_4g", "tiene_5g"]:
            data = [("Sí" if value == 1 else "No", count) for value, count in data]
            current_value = "Sí" if current_value == 1 else "No"
            if current_value_2 is not None:
                current_value_2 = "Sí" if current_value_2 == 1 else "No"

    # Generate chart highlighting current variant(s)
    chart_base64 = chart_generator.generate_comparison_chart(
        field_name=display_name,
        data=data,
        current_value=current_value,
        variant_name=variant_name,
        is_numeric=is_numeric,
        datos_nulos=datos_nulos,
        current_value_2=current_value_2,
        variant_name_2=variant_name_2
    )

    return JSONResponse(content={"image": chart_base64})


@router.post("/comparacion-especificaciones")
async def get_grafico_comparacion_especificaciones(variante_id_1: int, variante_id_2: int):
    """
    Generate specifications comparison chart between two phone variants

    Returns base64-encoded PNG with comprehensive spec comparison:
    - Horizontal bar charts for numeric specs
    - Network connectivity comparison
    - Additional info (OS, screen type, IP certification)
    """
    # Get full specs for both variants
    specs_1 = await _get_variante_completa(variante_id_1)
    specs_2 = await _get_variante_completa(variante_id_2)

    # Get variant names
    variant_1_nombre = f"{specs_1['celular_nombre']}"
    if specs_1.get('modelo'):
        variant_1_nombre += f" ({specs_1['modelo']})"

    variant_2_nombre = f"{specs_2['celular_nombre']}"
    if specs_2.get('modelo'):
        variant_2_nombre += f" ({specs_2['modelo']})"

    # Generate chart
    chart_base64 = chart_generator.generate_specs_comparison_chart(
        variante_1_nombre=variant_1_nombre,
        variante_2_nombre=variant_2_nombre,
        specs_1=specs_1,
        specs_2=specs_2
    )

    return JSONResponse(content={"image": chart_base64})


async def _get_variant_name(variante_id: int) -> str:
    """Helper to get formatted variant name"""
    query = """
        SELECT c.nombre, v.modelo
        FROM variantes v
        INNER JOIN celulares c ON c.id = v.celular_id
        WHERE v.id = :variante_id
    """

    row = await db.fetch_one(query, values={"variante_id": variante_id})

    if not row:
        return f"Variante {variante_id}"

    name = row["nombre"]
    if row["modelo"]:
        name += f" ({row['modelo']})"

    return name
