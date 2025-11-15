// User & Authentication Types
export interface Usuario {
  id: number;
  nombre_usuario: string;
  email: string;
  nombre_completo?: string;
  created_at: string;
  ultimo_acceso?: string;
}

export interface UsuarioRegister {
  nombre_usuario: string;
  email: string;
  password: string;
  nombre_completo?: string;
}

export interface LoginCredentials {
  username: string;
  password: string;
}

export interface Token {
  access_token: string;
  token_type: string;
}

// Phone & Variant Types
export interface Celular {
  id: number;
  nombre: string;
  marca?: string;
  modelo?: string;
  imagen_url?: string;
  variantes: Variante[];
}

export interface Variante {
  id: number;
  celular_id: number;
  modelo?: string;
  otros_nombres?: string;
  ram_gb?: number;
  almacenamiento_gb?: number;
  color?: string;
  bateria_capacidad_mah?: number;
  pantalla_pulgadas?: number;
  resolucion_ancho?: number;
  resolucion_alto?: number;
  tasa_refresco_hz?: number;
  camara_principal_px_alto?: number;
  camara_principal_px_ancho?: number;
  camara_frontal_px_alto?: number;
  camara_frontal_px_ancho?: number;
  tiene_5g?: boolean;
  tiene_4g?: boolean;
  tiene_3g?: boolean;
  tiene_2g?: boolean;
  benchmark_antutu?: number;
  benchmark_geekbench?: number;
  chipset?: string;
  cpu?: string;
  gpu?: string;
  sistema_operativo_id?: number;
  so_version?: number;
  tipo_pantalla_id?: number;
  proteccion_pantalla_id?: number;
  certificado_ip_id?: number;
  fecha_lanzamiento?: string;
  tiene_carga_rapida?: boolean;
  carga_rapida_watts?: number;
  precio_min?: number;
  precio_minimo?: number; // Alias for precio_min from backend
  precio_max?: number;
  calidad_precio_score?: number;
}

export interface VarianteCompleta extends Variante {
  celular_nombre: string;
  marca: string;
  imagen_url?: string;
  url?: string;
  updated_at?: string;
  sistema_operativo_nombre?: string;
  tipo_pantalla_nombre?: string;
  proteccion_pantalla_nombre?: string;
  certificado_ip_nombre?: string;
}

// Price Types
export interface PrecioActual {
  id: number;
  tienda: string;
  nombre_tienda_vendedora?: string;
  nombre_producto?: string;
  precio: number;
  precio_texto?: string;
  url_producto: string;
  imagen_url?: string;
  fecha_scraping: string;
}

export interface HistoricoPrecio {
  fecha: string;
  precio: number;
  tienda: string;
}

export interface ResumenPrecios {
  variante_id: number;
  precio_actual_min: number | null;
  precio_actual_max: number | null;
  tienda_mas_barata: string | null;
  precios_por_tienda: PrecioActual[];
  historico: HistoricoPrecio[];
}

// Search & Filter Types
export interface SearchFilters {
  busqueda?: string;
  marca?: string;
  sistema_operativo?: string;
  precio_min?: number;
  precio_max?: number;
  ram_min?: number;
  almacenamiento_min?: number;
  tiene_5g?: boolean;
  pantalla_min?: number;
  bateria_min?: number;
  limite?: number;
  offset?: number;
  pagina?: number;
}

export interface PaginatedResponse<T> {
  data: T[];
  total: number;
  pagina: number;
  limite: number;
  total_paginas: number;
}

// Review & Rating Types
export interface Reseña {
  id: number;
  variante_id: number;
  usuario_id: number;
  titulo: string;
  contenido: string;
  verificado?: boolean;
  votos_util?: number;
  created_at: string;
  updated_at: string;
  nombre_usuario?: string;
  celular_nombre?: string;
  variante_modelo?: string;
  puntaje_usuario?: number;
}

export interface ReseñaCreate {
  variante_id: number;
  titulo: string;
  contenido: string;
}

export interface ReseñaUpdate {
  titulo: string;
  contenido: string;
}

export interface Puntaje {
  variante_id: number;
  puntaje_promedio: number;
  total_puntajes: number;
}

export interface PuntajeUsuario {
  id: number;
  variante_id: number;
  usuario_id: number;
  puntaje: number;
  fecha_creacion: string;
}

export interface PuntajeCreate {
  variante_id: number;
  puntaje: number;
}

// Favorites Types
export interface Favorito {
  id: number;
  usuario_id: number;
  variante_id: number;
  fecha_guardado: string;
  celular_nombre?: string;
  marca?: string;
  modelo?: string;
  variante_modelo?: string;
  ram_gb?: number;
  almacenamiento_gb?: number;
  color?: string;
  imagen_url?: string;
  precio_actual?: number;
  precio_min?: number;
  precio_max?: number;
}

export interface FavoritoCreate {
  variante_id: number;
}

// Comparison Types
export interface ComparacionRequest {
  variante_id_1: number;
  variante_id_2: number;
}

export interface EspecificacionComparacion {
  nombre: string;
  valor_1?: string | number;
  valor_2?: string | number;
  mejor?: 1 | 2 | null;
}

export interface ComparacionResponse {
  variante_1: VarianteCompleta;
  variante_2: VarianteCompleta;
  especificaciones: EspecificacionComparacion[];
  precios_1: PrecioActual[];
  precios_2: PrecioActual[];
  ganador_precio?: 1 | 2 | null;
  puntuacion_calidad_precio_1?: number | null;
  puntuacion_calidad_precio_2?: number | null;
}

// Chart Types
export interface ChartResponse {
  image: string; // base64 PNG
}

export interface ProductChartResponse {
  tienda: string;
  nombre_tienda_vendedora?: string;
  image: string; // base64 PNG
}

export interface ProductChartsResponse {
  charts: ProductChartResponse[];
}
