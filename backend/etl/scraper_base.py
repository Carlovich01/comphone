"""
Clase base para scrapers de precios de celulares.

Contiene funcionalidad común reutilizable por todos los scrapers:
- Gestión de sesiones HTTP con reintentos
- Normalización de texto
- Comparación de especificaciones
- Operaciones de base de datos
"""
import requests
from bs4 import BeautifulSoup
import logging
from urllib3.util.retry import Retry
from requests.adapters import HTTPAdapter
import time
import random
import re
from typing import Optional, List, Dict, Any
from abc import ABC, abstractmethod
from database import db


class ScraperBase(ABC):
    """
    Clase base abstracta para scrapers de tiendas online.

    Proporciona funcionalidad común y define la estructura que deben
    seguir los scrapers específicos de cada tienda.
    """

    def __init__(self, tienda_nombre: str, log_filename: str):
        """
        Inicializa el scraper base.

        Args:
            tienda_nombre: Nombre de la tienda (ej: "Cetrogar", "MercadoLibre")
            log_filename: Nombre del archivo de log
        """
        self.tienda_nombre = tienda_nombre
        self.log_filename = log_filename

        # Configurar logging
        self.logger = logging.getLogger(f"{__name__}.{tienda_nombre}")
        self.logger.setLevel(logging.INFO)

        # Evitar duplicación de handlers
        if not self.logger.handlers:
            formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")

            # Handler para archivo
            file_handler = logging.FileHandler(log_filename, encoding="utf-8")
            file_handler.setFormatter(formatter)
            self.logger.addHandler(file_handler)

            # Handler para consola
            console_handler = logging.StreamHandler()
            console_handler.setFormatter(formatter)
            self.logger.addHandler(console_handler)

    def create_session(self) -> requests.Session:
        """
        Crea una sesión HTTP robusta con reintentos automáticos.

        Returns:
            Sesión HTTP configurada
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

        # User-Agent descriptivo
        session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 - Scraper Académico",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "es-AR,es;q=0.9",
                "Accept-Encoding": "gzip, deflate, br",
                "Connection": "keep-alive",
            }
        )

        return session

    def fetch_page(self, session: requests.Session, url: str, retries: int = 3) -> Optional[str]:
        """
        Descarga el contenido HTML con manejo de errores robusto.

        Args:
            session: Sesión HTTP
            url: URL a descargar
            retries: Número de reintentos

        Returns:
            Contenido HTML o None si falla
        """
        for attempt in range(retries):
            try:
                self.logger.info(f"✅ Solicitando: {url} (intento {attempt + 1}/{retries})")
                response = session.get(url, timeout=(10, 30))
                response.raise_for_status()
                response.encoding = "utf-8"

                # Respetar rate limits - esperar entre 5-10 segundos
                time.sleep(random.uniform(5.0, 10.0))

                return response.text

            except requests.exceptions.RequestException as e:
                self.logger.warning(f"⚠️ Error en intento {attempt + 1}: {e}")
                if attempt < retries - 1:
                    wait_time = (attempt + 1) * 3
                    self.logger.info(f"⏳ Esperando {wait_time}s antes de reintentar...")
                    time.sleep(wait_time)
                else:
                    self.logger.error(f"⛔ Error definitivo al descargar {url}: {e}")
                    return None

    @staticmethod
    def normalize_text(text: str) -> str:
        """
        Normaliza texto para comparación:
        - Lowercase
        - Sin acentos
        - Preserva el símbolo "+" (importante para modelos como "S25+", "S24+")
        - Sin otros caracteres especiales
        - Sin espacios múltiples

        Args:
            text: Texto a normalizar

        Returns:
            Texto normalizado
        """
        if not text:
            return ""

        # Lowercase
        text = text.lower()

        # Remover acentos
        replacements = {
            "á": "a",
            "é": "e",
            "í": "i",
            "ó": "o",
            "ú": "u",
        }
        for old, new in replacements.items():
            text = text.replace(old, new)

        # Remover caracteres especiales excepto espacios, números y el símbolo "+"
        # Preservamos el "+" porque algunos modelos lo usan en su nombre (ej: Galaxy S25+)
        text = re.sub(r"[^a-z0-9\s+]", " ", text)

        # Normalizar espacios (pero no tocar el +)
        text = re.sub(r"\s+", " ", text).strip()

        return text

    def match_product_name(self, product_name: str, celular: Dict[str, Any]) -> bool:
        """
        Verifica si el nombre del producto coincide EXACTAMENTE con el celular buscado.

        Implementa matching exacto para evitar falsos positivos:
        - "iPhone 16" NO coincide con "iPhone 16 Plus" o "iPhone 16 Pro"
        - "Galaxy A05" NO coincide con "Galaxy A05s"
        - "Pixel 9" NO coincide con "Pixel 9 Pro"

        Args:
            product_name: Nombre del producto en la tienda
            celular: Datos del celular de la BD

        Returns:
            True si el nombre coincide exactamente, False en caso contrario
        """
        product_normalized = self.normalize_text(product_name)
        nombre_norm = self.normalize_text(celular.get("nombre", ""))

        if not nombre_norm:
            return False

        # Verificar que el nombre base esté en el producto
        if nombre_norm not in product_normalized:
            return False

        # Tokenizar ambos nombres (dividir en palabras)
        celular_tokens = set(nombre_norm.split())
        product_tokens = set(product_normalized.split())

        # Lista de sufijos/variantes de modelos que indican versiones diferentes
        # Solo palabras completas que aparecen DESPUÉS del nombre base
        model_variants = {
            "plus", "pro", "ultra", "max", "lite", "mini", "edge",
            "fold", "flip", "xl", "fe", "prime", "air",
            "slim", "young", "core", "go", "se", "note"
        }

        # Lista de palabras que son especificaciones técnicas aceptables
        # Estas pueden aparecer después del nombre base sin indicar un modelo diferente
        tech_specs = {
            "5g", "4g", "3g", "lte", "dual", "sim", "gb", "ram",
            "unlocked", "liberado", "desbloqueado", "libre"
        }

        # Obtener todas las palabras del celular y del producto
        celular_words = nombre_norm.split()
        product_words = product_normalized.split()

        # Verificar si todas las palabras del celular están en el producto EN ORDEN
        # También verificar que no haya palabras de modelo significativas entre ellas
        try:
            product_index = 0
            last_match_index = -1

            for celular_word in celular_words:
                # Buscar la palabra en el producto a partir de la posición actual
                found = False
                for i in range(product_index, len(product_words)):
                    if product_words[i] == celular_word:
                        # Verificar si hay palabras de modelo ENTRE la última coincidencia y esta
                        if last_match_index >= 0:
                            words_between = product_words[last_match_index + 1:i]
                            # Filtrar palabras técnicas y números
                            significant_between = [
                                w for w in words_between
                                if w not in tech_specs and not w.isdigit() and len(w) > 1
                            ]
                            # Si hay palabras significativas entre medio, verificar si son variantes
                            model_words_between = [w for w in significant_between if w in model_variants]
                            if model_words_between:
                                self.logger.info(
                                    f"  ⏭️ Descartado: '{product_name}' tiene palabras de modelo {model_words_between} entre el nombre base '{celular.get('nombre', '')}'"
                                )
                                return False

                        last_match_index = i
                        product_index = i + 1
                        found = True
                        break

                if not found:
                    return False

            # Palabras que vienen DESPUÉS del nombre base del celular
            words_after_base = product_words[product_index:]

            # Filtrar palabras que no son especificaciones técnicas
            # Solo nos interesan palabras que podrían indicar un modelo diferente
            suspicious_words = [
                w for w in words_after_base
                if w not in tech_specs and not w.isdigit() and len(w) > 1
            ]

            # Verificar si hay variantes de modelo DESPUÉS del nombre base
            extra_variants = [w for w in suspicious_words if w in model_variants]

            if extra_variants:
                self.logger.info(
                    f"  ⏭️ Descartado: '{product_name}' tiene variantes de modelo {extra_variants} no presentes en '{celular.get('nombre', '')}'"
                )
                return False

            # Caso especial: verificar si hay un "+" suelto después del nombre base
            # Esto captura casos como "S25 +" donde el + está separado
            if "+" in words_after_base:
                # Verificar si el celular base también tiene "+" en su nombre
                if "+" not in nombre_norm:
                    self.logger.info(
                        f"  ⏭️ Descartado: '{product_name}' tiene '+' pero '{celular.get('nombre', '')}' no"
                    )
                    return False

            # Caso especial: verificar palabras que contienen "+" pegado (ej: "s25+" vs "s25")
            # Si alguna palabra del producto contiene "+", el celular debe tener una palabra equivalente con "+"
            for product_word in product_words:
                if "+" in product_word:
                    # Verificar si el celular tiene una palabra equivalente con "+"
                    base_without_plus = product_word.replace("+", "")
                    # Buscar si el celular tiene esta palabra sin el "+" (lo cual sería incorrecto)
                    if base_without_plus in celular_words and product_word not in celular_words:
                        self.logger.info(
                            f"  ⏭️ Descartado: '{product_name}' tiene '{product_word}' pero '{celular.get('nombre', '')}' solo tiene '{base_without_plus}'"
                        )
                        return False

            # Caso especial: verificar sufijos alfanuméricos (ej: "A05s" vs "A05", "14C" vs "14")
            # Verificar si alguna palabra del producto tiene el patrón: número + letra extra
            if celular_words:
                for celular_word in celular_words:
                    # Buscar palabras que sean alfanuméricas (ej: "14c", "a05")
                    if not celular_word.isdigit() and not celular_word.isalpha():
                        # Es alfanumérica, verificar si en el producto hay una versión extendida
                        for product_word in product_words:
                            # Si el producto tiene una palabra que empieza igual pero es más larga
                            # y la parte extra es alfabética (no especificaciones)
                            if (product_word.startswith(celular_word) and
                                len(product_word) > len(celular_word)):
                                extra_chars = product_word[len(celular_word):]
                                # Si los caracteres extra son letras (no números), es otra variante
                                if extra_chars.isalpha() and extra_chars not in tech_specs:
                                    self.logger.info(
                                        f"  ⏭️ Descartado: '{product_name}' tiene código '{product_word}' vs '{celular_word}' en '{celular.get('nombre', '')}'"
                                    )
                                    return False

        except (ValueError, IndexError) as e:
            self.logger.warning(f"  ⚠️ Error al comparar nombres: {e}")
            return False

        # Verificación adicional: todas las palabras del celular deben estar en el producto
        if not celular_tokens.issubset(product_tokens):
            return False

        self.logger.info(f"  ✅ Match exacto encontrado: {nombre_norm}")
        return True

    def compare_specs_with_variantes(
        self, product_specs: Dict[str, Any], variantes: List[Dict[str, Any]]
    ) -> Optional[int]:
        """
        Compara las especificaciones del producto con TODAS las variantes del celular.

        Args:
            product_specs: Specs extraídas del producto (ram_gb, almacenamiento_gb, conectividad)
            variantes: Lista de variantes del celular con sus specs y IDs

        Returns:
            variante_id si alguna variante coincide, None en caso contrario
        """
        if not variantes:
            self.logger.info(f"    ⚠️ Celular sin variantes en BD, producto descartado")
            return None

        for idx, variante in enumerate(variantes, 1):
            match = True
            reasons = []

            # 1. Comparar RAM
            ram_bd = variante.get("ram_gb")
            ram_producto = product_specs.get("ram_gb")
            if ram_bd and ram_producto:
                if int(ram_bd) != int(ram_producto):
                    match = False
                    reasons.append(f"RAM: BD={ram_bd}GB ≠ Producto={ram_producto}GB")

            # 2. Comparar almacenamiento
            storage_bd = variante.get("almacenamiento_gb")
            storage_producto = product_specs.get("almacenamiento_gb")
            if storage_bd and storage_producto:
                if int(storage_bd) != int(storage_producto):
                    match = False
                    reasons.append(
                        f"Storage: BD={storage_bd}GB ≠ Producto={storage_producto}GB"
                    )

            # 3. Comparar 5G
            tiene_5g_bd = variante.get("tiene_5g")
            conectividad_producto = product_specs.get("conectividad")
            if tiene_5g_bd and conectividad_producto:
                if conectividad_producto != "5G":
                    match = False
                    reasons.append(
                        f"5G: BD requiere 5G, Producto tiene {conectividad_producto}"
                    )

            if match:
                variante_id = variante.get("id")
                self.logger.info(
                    f"    ✅ Coincide con variante {idx} (ID={variante_id}): RAM={ram_bd}GB, Storage={storage_bd}GB, 5G={tiene_5g_bd}"
                )
                return variante_id
            else:
                self.logger.info(f"    ⏭️ Variante {idx} no coincide: {', '.join(reasons)}")

        self.logger.info(
            f"    ⛔ Ninguna de las {len(variantes)} variantes coincide con el producto"
        )
        return None

    async def get_celulares_from_db(self) -> List[Dict[str, Any]]:
        """
        Obtiene todos los celulares con sus variantes desde la base de datos.

        Returns:
            Lista de diccionarios con: {celular_id, nombre, variantes: [{id, ram_gb, almacenamiento_gb, tiene_5g}]}
        """
        query = """
            SELECT
                c.id as celular_id,
                c.nombre,
                c.imagen_url,
                v.id as variante_id,
                v.ram_gb,
                v.almacenamiento_gb,
                v.tiene_5g
            FROM celulares c
            LEFT JOIN variantes v ON c.id = v.celular_id
        """

        try:
            results = await db.fetch_all(query=query)

            # Agrupar por celular base
            celulares_dict = {}
            for row in results:
                celular_id = row["celular_id"]

                if celular_id not in celulares_dict:
                    celulares_dict[celular_id] = {
                        "id": celular_id,
                        "nombre": row["nombre"],
                        "imagen_url": row["imagen_url"],
                        "variantes": [],
                    }

                # Agregar variante (solo si tiene datos y tiene ID)
                if row["variante_id"] is not None and (row["ram_gb"] is not None or row["almacenamiento_gb"] is not None):
                    celulares_dict[celular_id]["variantes"].append(
                        {
                            "id": row["variante_id"],
                            "ram_gb": row["ram_gb"],
                            "almacenamiento_gb": row["almacenamiento_gb"],
                            "tiene_5g": row["tiene_5g"],
                        }
                    )

            celulares = list(celulares_dict.values())

            total_variantes = sum(len(c["variantes"]) for c in celulares)
            self.logger.info(
                f"✅ Obtenidos {len(celulares)} celulares base con {total_variantes} variantes totales"
            )
            self.logger.info(f"   (Búsquedas reducidas: {total_variantes} → {len(celulares)})")

            return celulares
        except Exception as e:
            self.logger.error(f"⛔ Error al obtener celulares de BD: {e}")
            return []

    async def save_precio_to_db(self, producto: Dict[str, Any]) -> None:
        """
        Guarda un precio encontrado en la base de datos.

        Args:
            producto: Datos del producto encontrado (incluye variante_id)
        """
        query = """
            INSERT INTO precios (
                variante_id,
                tienda,
                nombre_tienda_vendedora,
                nombre_producto,
                precio,
                precio_texto,
                url_producto,
                imagen_url,
                fecha_scraping
            ) VALUES (
                :variante_id,
                :tienda,
                :nombre_tienda_vendedora,
                :nombre_producto,
                :precio,
                :precio_texto,
                :url_producto,
                :imagen_url,
                NOW()
            )
        """

        values = {
            "variante_id": producto["variante_id"],
            "tienda": self.tienda_nombre,
            "nombre_tienda_vendedora": producto.get("nombre_tienda"),
            "nombre_producto": producto["nombre_producto"],
            "precio": producto["precio"],
            "precio_texto": producto["precio_texto"],
            "url_producto": producto["url_producto"],
            "imagen_url": producto["imagen_url"],
        }

        try:
            await db.execute(query=query, values=values)
            tienda_info = f" - Vendedor: {producto.get('nombre_tienda')}" if producto.get('nombre_tienda') else ""
            self.logger.info(f"  💾 Precio guardado en BD (variante_id={producto['variante_id']}){tienda_info}")
        except Exception as e:
            self.logger.error(f"  ⛔ Error al guardar precio: {e}")

    async def scrape_prices_for_celular(
        self, session: requests.Session, celular: Dict[str, Any]
    ) -> int:
        """
        Busca y guarda precios para un celular BASE con sus variantes.

        Este método usa la estrategia template method pattern:
        - Llama a build_search_query() para obtener la URL (implementado por subclases)
        - Llama a extract_products_from_search() para procesar productos (implementado por subclases)
        - Guarda los precios usando save_precio_to_db() (método compartido)

        Args:
            session: Sesión HTTP
            celular: Dict con {id, nombre, variantes: [{id, ram_gb, almacenamiento_gb, tiene_5g}]}

        Returns:
            Número de precios encontrados
        """
        # Mostrar información del celular y sus variantes
        num_variantes = len(celular.get("variantes", []))
        self.logger.info(f"🔍 Buscando: {celular['nombre']}")
        self.logger.info(f"   Variantes en BD: {num_variantes}")

        # Construir URL de búsqueda (específico de cada tienda)
        search_url = self.build_search_query(celular)

        self.logger.info(f"   URL: {search_url}")

        # Descargar página de búsqueda
        html = self.fetch_page(session, search_url)

        if not html:
            self.logger.warning("⚠️ No se pudo descargar la página")
            return 0

        # Extraer productos (específico de cada tienda)
        productos = self.extract_products_from_search(html, celular, session)

        if not productos:
            self.logger.info("⛔ No se encontraron productos coincidentes")
            return 0

        # Guardar precios en BD
        for producto in productos:
            await self.save_precio_to_db(producto)

        return len(productos)

    # Métodos abstractos que deben implementar las clases hijas

    @abstractmethod
    def build_search_query(self, celular: Dict[str, Any]) -> str:
        """
        Construye la URL de búsqueda completa específica para la tienda.

        Args:
            celular: Datos del celular

        Returns:
            URL completa de búsqueda (ej: "https://tienda.com/search?q=celular")
        """
        pass

    @abstractmethod
    def scrape_product_specs(
        self, session: requests.Session, product_url: str
    ) -> Optional[Dict[str, Any]]:
        """
        Scrapea las especificaciones de la página del producto.

        Args:
            session: Sesión HTTP
            product_url: URL del producto

        Returns:
            Dict con specs o None
        """
        pass

    @abstractmethod
    def extract_products_from_search(
        self, html_content: Optional[str], celular: Dict[str, Any], session: requests.Session
    ) -> List[Dict[str, Any]]:
        """
        Extrae productos de la página de resultados de búsqueda.

        Args:
            html_content: HTML de la página de resultados
            celular: Datos del celular
            session: Sesión HTTP

        Returns:
            Lista de productos encontrados
        """
        pass

    async def run(self) -> None:
        """
        Función principal - Pipeline completo de scraping de precios.
        """
        self.logger.info("═" * 60)
        self.logger.info(f"SCRAPER DE PRECIOS - {self.tienda_nombre.upper()}")
        self.logger.info("═" * 60)

        # Conectar a la base de datos
        await db.connect()
        self.logger.info("✅ Conectado a la base de datos")

        try:
            # Crear sesión HTTP
            session = self.create_session()
            self.logger.info("✅ Sesión HTTP creada con reintentos")

            # Obtener celulares de la BD
            celulares = await self.get_celulares_from_db()

            if not celulares:
                self.logger.error("⛔ No se encontraron celulares en la BD")
                return

            # Estadísticas
            total_celulares = len(celulares)
            precios_encontrados = 0
            celulares_con_precio = 0

            # Procesar cada celular BASE
            total_variantes = sum(len(c.get("variantes", [])) for c in celulares)
            self.logger.info(
                f"📋 Procesando {total_celulares} celulares base ({total_variantes} variantes totales)"
            )
            self.logger.info("─" * 60)

            for idx, celular in enumerate(celulares, 1):
                self.logger.info(f"[{idx}/{total_celulares}] Procesando celular base...")

                precios = await self.scrape_prices_for_celular(session, celular)

                if precios > 0:
                    precios_encontrados += precios
                    celulares_con_precio += 1

                self.logger.info("─" * 60)

            # Resumen final
            self.logger.info("═" * 60)
            self.logger.info("✅ SCRAPING COMPLETADO")
            self.logger.info("═" * 60)
            self.logger.info(f"📊 Estadísticas:")
            self.logger.info(f"   - Celulares base procesados: {total_celulares}")
            self.logger.info(f"   - Variantes totales en BD: {total_variantes}")
            self.logger.info(f"   - Celulares con precio encontrado: {celulares_con_precio}")
            self.logger.info(f"   - Total de precios encontrados: {precios_encontrados}")
            if total_celulares > 0:
                self.logger.info(
                    f"   - Tasa de éxito: {celulares_con_precio/total_celulares*100:.1f}%"
                )
            self.logger.info(f"📁 Log guardado en: {self.log_filename}")
            self.logger.info("═" * 60)

        finally:
            # Desconectar de la BD
            await db.disconnect()
            self.logger.info("✅ Desconectado de la base de datos")
