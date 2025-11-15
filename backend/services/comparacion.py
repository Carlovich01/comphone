"""
Comparación service layer
Business logic for comparing two phone variants
"""
from typing import Dict, Any
from fastapi import HTTPException, status

from config.database import db
from schemas.comparacion import ComparacionRequest, ComparacionResponse, EspecComparada
from services.celular import _get_variantes_detalladas
from services.precio import get_precios_variante


async def comparar_variantes(request: ComparacionRequest) -> ComparacionResponse:
    """
    Compare two phone variants side-by-side

    Args:
        request: Comparison request with two variant IDs

    Returns:
        Comprehensive comparison data with specs, prices, and charts
    """
    # Get detailed information for both variants
    variante_1 = await _get_variante_completa(request.variante_id_1)
    variante_2 = await _get_variante_completa(request.variante_id_2)

    # Compare specifications
    especificaciones = _comparar_especificaciones(variante_1, variante_2)

    # Get prices
    precios_1_obj = await get_precios_variante(request.variante_id_1)
    precios_2_obj = await get_precios_variante(request.variante_id_2)

    precios_1 = [p.dict() for p in precios_1_obj.precios_por_tienda]
    precios_2 = [p.dict() for p in precios_2_obj.precios_por_tienda]

    # Determine price winner (cheapest)
    ganador_precio = None
    if precios_1_obj.precio_actual_min and precios_2_obj.precio_actual_min:
        if precios_1_obj.precio_actual_min < precios_2_obj.precio_actual_min:
            ganador_precio = 1
        elif precios_2_obj.precio_actual_min < precios_1_obj.precio_actual_min:
            ganador_precio = 2

    return ComparacionResponse(
        variante_1=variante_1,
        variante_2=variante_2,
        especificaciones=especificaciones,
        precios_1=precios_1,
        precios_2=precios_2,
        ganador_precio=ganador_precio,
        puntuacion_calidad_precio_1=variante_1.get("calidad_precio_score"),
        puntuacion_calidad_precio_2=variante_2.get("calidad_precio_score")
    )


