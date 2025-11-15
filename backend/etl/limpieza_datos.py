"""
Funciones de transformación y limpieza de datos según especificaciones de celulares_tiomovil.md.
"""
import re
import pandas as pd
import numpy as np
from datetime import datetime


# ==================== FILTRADO DE DATOS ====================

# Regiones permitidas para el análisis
REGIONES_PERMITIDAS = {"Global","América Latina","Argentina"}

def is_region_allowed(region_value: str) -> bool:
    """
    Verifica si la región del celular está en las regiones permitidas.
    El campo puede contener múltiples regiones/países separados por comas.
    Ejemplos: "(Global, Internacional)", "(América Latina), Argentina, Brasil", etc.

    Args:
        region_value: String con la región o regiones separadas por comas

    Returns:
        True si alguna región está permitida, False en caso contrario
    """
    if not region_value or pd.isna(region_value):
        return False

    # Parsear el valor: separar por comas y limpiar espacios/paréntesis
    regions = []
    for part in str(region_value).split(","):
        cleaned = part.strip().replace("(", "").replace(")", "").strip()
        if cleaned:
            regions.append(cleaned)

    # Verificar si alguna región parseada está en las permitidas
    for region in regions:
        if region in REGIONES_PERMITIDAS:
            return True

    return False


def filtrar_por_region(df: pd.DataFrame, columna_region: str = 'Región o país donde se vende') -> pd.DataFrame:
    """
    Filtra el DataFrame manteniendo solo los celulares de regiones permitidas.

    Args:
        df: DataFrame con los datos crudos
        columna_region: Nombre de la columna que contiene la región

    Returns:
        DataFrame filtrado
    """
    if columna_region not in df.columns:
        raise ValueError(f"La columna '{columna_region}' no existe en el DataFrame")

    # Aplicar filtro
    mask = df[columna_region].apply(is_region_allowed)
    df_filtrado = df[mask].copy()

    # Log de filtrado
    total_original = len(df)
    total_filtrado = len(df_filtrado)
    descartados = total_original - total_filtrado

    print(f"✅ Filtrado por región completado:")
    print(f"   - Registros originales: {total_original}")
    print(f"   - Registros válidos: {total_filtrado}")
    print(f"   - Registros descartados: {descartados}")
    print(f"   - Tasa de retención: {total_filtrado/total_original*100:.1f}%")

    return df_filtrado


# ==================== EXTRACCIÓN DE DATOS ====================


def extraer_numero_entero(texto, patron=r'(\d+)'):
    """
    Extrae el primer número entero de un string usando regex.

    Args:
        texto: String con el número (ej. "120Hz", "7000 mAh")
        patron: Patrón regex personalizado (default: busca dígitos)

    Returns:
        int o None
    """
    if pd.isna(texto) or texto == "No compatible" or texto == "especificación no registrada":
        return None

    match = re.search(patron, str(texto))
    if match:
        return int(match.group(1))
    return None


def extraer_numero_decimal(texto, patron=r'(\d+\.?\d*)'):
    """
    Extrae el primer número decimal de un string.

    Args:
        texto: String con el número (ej. "6.3\" pulgadas", "256.54GB")

    Returns:
        float o None
    """
    if pd.isna(texto) or texto == "No compatible" or texto == "especificación no registrada":
        return None

    match = re.search(patron, str(texto))
    if match:
        return float(match.group(1))
    return None


def extraer_certificate_ip(texto):
    """
    Extrae el código de certificación IP (ej. "IP68", "IP48") de un string.

    Ejemplo:
        "Certificado IP68: a prueba de agua..." -> "IP68"
    """
    if pd.isna(texto) or texto == "No compatible":
        return None

    match = re.search(r'(IP\d{2})', str(texto), re.IGNORECASE)
    if match:
        return match.group(1).upper()
    return None


def parsear_fecha_lanzamiento(texto):
    """
    Transforma una fecha en formato "27/9/2025, Anunciado: 25/9/2025"
    a un objeto datetime tomando solo la fecha principal.

    Reglas:
        - Tomar solo la parte antes de la coma
        - Convertir a datetime
        - Manejar valores nulos
    """
    if pd.isna(texto):
        return None

    # Aislar la primera fecha (antes de la coma)
    fecha_str = str(texto).split(',')[0].strip()

    try:
        # Convertir a datetime con formato día/mes/año
        return datetime.strptime(fecha_str, '%d/%m/%Y').date()
    except (ValueError, AttributeError):
        return None


def extraer_pulgadas(texto):
    """
    Extrae el tamaño de pantalla en pulgadas.

    Ejemplo:
        "6.3\" pulgadas" -> 6.3
    """
    return extraer_numero_decimal(texto)


