"""
Script ETL principal para cargar datos de celulares desde JSON a MySQL.

REFACTORIZADO: Nueva estructura normalizada celulares base + variantes

Proceso completo:
1. Scraping de especificaciones desde TioMovil
2. Limpieza y transformación de datos
3. Carga a base de datos (celulares base + variantes)
4. Scraping de precios desde Fravega y Cetrogar
"""
import asyncio
import json
import pandas as pd
from limpieza_datos import transformar_dataframe
from database import db
import scraper_tiomovil
import scraper_fravega
import scraper_cetrogar

# Ruta al archivo JSON (relativa al script)
JSON_FILE_PATH = "celulares_tiomovil.json"

# FUNCIONES AUXILIARES: GET-OR-CREATE

async def get_or_create_tipo_pantalla(nombre):
    """
    Busca o crea un tipo de pantalla por nombre.

    Args:
        nombre: Nombre del tipo de pantalla (ej. "LTPO AMOLED")

    Returns:
        int: ID del tipo de pantalla
    """
    if nombre is None:
        return None

    # Buscar si existe
    query = "SELECT id FROM tipos_pantalla WHERE nombre = :nombre"
    result = await db.fetch_one(query=query, values={"nombre": nombre})

    if result:
        return result['id']

    # Si no existe, crear
    query = "INSERT INTO tipos_pantalla (nombre) VALUES (:nombre)"
    tipo_id = await db.execute(query=query, values={"nombre": nombre})
    print(f"  ✅ Nuevo tipo de pantalla creado: {nombre} (ID: {tipo_id})")
    return tipo_id


async def get_or_create_proteccion_pantalla(nombre):
    """
    Busca o crea una protección de pantalla por nombre.

    Args:
        nombre: Nombre de la protección (ej. "Dragon Crystal Glass")

    Returns:
        int: ID de la protección o None
    """
    if nombre is None:
        return None

    # Buscar si existe
    query = "SELECT id FROM proteccion_pantalla WHERE nombre = :nombre"
    result = await db.fetch_one(query=query, values={"nombre": nombre})

    if result:
        return result['id']

    # Si no existe, crear
    query = "INSERT INTO proteccion_pantalla (nombre) VALUES (:nombre)"
    proteccion_id = await db.execute(query=query, values={"nombre": nombre})
    print(f"  ✅ Nueva protección de pantalla creada: {nombre} (ID: {proteccion_id})")
    return proteccion_id


async def get_or_create_sistema_operativo(nombre):
    """
    Busca o crea un sistema operativo por nombre.

    Args:
        nombre: Nombre del OS (ej. "Android", "iOS")

    Returns:
        int: ID del sistema operativo o None
    """
    if nombre is None:
        return None

    # Buscar si existe
    query = "SELECT id FROM sistemas_operativos WHERE nombre = :nombre"
    result = await db.fetch_one(query=query, values={"nombre": nombre})

    if result:
        return result['id']

    # Si no existe, crear
    query = "INSERT INTO sistemas_operativos (nombre) VALUES (:nombre)"
    os_id = await db.execute(query=query, values={"nombre": nombre})
    print(f"  ✅ Nuevo sistema operativo creado: {nombre} (ID: {os_id})")
    return os_id


async def get_or_create_certificado_ip(codigo, descripcion=None):
    """
    Busca o crea un certificado IP por código.

    Args:
        codigo: Código del certificado IP (ej. "IP68", "IP67")
        descripcion: Descripción del certificado (del campo original del JSON)

    Returns:
        int: ID del certificado IP o None
    """
    if codigo is None:
        return None

    # Buscar si existe
    query = "SELECT id FROM certificados_ip WHERE codigo = :codigo"
    result = await db.fetch_one(query=query, values={"codigo": codigo})

    if result:
        return result['id']

    # Crear
    query = """
        INSERT INTO certificados_ip (codigo, descripcion)
        VALUES (:codigo, :descripcion)
    """
    values = {
        "codigo": codigo,
        "descripcion": descripcion
    }
    cert_id = await db.execute(query=query, values=values)
    print(f"  ✅ Nuevo certificado IP creado: {codigo} (ID: {cert_id})")
    return cert_id