async def _get_variante_completa(variante_id: int) -> Dict[str, Any]:
    """Get complete variant information as dictionary"""
    query = """
        SELECT v.*,
               c.nombre as celular_nombre,
               c.imagen_url as imagen_url,
               tp.id as tipo_pantalla_id, tp.nombre as tipo_pantalla_nombre,
               pp.id as proteccion_pantalla_id, pp.nombre as proteccion_pantalla_nombre,
               so.id as so_id, so.nombre as so_nombre,
               cip.id as certificado_ip_id, cip.codigo as certificado_ip_codigo,
               cip.descripcion as certificado_ip_descripcion,
               MIN(p.precio) as precio_actual
        FROM variantes v
        INNER JOIN celulares c ON c.id = v.celular_id
        LEFT JOIN tipos_pantalla tp ON tp.id = v.tipo_pantalla_id
        LEFT JOIN proteccion_pantalla pp ON pp.id = v.proteccion_pantalla_id
        LEFT JOIN sistemas_operativos so ON so.id = v.so_id
        LEFT JOIN certificados_ip cip ON cip.id = v.certificado_ip_id
        LEFT JOIN precios p ON p.variante_id = v.id
        WHERE v.id = :variante_id
        GROUP BY v.id
    """

    row = await db.fetch_one(query=query, values={"variante_id": variante_id})

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Variante con ID {variante_id} no encontrada"
        )

    row_dict = dict(row)

    # Build nested objects
    tipo_pantalla = None
    if row_dict.get("tipo_pantalla_id"):
        tipo_pantalla = {
            "id": row_dict["tipo_pantalla_id"],
            "nombre": row_dict["tipo_pantalla_nombre"]
        }

    proteccion_pantalla = None
    if row_dict.get("proteccion_pantalla_id"):
        proteccion_pantalla = {
            "id": row_dict["proteccion_pantalla_id"],
            "nombre": row_dict["proteccion_pantalla_nombre"]
        }

    sistema_operativo = None
    if row_dict.get("so_id"):
        sistema_operativo = {
            "id": row_dict["so_id"],
            "nombre": row_dict["so_nombre"]
        }

    certificado_ip = None
    if row_dict.get("certificado_ip_id"):
        certificado_ip = {
            "id": row_dict["certificado_ip_id"],
            "codigo": row_dict["certificado_ip_codigo"],
            "descripcion": row_dict.get("certificado_ip_descripcion")
        }

    # Calculate quality-price score
    from utils.score_calculator import score_calculator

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

    # Extract marca from celular_nombre (first word)
    marca = row_dict.get("celular_nombre", "").split()[0] if row_dict.get("celular_nombre") else None

    return {
        "id": row_dict["id"],
        "celular_nombre": row_dict["celular_nombre"],
        "marca": marca,
        "imagen_url": row_dict.get("imagen_url"),
        "url": row_dict.get("url"),
        "modelo": row_dict.get("modelo"),
        "otros_nombres": row_dict.get("otros_nombres"),
        "fecha_lanzamiento": row_dict.get("fecha_lanzamiento"),
        "updated_at": row_dict.get("updated_at"),
        "certificado_ip": certificado_ip,
        "certificado_ip_nombre": row_dict.get("certificado_ip_codigo"),
        "tipo_pantalla": tipo_pantalla,
        "tipo_pantalla_nombre": row_dict.get("tipo_pantalla_nombre"),
        "pantalla_pulgadas": row_dict.get("pantalla_pulgadas"),
        "resolucion_ancho": row_dict.get("resolucion_ancho"),
        "resolucion_alto": row_dict.get("resolucion_alto"),
        "proteccion_pantalla": proteccion_pantalla,
        "proteccion_pantalla_nombre": row_dict.get("proteccion_pantalla_nombre"),
        "tasa_refresco_hz": row_dict.get("tasa_refresco_hz"),
        "sistema_operativo": sistema_operativo,
        "sistema_operativo_nombre": row_dict.get("so_nombre"),
        "so_version": row_dict.get("so_version"),
        "benchmark_antutu": row_dict.get("benchmark_antutu"),
        "benchmark_geekbench": row_dict.get("benchmark_geekbench"),
        "ram_gb": row_dict.get("ram_gb"),
        "almacenamiento_gb": row_dict.get("almacenamiento_gb"),
        "tiene_2g": row_dict.get("tiene_2g", False),
        "tiene_3g": row_dict.get("tiene_3g", False),
        "tiene_4g": row_dict.get("tiene_4g", False),
        "tiene_5g": row_dict.get("tiene_5g", False),
        "camara_principal_px_ancho": row_dict.get("camara_principal_px_ancho"),
        "camara_principal_px_alto": row_dict.get("camara_principal_px_alto"),
        "camara_frontal_px_ancho": row_dict.get("camara_frontal_px_ancho"),
        "camara_frontal_px_alto": row_dict.get("camara_frontal_px_alto"),
        "bateria_capacidad_mah": row_dict.get("bateria_capacidad_mah"),
        "carga_rapida_watts": row_dict.get("carga_rapida_watts"),
        "chipset": row_dict.get("chipset"),
        "cpu": row_dict.get("cpu"),
        "gpu": row_dict.get("gpu"),
        "calidad_precio_score": puntuacion_calidad_precio,
        "precio_actual": row_dict.get("precio_actual")
    }