def extraer_resolucion(texto):
    """
    Extrae ancho, alto y calcula total de píxeles de la resolución.

    Ejemplo:
        "1220x2656 píxeles (19.5:9)" -> (1220, 2656, 3240320)

    Returns:
        tuple: (ancho: int, alto: int, total_pixeles: int)
    """
    if pd.isna(texto) or texto == "especificación no registrada":
        return None, None, None

    # Buscar patrón "1220x2656"
    match = re.search(r'(\d+)x(\d+)', str(texto))
    if match:
        ancho = int(match.group(1))
        alto = int(match.group(2))
        total_pixeles = ancho * alto
        return ancho, alto, total_pixeles

    return None, None, None


def extraer_tasa_refresco(texto):
    """
    Extrae la tasa de refresco en Hz.

    Ejemplo:
        "120Hz" -> 120
    """
    return extraer_numero_entero(texto)


def dividir_sistema_operativo(texto):
    """
    Divide el sistema operativo en nombre y versión.

    Ejemplo:
        "Android 16" -> ("Android", 16.0)
        "iOS 17.5" -> ("iOS", 17.5)

    Returns:
        tuple: (nombre: str, version: float)
    """
    if pd.isna(texto):
        return None, None

    # Dividir por espacio (máximo 1 split)
    partes = str(texto).split(' ', 1)

    if len(partes) == 2:
        nombre = partes[0].strip()

        # Extraer versión numérica
        version_match = re.search(r'(\d+\.?\d*)', partes[1])
        version = float(version_match.group(1)) if version_match else None

        return nombre, version

    return partes[0].strip(), None


def extraer_benchmark_antutu(texto):
    """
    Extrae el puntaje de AnTuTu.

    Ejemplo:
        "AnTuTu: 3492566 (v11)|Geekbench: 11228 (v6.5)" -> 3492566
    """
    if pd.isna(texto):
        return None

    match = re.search(r'AnTuTu:\s*(\d+)', str(texto), re.IGNORECASE)
    if match:
        return int(match.group(1))
    return None


def extraer_benchmark_geekbench(texto):
    """
    Extrae el puntaje de Geekbench.

    Ejemplo:
        "AnTuTu: 3492566 (v11)|Geekbench: 11228 (v6.5)" -> 11228
    """
    if pd.isna(texto):
        return None

    match = re.search(r'Geekbench:\s*(\d+)', str(texto), re.IGNORECASE)
    if match:
        return int(match.group(1))
    return None


def extraer_ram_gb(texto):
    """
    Extrae la capacidad de RAM en GB.

    Ejemplo:
        "16GB LPDDR5X" -> 16
    """
    return extraer_numero_entero(texto)


def extraer_almacenamiento_gb(texto):
    """
    Extrae la capacidad de almacenamiento y la convierte a GB (entero).

    Ejemplos:
        "1TB (964GB disponible)" -> 1000
        "256GB" -> 256
        "512GB" -> 512

    Reglas:
        - Si es "TB", multiplicar por 1000
        - Si es "GB", tomar el número directamente
        - Siempre devolver entero (int)
    """
    if pd.isna(texto):
        return None

    # Buscar patrón con TB
    match_tb = re.search(r'(\d+\.?\d*)\s*TB', str(texto), re.IGNORECASE)
    if match_tb:
        # Convertir a GB y truncar a entero
        return int(float(match_tb.group(1)) * 1000)

    # Buscar patrón con GB (reemplazar comas por puntos)
    texto_limpio = str(texto).replace(',', '.')
    match_gb = re.search(r'(\d+\.?\d*)\s*GB', texto_limpio, re.IGNORECASE)
    if match_gb:
        # Truncar a entero
        return int(float(match_gb.group(1)))

    return None

def detectar_red(texto, tecnologia):
    """
    Detecta si el celular soporta una tecnología de red específica.

    Args:
        texto: String con las redes (ej. "2G, 3G, 4G, 5G")
        tecnologia: Tecnología a buscar (ej. "5G", "4G")

    Returns:
        bool
    """
    if pd.isna(texto):
        return False

    return tecnologia.upper() in str(texto).upper()


def extraer_camara_resolucion(texto):
    """
    Extrae la resolución de la cámara: ancho, alto y calcula el total de píxeles.

    Ejemplo:
        "8160x6120 píxeles" -> (49939200, 8160, 6120)
        "especificación no registrada" -> (None, None, None)

    Returns:
        tuple: (total_pixeles: int, ancho: int, alto: int) o (None, None, None)
    """
    if pd.isna(texto) or texto == "especificación no registrada":
        return None, None, None

    # Limpiar el texto
    texto_limpio = str(texto).replace(' píxeles', '').strip()

    # Buscar patrón "8160x6120"
    match = re.search(r'(\d+)x(\d+)', texto_limpio)
    if match:
        ancho = int(match.group(1))
        alto = int(match.group(2))
        total_pixeles = ancho * alto
        return total_pixeles, ancho, alto

    return None, None, None