async def get_or_create_celular_base(nombre, imagen_url=None):
    """
    Busca o crea un celular base por nombre.

    Args:
        nombre: Nombre del modelo base (ej. "Xiaomi Redmi 14C")
        imagen_url: URL de imagen representativa

    Returns:
        int: ID del celular base
    """
    # Buscar si existe
    query = "SELECT id FROM celulares WHERE nombre = :nombre"
    result = await db.fetch_one(query=query, values={"nombre": nombre})

    if result:
        # Si existe, actualizar imagen si se provee
        if imagen_url:
            query_update = "UPDATE celulares SET imagen_url = :imagen_url WHERE id = :id"
            await db.execute(query=query_update, values={"imagen_url": imagen_url, "id": result['id']})
        return result['id']

    # Si no existe, crear
    query = """
        INSERT INTO celulares (nombre, imagen_url)
        VALUES (:nombre, :imagen_url)
    """
    celular_id = await db.execute(query=query, values={"nombre": nombre, "imagen_url": imagen_url})
    print(f"  ✅ Nuevo celular base creado: {nombre} (ID: {celular_id})")
    return celular_id


# FUNCIÓN PRINCIPAL: UPSERT DE VARIANTE

async def upsert_variante(row):
    """
    Inserta o actualiza una variante de celular en la base de datos.

    Lógica:
    1. Crear/obtener celular base por nombre
    2. Obtener/crear IDs de tablas normalizadas (tipo_pantalla, proteccion_pantalla, so, certificado_ip)
    3. Verificar si la variante ya existe (por URL)
    4. Si existe: UPDATE
    5. Si no existe: INSERT

    Args:
        row: Serie de Pandas con los datos transformados del celular

    Returns:
        int: ID de la variante
    """
    # ----- PASO 1: Crear/obtener celular base -----
    celular_base_id = await get_or_create_celular_base(
        nombre=row['nombre'],
        imagen_url=row.get('imagen_url')
    )

    # ----- PASO 2: Obtener IDs de tablas normalizadas -----
    tipo_pantalla_id = await get_or_create_tipo_pantalla(row.get('tipo_pantalla_nombre'))
    proteccion_pantalla_id = await get_or_create_proteccion_pantalla(row.get('proteccion_pantalla_nombre'))
    so_id = await get_or_create_sistema_operativo(row.get('so_nombre'))
    certificado_ip_id = await get_or_create_certificado_ip(row.get('codigo'), row.get('proteccion_agua_descripcion'))

    # ----- PASO 3: Preparar datos de la variante -----
    variante_data = {
        'celular_id': celular_base_id,
        'url': row['url'],
        'modelo': row.get('modelo'),
        'fecha_lanzamiento': row.get('fecha_lanzamiento'),
        'certificado_ip_id': certificado_ip_id,
        'tipo_pantalla_id': tipo_pantalla_id,
        'pantalla_pulgadas': row.get('pantalla_pulgadas'),
        'resolucion_ancho': row.get('resolucion_ancho'),
        'resolucion_alto': row.get('resolucion_alto'),
        'proteccion_pantalla_id': proteccion_pantalla_id,
        'tasa_refresco_hz': row.get('tasa_refresco_hz'),
        'so_id': so_id,
        'so_version': row.get('so_version'),
        'benchmark_antutu': row.get('benchmark_antutu'),
        'benchmark_geekbench': row.get('benchmark_geekbench'),
        'ram_gb': row.get('ram_gb'),
        'almacenamiento_gb': row.get('almacenamiento_gb'),
        'tiene_2g': row.get('tiene_2g', False),
        'tiene_3g': row.get('tiene_3g', False),
        'tiene_4g': row.get('tiene_4g', False),
        'tiene_5g': row.get('tiene_5g', False),
        'camara_principal_px_ancho': row.get('camara_principal_px_ancho'),
        'camara_principal_px_alto': row.get('camara_principal_px_alto'),
        'camara_frontal_px_ancho': row.get('camara_frontal_px_ancho'),
        'camara_frontal_px_alto': row.get('camara_frontal_px_alto'),
        'bateria_capacidad_mah': row.get('bateria_capacidad_mah'),
        'carga_rapida_watts': row.get('carga_rapida_watts'),
        'otros_nombres': row.get('otros_nombres'),
        'chipset': row.get('chipset'),
        'cpu': row.get('cpu'),
        'gpu': row.get('gpu'),
    }

    # Convertir NaN a None para la base de datos
    for key, value in variante_data.items():
        if pd.isna(value):
            variante_data[key] = None

    # ----- PASO 4: Verificar si la variante ya existe (por URL) -----
    query_check = "SELECT id FROM variantes WHERE url = :url"
    existing = await db.fetch_one(query=query_check, values={"url": row['url']})

    if existing:
        # UPDATE
        variante_id = existing['id']
        query_update = """
            UPDATE variantes
            SET celular_id = :celular_id, modelo = :modelo,
                fecha_lanzamiento = :fecha_lanzamiento,
                certificado_ip_id = :certificado_ip_id,
                tipo_pantalla_id = :tipo_pantalla_id,
                pantalla_pulgadas = :pantalla_pulgadas,
                resolucion_ancho = :resolucion_ancho,
                resolucion_alto = :resolucion_alto,
                proteccion_pantalla_id = :proteccion_pantalla_id,
                tasa_refresco_hz = :tasa_refresco_hz,
                so_id = :so_id,
                so_version = :so_version,
                benchmark_antutu = :benchmark_antutu,
                benchmark_geekbench = :benchmark_geekbench,
                ram_gb = :ram_gb,
                almacenamiento_gb = :almacenamiento_gb,
                tiene_2g = :tiene_2g,
                tiene_3g = :tiene_3g,
                tiene_4g = :tiene_4g,
                tiene_5g = :tiene_5g,
                camara_principal_px_ancho = :camara_principal_px_ancho,
                camara_principal_px_alto = :camara_principal_px_alto,
                camara_frontal_px_ancho = :camara_frontal_px_ancho,
                camara_frontal_px_alto = :camara_frontal_px_alto,
                bateria_capacidad_mah = :bateria_capacidad_mah,
                carga_rapida_watts = :carga_rapida_watts,
                otros_nombres = :otros_nombres,
                chipset = :chipset,
                cpu = :cpu,
                gpu = :gpu
            WHERE id = :id
        """
        values_update = {**variante_data, 'id': variante_id}
        await db.execute(query=query_update, values=values_update)
        print(f"  ⬆️ Variante actualizada: {row['nombre']} (ID: {variante_id})")

    else:
        # INSERT
        query_insert = """
            INSERT INTO variantes (
                celular_id, url, modelo, fecha_lanzamiento,
                certificado_ip_id, tipo_pantalla_id, pantalla_pulgadas,
                resolucion_ancho, resolucion_alto,
                proteccion_pantalla_id, tasa_refresco_hz,
                so_id, so_version,
                benchmark_antutu, benchmark_geekbench,
                ram_gb, almacenamiento_gb,
                tiene_2g, tiene_3g, tiene_4g, tiene_5g,
                camara_principal_px_ancho, camara_principal_px_alto,
                camara_frontal_px_ancho, camara_frontal_px_alto,
                bateria_capacidad_mah, carga_rapida_watts,
                otros_nombres, chipset, cpu, gpu
            ) VALUES (
                :celular_id, :url, :modelo, :fecha_lanzamiento,
                :certificado_ip_id, :tipo_pantalla_id, :pantalla_pulgadas,
                :resolucion_ancho, :resolucion_alto,
                :proteccion_pantalla_id, :tasa_refresco_hz,
                :so_id, :so_version,
                :benchmark_antutu, :benchmark_geekbench,
                :ram_gb, :almacenamiento_gb,
                :tiene_2g, :tiene_3g, :tiene_4g, :tiene_5g,
                :camara_principal_px_ancho, :camara_principal_px_alto,
                :camara_frontal_px_ancho, :camara_frontal_px_alto,
                :bateria_capacidad_mah, :carga_rapida_watts,
                :otros_nombres, :chipset, :cpu, :gpu
            )
        """
        variante_id = await db.execute(query=query_insert, values=variante_data)
        print(f"  ➕ Nueva variante creada: {row['nombre']} (ID: {variante_id})")

    return variante_id


