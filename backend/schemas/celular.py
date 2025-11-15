"""
Celular (Phone) Pydantic schemas
"""
from pydantic import BaseModel, Field
from datetime import datetime, date
from typing import List, Optional


class TipoPantalla(BaseModel):
    """Screen type model"""
    id: int
    nombre: str


class ProteccionPantalla(BaseModel):
    """Screen protection model"""
    id: int
    nombre: str


class SistemaOperativo(BaseModel):
    """Operating system model"""
    id: int
    nombre: str


class CertificadoIP(BaseModel):
    """IP certification model"""
    id: int
    codigo: str
    descripcion: str | None = None


class VarianteSimple(BaseModel):
    """Simplified variant model for listing"""
    id: int
    modelo: str | None = None
    ram_gb: int | None = None
    almacenamiento_gb: int | None = None
    tiene_5g: bool = False
    precio_minimo: float | None = None
    calidad_precio_score: float | None = Field(None, alias="puntuacion_calidad_precio")

    class Config:
        populate_by_name = True


class Celular(BaseModel):
    """Phone model with basic information"""
    id: int
    nombre: str
    imagen_url: str | None = None
    created_at: datetime
    updated_at: datetime


class CelularConVariantes(Celular):
    """Phone model with its variants"""
    variantes: List[VarianteSimple] = []


class CelularDetallado(Celular):
    """Detailed phone model with all information and variants"""
    variantes: List["VarianteDetallada"] = []
    precio_desde: float | None = None
    precio_hasta: float | None = None
    puntuacion_promedio: float | None = None
    total_reseñas: int = 0


class VarianteDetallada(BaseModel):
    """Detailed variant model"""
    id: int
    celular_id: int
    url: str
    modelo: str | None = None
    fecha_lanzamiento: date | None = None

    # Protection
    certificado_ip: CertificadoIP | None = None

    # Screen
    tipo_pantalla: TipoPantalla | None = None
    pantalla_pulgadas: float | None = None
    resolucion_ancho: int | None = None
    resolucion_alto: int | None = None
    proteccion_pantalla: ProteccionPantalla | None = None
    tasa_refresco_hz: int | None = None

    # Operating system
    sistema_operativo: SistemaOperativo | None = None
    so_version: float | None = None

    # Performance
    benchmark_antutu: int | None = None
    benchmark_geekbench: int | None = None

    # Memory
    ram_gb: int | None = None
    almacenamiento_gb: int | None = None

    # Network
    tiene_2g: bool = False
    tiene_3g: bool = False
    tiene_4g: bool = False
    tiene_5g: bool = False

    # Cameras
    camara_principal_px_ancho: int | None = None
    camara_principal_px_alto: int | None = None
    camara_frontal_px_ancho: int | None = None
    camara_frontal_px_alto: int | None = None

    # Battery
    bateria_capacidad_mah: int | None = None
    carga_rapida_watts: float | None = None

    # Technical specs
    otros_nombres: str | None = None
    chipset: str | None = None
    cpu: str | None = None
    gpu: str | None = None

    # Computed fields
    calidad_precio_score: float | None = Field(None, alias="puntuacion_calidad_precio")
    precio_actual: float | None = None

    created_at: datetime
    updated_at: datetime

    class Config:
        populate_by_name = True


class FiltrosBusqueda(BaseModel):
    """Search filters for phones"""
    # Text search
    q: str | None = Field(None, description="Search query")

    # Brand and OS
    marca: str | None = Field(None, description="Filter by brand name")
    sistema_operativo: str | None = Field(None, description="Filter by operating system name")

    # Price range
    precio_min: float | None = Field(None, ge=0, description="Minimum price")
    precio_max: float | None = Field(None, ge=0, description="Maximum price")

    # RAM
    ram_min: int | None = Field(None, ge=0, description="Minimum RAM in GB")
    ram_max: int | None = Field(None, ge=0, description="Maximum RAM in GB")

    # Storage
    almacenamiento_min: float | None = Field(None, ge=0, description="Minimum storage in GB")
    almacenamiento_max: float | None = Field(None, ge=0, description="Maximum storage in GB")

    # Battery
    bateria_min: int | None = Field(None, ge=0, description="Minimum battery capacity in mAh")

    # Network
    tiene_5g: bool | None = Field(None, description="Has 5G connectivity")

    # Screen
    pantalla_min: float | None = Field(None, ge=0, description="Minimum screen size in inches")
    pantalla_max: float | None = Field(None, ge=0, description="Maximum screen size in inches")

    # Sistema operativo
    so_id: int | None = Field(None, description="Operating system ID")

    # Sorting
    ordenar_por: str | None = Field("nombre", description="Sort by: nombre, precio_asc, precio_desc, fecha, puntuacion")

    # Pagination
    pagina: int = Field(1, ge=1, description="Page number")
    limite: int = Field(20, ge=1, le=100, description="Results per page")


# Forward reference resolution
CelularDetallado.model_rebuild()