def extraer_bateria_mah(texto):
    """
    Extrae la capacidad de batería en mAh.

    Ejemplo:
        "7000 mAh" -> 7000
    """
    return extraer_numero_entero(texto)



def extraer_carga_rapida_watts(texto):
    """
    Extrae la potencia de carga rápida en watts.

    Ejemplo:
        "100W Carga rápida por cable|..." -> 100.0
    """
    if pd.isna(texto):
        return None

    match = re.search(r'(\d+)W\s+Carga\s+[rR]ápida', str(texto))
    if match:
        return float(match.group(1))
    return None


def tiene_quick_charge(texto):
    """
    Detecta si el celular tiene Quick Charge.

    Returns:
        bool
    """
    if pd.isna(texto):
        return False

    texto_upper = str(texto).upper()
    return 'QUICK CHARGE' in texto_upper or 'CARGA RAPIDA' in texto_upper


def limpiar_modelo(texto):
    """
    Elimina paréntesis del modelo.

    Ejemplo:
        "(1TB)" -> "1TB"
    """
    if pd.isna(texto):
        return None

    return str(texto).replace('(', '').replace(')', '').strip()


def  limpiar_campo_especificaciones(texto):
    """
    Reemplaza el delimitador "|" por espacios en campos de especificaciones
    (Chipset, CPU, GPU).

    Ejemplo:
        "64bits:|Qualcomm|..." -> "64bits: Qualcomm ..."
    """
    if pd.isna(texto):
        return None

    return str(texto).replace('|', ' ')


def manejar_no_compatible(texto):
    """
    Convierte "No compatible" a None/NaN.

    Esto es importante para campos normalizados que pueden no tener valor.
    """
    if pd.isna(texto) or str(texto).strip() == "No compatible":
        return None

    return str(texto).strip()


