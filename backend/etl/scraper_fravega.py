"""
Scraper de precios de celulares desde Fravega.

Estrategia solicitada:
- Buscar cada celular de la base de datos en fravega.com utilizando la URL de búsqueda con keyword.
- Extraer desde los resultados (sin necesidad de ingresar al detalle) el título, precio, imagen y enlace.
- A partir del título inferir RAM, almacenamiento (convertir TB -> GB) y si el equipo tiene conectividad 5G.
- Comparar esas especificaciones con las variantes del celular en la base de datos y, en caso de coincidir,
  registrar el precio encontrado.
"""

import asyncio
import re
from typing import Optional, List, Dict, Any
from urllib.parse import quote_plus, urljoin

from bs4 import BeautifulSoup

from scraper_base import ScraperBase

BASE_SEARCH_URL = "https://www.fravega.com/l/celulares/celulares-liberados/?keyword="


class ScraperFravega(ScraperBase):
    """
    Scraper específico para fravega.com que reutiliza la infraestructura común
    de `ScraperBase` y aplica la estrategia basada en los resultados de búsqueda.
    """

    def __init__(self) -> None:
        super().__init__(
            tienda_nombre="Fravega",
            log_filename="scraper_fravega.log",
        )

    # --------------------------------------------------------------------- #
    # Métodos abstractos implementados                                      #
    # --------------------------------------------------------------------- #

    def build_search_query(self, celular: Dict[str, Any]) -> str:
        """
        Construye la URL de búsqueda utilizando el nombre del celular.
        """
        nombre = celular.get("nombre", "")
        search_query = quote_plus(nombre.strip())
        return f"{BASE_SEARCH_URL}{search_query}"

    def scrape_product_specs(
        self, session, product_url: str
    ) -> Optional[Dict[str, Any]]:
        """
        Método de apoyo para intentar completar especificaciones faltantes
        desde la página del producto. En Fravega las especificaciones suelen
        repetirse en el propio título, por lo que este método actúa como
        respaldo cuando dicha información no puede obtenerse desde el listado.
        También extrae el nombre de la tienda vendedora.
        """
        html = self.fetch_page(session, product_url)
        if not html:
            return None

        soup = BeautifulSoup(html, "lxml")
        text_content = soup.get_text(" ", strip=True)

        specs = {
            "ram_gb": self._extract_ram_from_text(text_content),
            "almacenamiento_gb": self._extract_storage_from_text(text_content),
            "conectividad": self._extract_connectivity_from_text(text_content),
            "nombre_tienda": self._extract_store_name(soup),
        }

        if any(value is not None for value in specs.values()):
            self.logger.info(
                "    📄 Specs complementarias (detalle): RAM=%sGB, Storage=%sGB, Conectividad=%s, Tienda=%s",
                specs["ram_gb"],
                specs["almacenamiento_gb"],
                specs["conectividad"],
                specs["nombre_tienda"],
            )
            return specs

        return None

    def extract_products_from_search(
        self, html_content: Optional[str], celular: Dict[str, Any], session
    ) -> List[Dict[str, Any]]:
        """
        Parsea la página de resultados de búsqueda, filtra los productos cuyo
        nombre coincide con el celular buscado y compara sus especificaciones
        inferidas contra las variantes almacenadas.
        """
        if not html_content:
            return []

        soup = BeautifulSoup(html_content, "lxml")
        results_container = soup.find("ul", attrs={"data-test-id": "results-list"})

        if not results_container:
            self.logger.warning("⚠️ No se encontró la lista de resultados en Fravega")
            return []

        product_items = results_container.find_all("li", recursive=False)
        self.logger.info(
            "📦 Resultados encontrados en listado Fravega: %s", len(product_items)
        )

        productos_validos: List[Dict[str, Any]] = []

        for item in product_items:
            try:
                link_element = item.find("a", href=True)
                if not link_element:
                    continue

                product_url = urljoin("https://www.fravega.com", link_element["href"])

                title_container = item.select_one('[data-test-id="article-title"]')
                if not title_container:
                    continue
                title_element = title_container.find("span")
                if not title_element:
                    continue

                product_name = title_element.get_text(strip=True)

                if not self.match_product_name(product_name, celular):
                    self.logger.info("  ⏭️ Descartado por nombre: %s", product_name)
                    continue

                self.logger.info("  📄 Producto candidato: %s", product_name)

                specs = self._parse_specs_from_title(product_name)

                # Siempre ingresar a la página del producto para obtener specs adicionales y nombre de tienda
                extra_specs = self.scrape_product_specs(session, product_url)
                nombre_tienda = None

                if extra_specs:
                    # Capturar el nombre de la tienda
                    nombre_tienda = extra_specs.get("nombre_tienda")

                    # Completar especificaciones faltantes
                    for key in ("ram_gb", "almacenamiento_gb", "conectividad"):
                        if (
                            specs.get(key) is None
                            and extra_specs.get(key) is not None
                        ):
                            specs[key] = extra_specs[key]

                variante_id = self.compare_specs_with_variantes(
                    specs, celular.get("variantes", [])
                )
                if not variante_id:
                    continue

                price_text = None
                price_container = item.select_one('[data-test-id="product-price"]')
                if price_container:
                    for span in price_container.find_all("span"):
                        text = span.get_text(strip=True)
                        if text and "$" in text:
                            price_text = text
                    if not price_text:
                        text = price_container.get_text(" ", strip=True)
                        match = re.search(r"\$\s*\d[\d\.\s]*", text)
                        if match:
                            price_text = match.group(0).strip()

                price_value = self._price_text_to_float(price_text)

                image_url = None
                figure = item.find("figure")
                if figure:
                    for img in figure.find_all("img", src=True):
                        if img.get("data-test-id") == "cucarda":
                            continue
                        image_url = img.get("src")
                        if image_url:
                            break

                productos_validos.append(
                    {
                        "variante_id": variante_id,
                        "nombre_producto": product_name,
                        "precio_texto": price_text,
                        "precio": price_value,
                        "url_producto": product_url,
                        "imagen_url": image_url,
                        "nombre_tienda": nombre_tienda,
                    }
                )

            except Exception as error:
                self.logger.warning("  ⚠️ Error procesando producto: %s", error)
                continue

        self.logger.info(
            "✅ Productos coincidentes en Fravega: %s", len(productos_validos)
        )
        return productos_validos

    # --------------------------------------------------------------------- #
    # Helpers específicos                                                   #
    # --------------------------------------------------------------------- #

    def _parse_specs_from_title(self, title: str) -> Dict[str, Optional[Any]]:
        """
        A partir del título del producto, intenta extraer RAM, almacenamiento
        (en GB) y conectividad.
        """
        specs = {
            "ram_gb": self._extract_ram_from_text(title),
            "almacenamiento_gb": self._extract_storage_from_text(title),
            "conectividad": self._extract_connectivity_from_text(title),
        }
        self.logger.info(
            "    🔍 Specs por título: RAM=%sGB, Storage=%sGB, Conectividad=%s",
            specs["ram_gb"],
            specs["almacenamiento_gb"],
            specs["conectividad"],
        )
        return specs

    @staticmethod
    def _extract_ram_from_text(text: str) -> Optional[int]:
        match = re.search(
            r"(\d+(?:\.\d+)?)\s*(?:GB|G)\s*RAM", text, flags=re.IGNORECASE
        )
        if match:
            return ScraperFravega._to_int_gb(match.group(1))
        return None

    @staticmethod
    def _extract_storage_from_text(text: str) -> Optional[int]:
        values: List[int] = []

        for number in re.findall(r"(\d+(?:[\.,]\d+)?)\s*TB", text, flags=re.IGNORECASE):
            value = ScraperFravega._to_int_gb(number, multiplier=1000)
            if value is not None:
                values.append(value)

        for number in re.findall(r"(\d+(?:[\.,]\d+)?)\s*GB", text, flags=re.IGNORECASE):
            value = ScraperFravega._to_int_gb(number)
            if value is not None:
                values.append(value)

        if not values:
            return None

        return max(values)

    @staticmethod
    def _extract_connectivity_from_text(text: str) -> Optional[str]:
        normalized = text.lower()
        if "5g" in normalized:
            return "5G"
        if "4g" in normalized:
            return "4G"
        return None

    @staticmethod
    def _extract_store_name(soup: BeautifulSoup) -> Optional[str]:
        """
        Extrae el nombre de la tienda vendedora desde la página del producto.

        Utiliza múltiples estrategias robustas para encontrar el elemento:
        1. Buscar enlace con href que contenga '/l/?vendedor='
        2. Buscar dentro del contenedor 'product-info' (data-test-id)
        3. Buscar texto que contenga 'Vendido por'

        Returns:
            str: Nombre de la tienda o None si no se encuentra.
        """
        # Estrategia 1: Buscar por el patrón del href (más robusto)
        store_link = soup.find("a", href=lambda x: x and "/l/?vendedor=" in x)
        if store_link:
            store_name = store_link.get_text(strip=True)
            if store_name:
                return store_name
        # Estrategia 2: Buscar dentro del contenedor product-info
        product_info = soup.find("div", attrs={"data-test-id": "product-info"})
        if product_info:
            store_link = product_info.find("a", href=lambda x: x and "vendedor=" in x)
            if store_link:
                store_name = store_link.get_text(strip=True)
                if store_name:
                    return store_name

        # Estrategia 3: Buscar por texto "Vendido por"
        for p_tag in soup.find_all("p"):
            text = p_tag.get_text(strip=True)
            if "Vendido por" in text:
                # Buscar el enlace dentro del mismo párrafo
                link = p_tag.find("a", href=True)
                if link:
                    store_name = link.get_text(strip=True)
                    if store_name:
                        return store_name

        return None

    @staticmethod
    def _to_int_gb(number_str: str, multiplier: int = 1) -> Optional[int]:
        try:
            value = float(number_str.replace(",", "."))
            return int(round(value * multiplier))
        except ValueError:
            return None

    @staticmethod
    def _price_text_to_float(price_text: Optional[str]) -> Optional[float]:
        if not price_text:
            return None
        digits = re.sub(r"[^\d]", "", price_text)
        if not digits:
            return None
        try:
            return float(digits)
        except ValueError:
            return None


async def main() -> None:
    scraper = ScraperFravega()
    await scraper.run()


if __name__ == "__main__":
    asyncio.run(main())