def _comparar_especificaciones(var1: Dict, var2: Dict) -> list[EspecComparada]:
    """Compare specifications and determine which is better"""
    especificaciones = []

    # RAM
    if var1.get("ram_gb") is not None or var2.get("ram_gb") is not None:
        val1 = var1.get("ram_gb") or 0
        val2 = var2.get("ram_gb") or 0
        mejor = 1 if val1 > val2 else (2 if val2 > val1 else None)
        especificaciones.append(EspecComparada(
            nombre="RAM (GB)",
            valor_1=f"{val1} GB" if val1 else "N/A",
            valor_2=f"{val2} GB" if val2 else "N/A",
            mejor=mejor
        ))

    # Almacenamiento
    if var1.get("almacenamiento_gb") is not None or var2.get("almacenamiento_gb") is not None:
        val1 = var1.get("almacenamiento_gb") or 0
        val2 = var2.get("almacenamiento_gb") or 0
        mejor = 1 if val1 > val2 else (2 if val2 > val1 else None)
        especificaciones.append(EspecComparada(
            nombre="Almacenamiento (GB)",
            valor_1=f"{val1} GB" if val1 else "N/A",
            valor_2=f"{val2} GB" if val2 else "N/A",
            mejor=mejor
        ))

    # Pantalla
    if var1.get("pantalla_pulgadas") is not None or var2.get("pantalla_pulgadas") is not None:
        val1 = var1.get("pantalla_pulgadas") or 0
        val2 = var2.get("pantalla_pulgadas") or 0
        mejor = 1 if val1 > val2 else (2 if val2 > val1 else None)
        especificaciones.append(EspecComparada(
            nombre="Tamaño Pantalla",
            valor_1=f"{val1}\"" if val1 else "N/A",
            valor_2=f"{val2}\"" if val2 else "N/A",
            mejor=mejor
        ))

    # Resolución
    if (var1.get("resolucion_ancho") and var1.get("resolucion_alto")) or \
       (var2.get("resolucion_ancho") and var2.get("resolucion_alto")):
        res1 = (var1.get("resolucion_ancho") or 0) * (var1.get("resolucion_alto") or 0)
        res2 = (var2.get("resolucion_ancho") or 0) * (var2.get("resolucion_alto") or 0)
        mejor = 1 if res1 > res2 else (2 if res2 > res1 else None)
        especificaciones.append(EspecComparada(
            nombre="Resolución",
            valor_1=f"{var1.get('resolucion_ancho')}x{var1.get('resolucion_alto')}" if var1.get("resolucion_ancho") else "N/A",
            valor_2=f"{var2.get('resolucion_ancho')}x{var2.get('resolucion_alto')}" if var2.get("resolucion_ancho") else "N/A",
            mejor=mejor
        ))

    # Tasa de refresco
    if var1.get("tasa_refresco_hz") is not None or var2.get("tasa_refresco_hz") is not None:
        val1 = var1.get("tasa_refresco_hz") or 0
        val2 = var2.get("tasa_refresco_hz") or 0
        mejor = 1 if val1 > val2 else (2 if val2 > val1 else None)
        especificaciones.append(EspecComparada(
            nombre="Tasa Refresco (Hz)",
            valor_1=f"{val1} Hz" if val1 else "N/A",
            valor_2=f"{val2} Hz" if val2 else "N/A",
            mejor=mejor
        ))

    # Batería
    if var1.get("bateria_capacidad_mah") is not None or var2.get("bateria_capacidad_mah") is not None:
        val1 = var1.get("bateria_capacidad_mah") or 0
        val2 = var2.get("bateria_capacidad_mah") or 0
        mejor = 1 if val1 > val2 else (2 if val2 > val1 else None)
        especificaciones.append(EspecComparada(
            nombre="Batería (mAh)",
            valor_1=f"{val1} mAh" if val1 else "N/A",
            valor_2=f"{val2} mAh" if val2 else "N/A",
            mejor=mejor
        ))

    # Carga rápida
    if var1.get("carga_rapida_watts") is not None or var2.get("carga_rapida_watts") is not None:
        val1 = var1.get("carga_rapida_watts") or 0
        val2 = var2.get("carga_rapida_watts") or 0
        mejor = 1 if val1 > val2 else (2 if val2 > val1 else None)
        especificaciones.append(EspecComparada(
            nombre="Carga Rápida (W)",
            valor_1=f"{val1} W" if val1 else "N/A",
            valor_2=f"{val2} W" if val2 else "N/A",
            mejor=mejor
        ))

    # Cámara principal
    if (var1.get("camara_principal_px_ancho") and var1.get("camara_principal_px_alto")) or \
       (var2.get("camara_principal_px_ancho") and var2.get("camara_principal_px_alto")):
        mp1 = ((var1.get("camara_principal_px_ancho") or 0) * (var1.get("camara_principal_px_alto") or 0)) / 1_000_000
        mp2 = ((var2.get("camara_principal_px_ancho") or 0) * (var2.get("camara_principal_px_alto") or 0)) / 1_000_000
        mejor = 1 if mp1 > mp2 else (2 if mp2 > mp1 else None)
        especificaciones.append(EspecComparada(
            nombre="Cámara Principal",
            valor_1=f"{mp1:.1f} MP" if mp1 else "N/A",
            valor_2=f"{mp2:.1f} MP" if mp2 else "N/A",
            mejor=mejor
        ))

    # Benchmark
    if var1.get("benchmark_antutu") is not None or var2.get("benchmark_antutu") is not None:
        val1 = var1.get("benchmark_antutu") or 0
        val2 = var2.get("benchmark_antutu") or 0
        mejor = 1 if val1 > val2 else (2 if val2 > val1 else None)
        especificaciones.append(EspecComparada(
            nombre="AnTuTu Score",
            valor_1=f"{val1:,}" if val1 else "N/A",
            valor_2=f"{val2:,}" if val2 else "N/A",
            mejor=mejor
        ))

    # Conectividad 5G
    val1_5g = var1.get("tiene_5g", False)
    val2_5g = var2.get("tiene_5g", False)
    mejor_5g = 1 if (val1_5g and not val2_5g) else (2 if (val2_5g and not val1_5g) else None)
    especificaciones.append(EspecComparada(
        nombre="5G",
        valor_1="Sí" if val1_5g else "No",
        valor_2="Sí" if val2_5g else "No",
        mejor=mejor_5g
    ))

    return especificaciones