# ETL PIPELINE

async def main():
    """
    Pipeline ETL completo:
    PASO 1: Scraping de especificaciones (TioMovil)
    PASO 2: Limpieza y transformación de datos
    PASO 3: Carga a base de datos MySQL
    PASO 4: Scraping de precios (Fravega y Cetrogar)
    """
    print("=" * 80)
    print("ETL COMPLETO: SCRAPING → TRANSFORMACIÓN → CARGA → PRECIOS")
    print("=" * 80)

    # ----- PASO 1: SCRAPING DE ESPECIFICACIONES (TIOMOVIL) -----
    print("\n" + "=" * 80)
    print("PASO 1: SCRAPING DE ESPECIFICACIONES DESDE TIOMOVIL")
    print("=" * 80)
    print("🌐 Ejecutando scraper de TioMovil para obtener especificaciones...")
    scraper_tiomovil.main()
    print(f"✅ Especificaciones extraídas y guardadas en {JSON_FILE_PATH}")

    # ----- PASO 2: LIMPIEZA Y TRANSFORMACIÓN -----
    print("\n" + "=" * 80)
    print("PASO 2: LIMPIEZA Y TRANSFORMACIÓN DE DATOS")
    print("=" * 80)
    print(f"📂 Leyendo datos desde {JSON_FILE_PATH}...")
    with open(JSON_FILE_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    df_raw = pd.DataFrame(data)
    print(f"✅ {len(df_raw)} registros cargados desde {JSON_FILE_PATH}")

    print("\n🔄 Aplicando transformaciones (filtrado por región y limpieza)...")
    df_clean = transformar_dataframe(df_raw)
    print(f"✅ Transformación completada: {len(df_clean)} registros")
    print(f"   Columnas: {list(df_clean.columns)}")

    # ----- PASO 3: CARGA A BASE DE DATOS -----
    print("\n" + "=" * 80)
    print("PASO 3: CARGA A BASE DE DATOS MYSQL")
    print("=" * 80)

    # Conectar a la base de datos
    await db.connect()
    print("✅ Conectado a MySQL")

    # Cargar cada registro
    total = len(df_clean)
    print(f"\n🔁 Procesando {total} variantes...")
    for idx, row in df_clean.iterrows():
        await upsert_variante(row)

    # Desconectar
    await db.disconnect()
    print("\n✅ Desconectado de MySQL")
    print(f"📊 Total de variantes procesadas: {total}")
    print(f"📋 Verificar con: SELECT COUNT(*) FROM celulares; SELECT COUNT(*) FROM variantes;")

    # ----- PASO 4: SCRAPING DE PRECIOS -----
    print("\n" + "=" * 80)
    print("PASO 4: SCRAPING DE PRECIOS DESDE TIENDAS")
    print("=" * 80)

    print("\n🛒 4.1: Scraping de precios desde Fravega...")
    scraper_fravega_instance = scraper_fravega.ScraperFravega()
    await scraper_fravega_instance.run()
    print("✅ Scraping de Fravega completado")

    print("\n� 4.2: Scraping de precios desde Cetrogar...")
    scraper_cetrogar_instance = scraper_cetrogar.ScraperCetrogar()
    await scraper_cetrogar_instance.run()
    print("✅ Scraping de Cetrogar completado")

    # ----- RESUMEN FINAL -----
    print("\n" + "=" * 80)
    print("✅ PIPELINE ETL COMPLETO FINALIZADO")
    print("=" * 80)
    print("📊 Resumen:")
    print(f"   ✓ Especificaciones scrapeadas desde TioMovil")
    print(f"   ✓ Datos transformados y limpiados")
    print(f"   ✓ {total} variantes cargadas en la base de datos")
    print(f"   ✓ Precios actualizados desde Fravega y Cetrogar")
    print("=" * 80)



if __name__ == "__main__":
    asyncio.run(main())