def transformar_dataframe(df):
    """
    Aplica todas las transformaciones al DataFrame de celulares.
    Incluye filtrado por región y características.

    Args:
        df: DataFrame con los datos crudos del JSON

    Returns:
        DataFrame transformado y listo para cargar en la BD
    """
    # PASO 1: Filtrar por región (antes de transformar para ahorrar procesamiento)
    print("\n" + "="*70)
    print("PASO 1: FILTRADO POR REGIÓN")
    print("="*70)
    df = filtrar_por_region(df)

    if df.empty:
        print("⚠️ No quedaron registros después del filtrado por región")
        return pd.DataFrame()

    # PASO 2: Transformar datos
    print("\n" + "="*70)
    print("PASO 2: TRANSFORMACIÓN DE DATOS")
    print("="*70)
    
    df_transform = pd.DataFrame()

    # ----- CAMPOS BÁSICOS -----
    df_transform['url'] = df['URL']
    df_transform['nombre'] = df['Nombre del Celular']
    df_transform['modelo'] = df['Modelo_Celular'].apply(limpiar_modelo)
    df_transform['imagen_url'] = df['Imagen']

    # ----- FECHA DE LANZAMIENTO -----
    df_transform['fecha_lanzamiento'] = df['Fecha lanzamiento'].apply(parsear_fecha_lanzamiento)

    # ----- PROTECCIÓN AL AGUA -----
    df_transform['codigo'] = df['Protección frente al agua y otros'].apply(extraer_certificate_ip)
    df_transform['proteccion_agua_descripcion'] = df['Protección frente al agua y otros']

    # ----- PANTALLA - TIPO (será normalizado después) -----
    df_transform['tipo_pantalla_nombre'] = df['Tipo pantalla'].apply(lambda x: x.strip() if pd.notna(x) else None)

    # ----- PANTALLA - TAMAÑO -----
    df_transform['pantalla_pulgadas'] = df['Tamaño pantalla'].apply(extraer_pulgadas)

    # ----- PANTALLA - RESOLUCIÓN -----
    resolucion = df['Resolución'].apply(extraer_resolucion)
    df_transform['resolucion_ancho'] = resolucion.apply(lambda x: x[0] if x else None)
    df_transform['resolucion_alto'] = resolucion.apply(lambda x: x[1] if x else None)

    # ----- PANTALLA - PROTECCIÓN (será normalizado después) -----
    df_transform['proteccion_pantalla_nombre'] = df['Pantalla resistente a arañazos'].apply(manejar_no_compatible)

    # ----- PANTALLA - TASA DE REFRESCO -----
    df_transform['tasa_refresco_hz'] = df['Tasa de refresco'].apply(extraer_tasa_refresco)

    # ----- SISTEMA OPERATIVO -----
    os_datos = df['Versión del sistema'].apply(dividir_sistema_operativo)
    df_transform['so_nombre'] = os_datos.apply(lambda x: x[0] if x else None)
    df_transform['so_version'] = os_datos.apply(lambda x: x[1] if x else None)

    # ----- BENCHMARKS -----
    df_transform['benchmark_antutu'] = df['Rendimiento (benchmark)'].apply(extraer_benchmark_antutu)
    df_transform['benchmark_geekbench'] = df['Rendimiento (benchmark)'].apply(extraer_benchmark_geekbench)

    # ----- MEMORIA -----
    df_transform['ram_gb'] = df['Memoria RAM'].apply(extraer_ram_gb)
    df_transform['almacenamiento_gb'] = df['Memoria interna'].apply(extraer_almacenamiento_gb)

    # ----- REDES MÓVILES -----
    df_transform['tiene_2g'] = df['Redes móviles'].apply(lambda x: detectar_red(x, '2G'))
    df_transform['tiene_3g'] = df['Redes móviles'].apply(lambda x: detectar_red(x, '3G'))
    df_transform['tiene_4g'] = df['Redes móviles'].apply(lambda x: detectar_red(x, '4G'))
    df_transform['tiene_5g'] = df['Redes móviles'].apply(lambda x: detectar_red(x, '5G'))

    # ----- CÁMARAS -----
    # Cámara principal
    camara_principal = df['Resolución cámara principal'].apply(extraer_camara_resolucion)
    df_transform['camara_principal_px_ancho'] = camara_principal.apply(lambda x: x[1] if x else None)
    df_transform['camara_principal_px_alto'] = camara_principal.apply(lambda x: x[2] if x else None)

    # Cámara frontal
    camara_frontal = df['Resolución cámara frontal'].apply(extraer_camara_resolucion)
    df_transform['camara_frontal_px_ancho'] = camara_frontal.apply(lambda x: x[1] if x else None)
    df_transform['camara_frontal_px_alto'] = camara_frontal.apply(lambda x: x[2] if x else None)

    # ----- BATERÍA -----
    df_transform['bateria_capacidad_mah'] = df['Capacidad batería'].apply(extraer_bateria_mah)

    # ----- CARGA RÁPIDA -----
    df_transform['carga_rapida_watts'] = df['Cargador, watts'].apply(extraer_carga_rapida_watts)

    # ----- ESPECIFICACIONES (campos de texto completo) -----
    df_transform['otros_nombres'] = df['Otros nombres del modelo']
    df_transform['chipset'] = df['Chipset'].apply(limpiar_campo_especificaciones)
    df_transform['cpu'] = df['CPU'].apply(limpiar_campo_especificaciones)
    df_transform['gpu'] = df['GPU tarjeta gráfica'].apply(limpiar_campo_especificaciones)

    # Convertir strings a tipo string explícito
    columnas_string = [
        'url', 'nombre', 'modelo', 'imagen_url',
        'codigo', 'proteccion_agua_descripcion',
        'tipo_pantalla_nombre', 'proteccion_pantalla_nombre',
        'so_nombre', 'otros_nombres', 'chipset', 'cpu', 'gpu'
    ]
    for col in columnas_string:
        df_transform[col] = df_transform[col].astype('string')

    # Convertir fecha_lanzamiento a datetime (permite None/NaT)
    df_transform['fecha_lanzamiento'] = pd.to_datetime(df_transform['fecha_lanzamiento'], errors='coerce')

    # Convertir campos numéricos a tipos Int64 (permite NaN)
    columnas_int = [
        'resolucion_ancho', 'resolucion_alto',
        'tasa_refresco_hz', 'benchmark_antutu', 'ram_gb',
        'almacenamiento_gb',  # Almacenamiento es entero (64, 128, 256, 512, 1000)
        'camara_principal_px_ancho', 'camara_principal_px_alto',
        'camara_frontal_px_ancho', 'camara_frontal_px_alto',
        'bateria_capacidad_mah'
    ]
    for col in columnas_int:
        df_transform[col] = df_transform[col].astype('Int64')

    # Convertir benchmark_geekbench a Float64 (permite NaN)
    df_transform['benchmark_geekbench'] = df_transform['benchmark_geekbench'].astype('Float64')

    # Convertir campos float a Float64 (permite NaN)
    columnas_float = ['pantalla_pulgadas', 'so_version', 'carga_rapida_watts']
    for col in columnas_float:
        df_transform[col] = df_transform[col].astype('Float64')

    # Convertir booleanos a tipo boolean explícito
    columnas_bool = ['tiene_2g', 'tiene_3g', 'tiene_4g', 'tiene_5g']
    for col in columnas_bool:
        df_transform[col] = df_transform[col].astype('boolean')

    # PASO 3: Resumen final
    print("\n" + "="*70)
    print("TRANSFORMACIÓN COMPLETADA")
    print("="*70)
    print(f"✅ Registros finales: {len(df_transform)}")
    print(f"✅ Columnas generadas: {len(df_transform.columns)}")
    
    return df_transform
