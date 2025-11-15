"""
Quality-Price Score Calculator

Calculates a score (1-10) based on phone specifications and price.
Higher score means better value for money.

Algorithm:
1. Normalize each specification to 0-100 scale
2. Apply weights to each component
3. Calculate weighted sum
4. Divide by normalized price
5. Scale to 1-10 range
"""
from typing import Optional


class ScoreCalculator:
    """Calculator for quality-price scores"""

    # Weights for each component (must sum to 1.0)
    WEIGHTS = {
        "ram": 0.20,
        "storage": 0.20,
        "battery": 0.15,
        "screen": 0.10,
        "camera": 0.15,
        "network": 0.10,
        "performance": 0.10,
    }

    # Reference values for normalization (upper bounds)
    REF_VALUES = {
        "ram_gb": 24,  # GB
        "storage_gb": 1024,  # GB
        "battery_mah": 7000,  # mAh
        "screen_inches": 7.0,  # inches
        "camera_mp": 200,  # MP (megapixels)
        "refresh_rate_hz": 165,  # Hz
        "benchmark": 2000000,  # AnTuTu score
        "price": 2000000,  # ARS
    }

    @staticmethod
    def normalize(value: float, max_value: float) -> float:
        """
        Normalize a value to 0-100 scale

        Args:
            value: Value to normalize
            max_value: Maximum reference value

        Returns:
            Normalized value (0-100)
        """
        if value is None or max_value == 0:
            return 0.0
        # Convert to float to handle Decimal types from database
        return min(100.0, (float(value) / float(max_value)) * 100)

    @classmethod
    def calculate_specs_score(
        cls,
        ram_gb: Optional[int] = None,
        almacenamiento_gb: Optional[int] = None,
        bateria_capacidad_mah: Optional[int] = None,
        pantalla_pulgadas: Optional[float] = None,
        tasa_refresco_hz: Optional[int] = None,
        camara_principal_px_alto: Optional[int] = None,
        camara_principal_px_ancho: Optional[int] = None,
        tiene_5g: bool = False,
        benchmark_antutu: Optional[int] = None,
    ) -> float:
        """
        Calculate specification score (0-100)

        Args:
            ram_gb: RAM in GB
            almacenamiento_gb: Storage in GB
            bateria_capacidad_mah: Battery capacity in mAh
            pantalla_pulgadas: Screen size in inches
            tasa_refresco_hz: Refresh rate in Hz
            camara_principal_px_alto: Main camera height in pixels
            camara_principal_px_ancho: Main camera width in pixels
            tiene_5g: Has 5G connectivity
            benchmark_antutu: AnTuTu benchmark score

        Returns:
            Weighted specs score (0-100)
        """
        # RAM score
        ram_score = cls.normalize(float(ram_gb) if ram_gb else 0, cls.REF_VALUES["ram_gb"])

        # Storage score
        storage_score = cls.normalize(
            float(almacenamiento_gb) if almacenamiento_gb else 0, cls.REF_VALUES["storage_gb"]
        )

        # Battery score
        battery_score = cls.normalize(
            float(bateria_capacidad_mah) if bateria_capacidad_mah else 0, cls.REF_VALUES["battery_mah"]
        )

        # Screen score (combines size and refresh rate)
        screen_size_score = cls.normalize(
            float(pantalla_pulgadas) if pantalla_pulgadas else 0, cls.REF_VALUES["screen_inches"]
        )
        refresh_score = cls.normalize(
            float(tasa_refresco_hz) if tasa_refresco_hz else 60, cls.REF_VALUES["refresh_rate_hz"]
        )
        screen_score = (screen_size_score * 0.7) + (refresh_score * 0.3)

        # Camera score (based on megapixels)
        if camara_principal_px_alto and camara_principal_px_ancho:
            megapixels = (float(camara_principal_px_alto) * float(camara_principal_px_ancho)) / 1_000_000
        else:
            megapixels = 0
        camera_score = cls.normalize(megapixels, cls.REF_VALUES["camera_mp"])

        # Network score (5G = 100, 4G = 60, 3G = 30, 2G = 10)
        network_score = 100 if tiene_5g else 60

        # Performance score (benchmark)
        performance_score = cls.normalize(
            float(benchmark_antutu) if benchmark_antutu else 0, cls.REF_VALUES["benchmark"]
        )

        # Calculate weighted sum
        weighted_sum = (
            ram_score * cls.WEIGHTS["ram"]
            + storage_score * cls.WEIGHTS["storage"]
            + battery_score * cls.WEIGHTS["battery"]
            + screen_score * cls.WEIGHTS["screen"]
            + camera_score * cls.WEIGHTS["camera"]
            + network_score * cls.WEIGHTS["network"]
            + performance_score * cls.WEIGHTS["performance"]
        )

        return weighted_sum

    @classmethod
    def calculate_quality_price_score(
        cls,
        precio: Optional[float] = None,
        ram_gb: Optional[int] = None,
        almacenamiento_gb: Optional[int] = None,
        bateria_capacidad_mah: Optional[int] = None,
        pantalla_pulgadas: Optional[float] = None,
        tasa_refresco_hz: Optional[int] = None,
        camara_principal_px_alto: Optional[int] = None,
        camara_principal_px_ancho: Optional[int] = None,
        tiene_5g: bool = False,
        benchmark_antutu: Optional[int] = None,
    ) -> Optional[float]:
        """
        Calculate quality-price score (1-10 scale)

        Higher score = better value for money

        Algorithm:
        1. Calculate specs score (0-100)
        2. Calculate price per specs point (lower = better)
        3. Compare against reference price/specs ratio
        4. Scale to 1-10 where 5 = average value, 10 = excellent value

        Args:
            precio: Price in ARS
            (other args): Specifications

        Returns:
            Score from 1.0 to 10.0, or None if price is not available
        """
        if not precio or float(precio) <= 0:
            return None

        # Convert precio to float to handle Decimal from database
        precio = float(precio)

        # Calculate specs score (0-100)
        specs_score = cls.calculate_specs_score(
            ram_gb=ram_gb,
            almacenamiento_gb=almacenamiento_gb,
            bateria_capacidad_mah=bateria_capacidad_mah,
            pantalla_pulgadas=pantalla_pulgadas,
            tasa_refresco_hz=tasa_refresco_hz,
            camara_principal_px_alto=camara_principal_px_alto,
            camara_principal_px_ancho=camara_principal_px_ancho,
            tiene_5g=tiene_5g,
            benchmark_antutu=benchmark_antutu,
        )

        # Avoid division by zero
        if specs_score < 1:
            specs_score = 1

        # Calculate price per quality point (pesos per specs point)
        # Lower is better
        price_per_point = precio / specs_score

        # Reference: A phone with 50 specs points at 1,000,000 ARS
        # would have 20,000 pesos per point
        # This represents "average" value (score = 5)
        reference_price_per_point = 25000

        # Calculate value ratio
        # If price_per_point < reference = good value
        # If price_per_point > reference = poor value
        value_ratio = reference_price_per_point / price_per_point

        # Convert ratio to 1-10 scale with better distribution
        # value_ratio >= 3.0 → score = 10 (exceptional value)
        # value_ratio = 1.5 → score ~7-8 (good value)
        # value_ratio = 1.0 → score = 5 (average value)
        # value_ratio = 0.5 → score ~2-3 (poor value)
        # value_ratio <= 0.2 → score = 1 (very poor value)

        if value_ratio >= 1.0:
            # Better than average (5 to 10)
            # Logarithmic scale for better distribution
            import math
            score = 5 + (5 * min(1.0, math.log(value_ratio + 1, 3)))
        else:
            # Worse than average (1 to 5)
            score = 1 + (4 * value_ratio)

        # Clamp to valid range
        score = max(1.0, min(10.0, score))

        return round(score, 1)


# Global instance
score_calculator = ScoreCalculator()
