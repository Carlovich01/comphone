"""
Scraper de precios de celulares desde Cetrogar.com.ar

Este script:
1. Lee los celulares de la base de datos
2. Busca cada celular en Cetrogar.com.ar
3. Extrae precios, imágenes y URLs de productos que coincidan
4. Guarda los resultados en la base de datos
"""
import requests
from bs4 import BeautifulSoup
import re
import asyncio
from typing import Optional, List, Dict, Any
from urllib.parse import quote_plus
from scraper_base import ScraperBase

# URLs base
BASE_URL = "https://www.cetrogar.com.ar"
SEARCH_URL = "https://www.cetrogar.com.ar/catalogsearch/result/?q="


class ScraperCetrogar(ScraperBase):
    """
    Scraper específico para Cetrogar.com.ar
    """

    def __init__(self):
        super().__init__(
            tienda_nombre="Cetrogar",
            log_filename="scraper_cetrogar.log"
        )

    def build_search_query(self, celular: Dict[str, Any]) -> str:
        """
        Construye la query de búsqueda a partir de los datos del celular.

        Args:
            celular: Diccionario con datos del celular (nombre)

        Returns:
            String de búsqueda URL-encoded
        """
        # Solo usar el nombre del celular
        nombre = celular.get('nombre', '')
        search_query = quote_plus(nombre)
        return f"{SEARCH_URL}{search_query}"

    def scrape_product_specs(
        self, session: requests.Session, product_url: str
    ) -> Optional[Dict[str, Any]]:
        """
        Scrapea las especificaciones de la página del producto en Cetrogar.

        Extrae:
        - Memoria interna (almacenamiento)
        - Memoria RAM
        - Conectividad (4G/5G)

        Args:
            session: Sesión HTTP
            product_url: URL de la página del producto

        Returns:
            Dict con specs o None si no se pudo scrapear
        """
        html = self.fetch_page(session, product_url)

        if not html:
            return None

        soup = BeautifulSoup(html, "lxml")

        specs = {"almacenamiento_gb": None, "ram_gb": None, "conectividad": None}

        try:
            # Buscar el contenedor de especificaciones destacadas
            destacadas = soup.find("div", id="highlight-v2")

            if not destacadas:
                self.logger.warning("    ⚠️ No se encontró contenedor de especificaciones")
                return None

            # Buscar todos los items destacados
            items = destacadas.find_all("div", class_="destacada-item")

            for item in items:
                try:
                    label_elem = item.find("div", class_="label")
                    value_elem = item.find("div", class_="value")

                    if not label_elem or not value_elem:
                        continue

                    label = label_elem.get_text(strip=True)
                    value = value_elem.get_text(strip=True)

                    # Extraer almacenamiento
                    if label == "Memoria interna":
                        # Extraer número: "64GB" -> 64, "1TB" -> 1000
                        match_tb = re.search(r"(\d+)\s*TB", value, re.IGNORECASE)
                        match_gb = re.search(r"(\d+)\s*GB", value, re.IGNORECASE)

                        if match_tb:
                            specs["almacenamiento_gb"] = int(match_tb.group(1)) * 1000
                        elif match_gb:
                            specs["almacenamiento_gb"] = int(match_gb.group(1))

                    # Extraer RAM
                    elif label == "Memoria RAM":
                        match = re.search(r"(\d+)\s*GB", value, re.IGNORECASE)
                        if match:
                            specs["ram_gb"] = int(match.group(1))

                    # Extraer conectividad
                    elif label == "Conectividad":
                        value_norm = self.normalize_text(value)
                        if "5g" in value_norm:
                            specs["conectividad"] = "5G"
                        elif "4g" in value_norm:
                            specs["conectividad"] = "4G"
                        elif "3g" in value_norm:
                            specs["conectividad"] = "3G"

                except Exception as e:
                    self.logger.warning(f"    ⚠️ Error al procesar spec item: {e}")
                    continue

            self.logger.info(
                f"    📊 Specs extraídas: RAM={specs['ram_gb']}GB, Storage={specs['almacenamiento_gb']}GB, Conectividad={specs['conectividad']}"
            )
            return specs

        except Exception as e:
            self.logger.error(f"    ⛔ Error al extraer especificaciones: {e}")
            return None

    def extract_products_from_search(
        self, html_content: Optional[str], celular: Dict[str, Any], session: requests.Session
    ) -> List[Dict[str, Any]]:
        """
        Extrae los productos de los resultados de búsqueda en Cetrogar.

        Args:
            html_content: HTML de la página de resultados
            celular: Datos del celular a buscar (incluye variantes con IDs)
            session: Sesión HTTP para hacer requests a páginas de productos

        Returns:
            Lista de productos encontrados con: variante_id, nombre, precio, imagen, url
        """
        if not html_content:
            return []

        soup = BeautifulSoup(html_content, "lxml")
        products = []

        try:
            # Buscar el contenedor de productos
            products_container = soup.select_one(
                "div.products.wrapper.products-grid ol.products.items"
            )

            if not products_container:
                self.logger.warning("⚠️ No se encontró contenedor de productos")
                return []

            # Buscar todos los items de productos
            product_items = products_container.find_all("li", class_="product-item")

            self.logger.info(
                f"📦 Encontrados {len(product_items)} productos en la página de búsqueda"
            )

            for item in product_items:
                try:
                    # Extraer enlace del producto
                    link_element = item.find("a", class_="product-item-info")
                    if not link_element or not link_element.get("href"):
                        continue

                    product_url = link_element["href"]

                    # Extraer nombre del producto
                    name_element = item.find("div", class_="name-container")
                    if not name_element:
                        continue

                    product_name = name_element.get_text(strip=True)

                    # PASO 1: Verificar si el NOMBRE coincide
                    if not self.match_product_name(product_name, celular):
                        self.logger.info(
                            f"  ⏭️ Producto descartado (nombre no coincide): {product_name}"
                        )
                        continue

                    self.logger.info(f"  📄 Producto con nombre coincidente: {product_name}")
                    self.logger.info(f"  🔗 Navegando a página del producto...")

                    # PASO 2: Ir a la página del producto y scrapear specs
                    product_specs = self.scrape_product_specs(session, product_url)

                    if not product_specs:
                        self.logger.warning(f"  ⚠️ No se pudieron extraer especificaciones")
                        continue

                    # PASO 3: Comparar specs con TODAS las variantes del celular
                    variante_id = self.compare_specs_with_variantes(
                        product_specs, celular.get("variantes", [])
                    )

                    if not variante_id:
                        self.logger.info(
                            f"  ⛔ Producto descartado (no coincide con ninguna variante)"
                        )
                        continue

                    self.logger.info(
                        f"  ✅ Producto válido encontrado (coincide con variante ID={variante_id})!"
                    )

                    # Extraer imagen
                    img_element = item.select_one(
                        "div.images-container img.product-image-photo"
                    )
                    image_url = img_element.get("src") if img_element else None

                    # Extraer precio
                    price_element = item.find(
                        "span", class_="price-wrapper price-including-tax"
                    )
                    price_text = None
                    price_value = None

                    if price_element:
                        # Buscar el span con clase "price" dentro del price-wrapper
                        price_span = price_element.find("span", class_="price")
                        if price_span:
                            price_text = price_span.get_text(strip=True)
                            # Extraer valor numérico
                            # Formato: "$699.999" -> 699999
                            price_match = re.sub(r"[^\d]", "", price_text)
                            if price_match:
                                price_value = float(price_match)

                    products.append(
                        {
                            "variante_id": variante_id,
                            "nombre_producto": product_name,
                            "precio_texto": price_text,
                            "precio": price_value,
                            "url_producto": product_url,
                            "imagen_url": image_url,
                            "nombre_tienda": None,  # Cetrogar no tiene subtiendas
                        }
                    )
                except Exception as e:
                    self.logger.warning(f"  ⚠️ Error al procesar producto: {e}")
                    continue

            self.logger.info(f"✅ Productos coincidentes (nombre + specs): {len(products)}")

        except Exception as e:
            self.logger.error(f"⛔ Error al extraer productos: {e}")

        return products


async def main() -> None:
    """
    Función principal - Pipeline completo de scraping de precios
    """
    scraper = ScraperCetrogar()
    await scraper.run()


if __name__ == "__main__":
    asyncio.run(main())
