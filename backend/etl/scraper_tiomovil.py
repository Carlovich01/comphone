import requests
from bs4 import BeautifulSoup
import json
import time
import logging
from urllib3.util.retry import Retry
from requests.adapters import HTTPAdapter
from urllib.parse import urljoin
import random
import re
from typing import Optional, List, Dict, Any

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("scraper_tiomovil.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)

# URLs base
BASE_URL = "https://www.tiomovil.com"
MOVILES_URL = "https://www.tiomovil.com/especificaciones/?equipo=1"

def create_session() -> requests.Session:
    """
    Crea una sesión HTTP robusta con reintentos automáticos.
    Siguiendo las buenas prácticas
    """
    session = requests.Session()

    # Estrategia de reintentos
    retry_strategy = Retry(
        total=5,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["HEAD", "GET", "OPTIONS"],
        backoff_factor=2,
    )

    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("http://", adapter)
    session.mount("https://", adapter)

    # User-Agent descriptivo (buena práctica ética)
    session.headers.update(
        {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 - Scraper Académico",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "es-ES,es;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
        }
    )

    return session


def fetch_page(session: requests.Session, url: str, retries: int = 3) -> Optional[str]:
    """
    Descarga el contenido HTML con manejo de errores robusto.
    """
    for attempt in range(retries):
        try:
            logger.info(f"✅Solicitando: {url} (intento {attempt + 1}/{retries})")
            response = session.get(url, timeout=(5, 15))
            response.raise_for_status()
            response.encoding = "utf-8"

            # Respetar rate limits - esperar entre 5-10 segundos
            time.sleep(random.uniform(5.0, 10.0))

            return response.text

        except requests.exceptions.RequestException as e:
            logger.warning(f"⚠️Error en intento {attempt + 1}: {e}")
            if attempt < retries - 1:
                wait_time = (attempt + 1) * 2
                logger.info(f"⏳Esperando {wait_time}s antes de reintentar...")
                time.sleep(wait_time)
            else:
                logger.error(f"⛔Error definitivo al descargar {url}: {e}")
                return None


def extract_phone_links(html_content: Optional[str]) -> List[Dict[str, str]]:
    """
    Extrae los enlaces a las páginas de especificaciones de cada celular.
    Busca elementos con clase 'itemp' y extrae todos los modelos del <select>.
    """
    if not html_content:
        return []

    soup = BeautifulSoup(html_content, "lxml")
    phones = []

    # Buscar todos los elementos de celulares
    phone_items = soup.select("div.itemp")

    for item in phone_items:
        try:
            # Obtener el nombre base del celular
            link_element = item.find("a", href=True)
            if not link_element:
                continue

            base_phone_name = link_element.get_text(strip=True)

            # Buscar el elemento <select> con los modelos
            select_element = item.find("select", class_="pfound")

            if select_element:
                # Extraer todas las opciones del select
                options = select_element.find_all("option")
                models_found = False

                for option in options:
                    # Obtener el atributo value (URL del modelo)
                    model_url = option.get("value")

                    # Filtrar opciones sin value o que sean "Ver todos..."
                    if model_url and "/modelos/" not in model_url:
                        # Obtener el nombre del modelo (texto de la opción)
                        model_variant = option.get_text(strip=True)

                        # Construir nombre completo: nombre base + variante
                        # phone_name = f"{base_phone_name} {model_variant}"

                        # Construir URL completa
                        phone_url = urljoin(BASE_URL, model_url)

                        phones.append({"nombre": base_phone_name, "modelo": model_variant, "url": phone_url})
                        logger.info(f"Modelo encontrado: {model_variant}")
                        models_found = True

                # Si no se encontraron modelos en el select, usar el enlace principal
                if not models_found:
                    phone_url = urljoin(BASE_URL, link_element["href"])
                    phones.append({"nombre": base_phone_name, "url": phone_url})
                    logger.info(f"Celular encontrado (sin modelos): {base_phone_name}")
            else:
                # Si no hay select, usar el enlace principal
                phone_url = urljoin(BASE_URL, link_element["href"])
                phones.append({"nombre": base_phone_name, "url": phone_url})
                logger.info(f"Celular encontrado (sin select): {base_phone_name}")

        except Exception as e:
            logger.warning(f"⚠️Error al extraer enlace de celular: {e}")
            continue

    return phones

def get_total_pages(html_content: Optional[str]) -> int:
    """
    Obtiene el número total de páginas disponibles.
    """
    if not html_content:
        return 1

    soup = BeautifulSoup(html_content, "lxml")

    try:
        # Buscar el elemento de paginación usando selector CSS específico
        page_info_element = soup.select_one("div.paginacao > span")

        if page_info_element:
            page_info = page_info_element.get_text(strip=True)
            # Extraer el número total de páginas
            # Formato: "Mostrando X móviles en la página Y de Z"

            match = re.search(r"página\s+\d+\s+de\s+(\d+)", page_info, re.IGNORECASE)
            if match:
                total = int(match.group(1))
                logger.info(f"✅Total de páginas detectado: {total}")
                return total

        # Si no se encuentra, asumir 52
        logger.info("⚠️No se pudo detectar total de páginas, asumiendo 52")
        return 52

    except Exception as e:
        logger.warning(f"⚠️Error al detectar total de páginas: {e}")
        return 52


def scrape_all_phones(session: requests.Session, max_pages: Optional[int] = None) -> List[Dict[str, str]]:
    """
    Función principal que navega todas las páginas y extrae los celulares.
    """
    all_phones = []

    # Obtener la primera página para determinar el total de páginas
    logger.info("✅Obteniendo página inicial para determinar total de páginas...")
    first_page = fetch_page(session, MOVILES_URL)

    if not first_page:
        logger.error("⛔No se pudo cargar la página inicial")
        return []

    total_pages = get_total_pages(first_page)

    if max_pages:
        total_pages = min(total_pages, max_pages)

    logger.info(f"✅Se navegarán {total_pages} páginas")

    # Navegar por todas las páginas
    for page_num in range(1, total_pages + 1):
        # Construir URL de la página según el patrón de TíoMóvil
        if page_num == 1:
            page_url = MOVILES_URL
        else:
            page_url = (
                f"{MOVILES_URL}&z={page_num}"
            )

        logger.info(f"✅Procesando página {page_num}/{total_pages}")

        # Descargar la página
        html = fetch_page(session, page_url)

        if not html:
            logger.error(f"⛔Error al cargar página {page_num}, continuando...")
            continue

        # Extraer enlaces de celulares
        phones = extract_phone_links(html)
        logger.info(f"✅Encontrados {len(phones)} celulares en página {page_num}")

        all_phones.extend(phones)

    logger.info(f"✅Total de celulares encontrados: {len(all_phones)}")

    return all_phones

def scrape_phone_details(session: requests.Session, phone: Dict[str, str]) -> Optional[Dict[str, Any]]:
    """
    Descarga y extrae las especificaciones de un celular específico.
    Extrae todas las especificaciones sin filtrar - el filtrado se hace en limpieza_datos.py
    """
    html = fetch_page(session, phone["url"])

    if not html:
        return None

    soup = BeautifulSoup(html, "lxml")

    try:
        # Buscar la tabla de especificaciones
        specs_table = soup.find("table", {"id": "tb_specs"})

        if not specs_table:
            logger.warning(f"No se encontró tabla de especificaciones en {phone['url']}")
            return None

        # Inicializar diccionario con información básica
        phone_details = {"URL": phone["url"], "Nombre del Celular": phone["nombre"]}
        if phone.get("modelo"):
            phone_details["Modelo_Celular"] = phone["modelo"]

        # Extraer la URL de la imagen del celular
        try:
            img_element = soup.select_one("div.compvs_disp > a > img")
            if img_element and img_element.get("src"):
                phone_details["Imagen"] = img_element["src"]
            else:
                logger.info("⚠️No se encontró imagen del celular")
        except Exception as e:
            logger.info(f"⚠️Error al extraer imagen: {e}")

        # Extraer TODAS las especificaciones (sin filtrar)
        rows = specs_table.find_all("tr")
        for row in rows:
            try:
                cells = row.find_all(["td"])
                if len(cells) >= 2:
                    category = cells[0].get_text(separator="|", strip=True)
                    value = cells[1].get_text(separator="|", strip=True)
                    if category and value:
                        phone_details[category] = value
            except Exception as e:
                logger.info(f"⚠️Error al procesar fila: {e}")
                continue

        logger.info(f"✅Extraídas {len(phone_details)} especificaciones")
        return phone_details

    except Exception as e:
        logger.error(f"⚠️Error al extraer especificaciones de {phone['url']}: {e}")
        return None


def save_to_json(phones_data: List[Dict[str, Any]], filename: str = "celulares_tiomovil.json") -> None:
    """
    Guarda todos los datos en un archivo JSON.
    Cada objeto representa un celular con todas sus especificaciones.
    """
    if not phones_data:
        logger.warning("No hay datos para guardar")
        return

    try:
        # Escribir JSON
        with open(filename, "w", encoding="utf-8") as jsonfile:
            json.dump(phones_data, jsonfile, ensure_ascii=False, indent=2)

        logger.info(f"✅Datos guardados exitosamente en '{filename}'")

    except Exception as e:
        logger.error(f"⚠️Error al guardar JSON: {e}")


def main() -> None:
    """
    Función principal - Pipeline completo de scraping
    """
    # Crear sesión HTTP
    session = create_session()
    logger.info("✅Sesion HTTP creada con reintentos y User-Agent")

    # OPCIÓN 1: Scraping completo (52 páginas)
    # logger.info("[!] Scraping completo")
    # phones = scrape_all_phones(session)

    # OPCIÓN 2: Scraping de prueba 
    logger.info("✅Scraping de prueba")
    phones = scrape_all_phones(session, max_pages=3)

    if not phones:
        logger.error("⚠️No se encontraron celulares, terminando proceso.")
        return

    # Extraer especificaciones de cada celular
    logger.info("✅EXTRAYENDO ESPECIFICACIONES DETALLADAS")
    logger.info("ℹ️  El filtrado por región y características se hará en limpieza_datos.py")
    phones_with_specs = []
    total_phones = len(phones)

    for idx, phone in enumerate(phones, 1):
        logger.info(f"✅Procesando celular {idx}/{total_phones}: {phone['nombre']} - {phone.get('modelo', 'N/A')}")

        specs = scrape_phone_details(session, phone)

        if specs:
            phones_with_specs.append(specs)
        else:
            logger.warning(f"⚠️ No se pudieron extraer especificaciones")

    # Guardar resultados
    save_to_json(phones_with_specs)

    # Resumen final
    logger.info(f"✅SCRAPING COMPLETADO")
    logger.info(f"Archivo generado: celulares_tiomovil.json")
    logger.info(f"Log guardado en: scraper_tiomovil.log")
    logger.info(f"✅Estadisticas:")
    logger.info(f"- Celulares procesados: {total_phones}")
    logger.info(f"- Celulares extraídos: {len(phones_with_specs)}")
    logger.info(f"- Tasa de extracción: {len(phones_with_specs)/total_phones*100:.1f}%")


if __name__ == "__main__":
    main()
