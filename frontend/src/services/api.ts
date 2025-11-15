import axios, { type AxiosInstance } from "axios";
import type {
  Usuario,
  UsuarioRegister,
  LoginCredentials,
  Token,
  Celular,
  VarianteCompleta,
  SearchFilters,
  ResumenPrecios,
  Reseña,
  ReseñaCreate,
  ReseñaUpdate,
  Puntaje,
  PuntajeUsuario,
  PuntajeCreate,
  Favorito,
  FavoritoCreate,
  ComparacionRequest,
  ComparacionResponse,
  ChartResponse,
  ProductChartsResponse,
  PaginatedResponse,
} from "../types";

const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

class ApiService {
  private api: AxiosInstance;

  constructor() {
    this.api = axios.create({
      baseURL: API_BASE_URL,
      headers: {
        "Content-Type": "application/json",
      },
    });

    // Request interceptor to add auth token and log requests
    this.api.interceptors.request.use(
      (config) => {
        const token = localStorage.getItem("access_token");
        if (token) {
          config.headers.Authorization = `Bearer ${token}`;
        }

        // Log request
        console.group(
          `🚀 Solicitud HTTP: ${config.method?.toUpperCase()} ${config.url}`
        );
        console.log("Encabezados:", config.headers);
        if (config.params) {
          console.log("Parametros:", config.params);
        }
        if (config.data) {
          console.log("Cuerpo:", config.data);
        }
        console.groupEnd();

        return config;
      },
      (error) => {
        console.error("❌ Error Solicitud:", error);
        return Promise.reject(error);
      }
    );

    // Response interceptor to handle 401 errors and log responses
    this.api.interceptors.response.use(
      (response) => {
        // Log response
        console.group(
          `✅ Respuesta HTTP: ${response.config.method?.toUpperCase()} ${
            response.config.url
          }`
        );
        console.log("Estado:", response.status, response.statusText);
        console.log("Cuerpo de Respuesta:", response.data);
        console.groupEnd();

        return response;
      },
      (error) => {
        // Log error response
        console.group(
          `❌ HTTP Error: ${error.config?.method?.toUpperCase()} ${
            error.config?.url
          }`
        );
        console.log("Estado:", error.response?.status);
        console.log("Estado Texto:", error.response?.statusText);
        console.log("Datos de Error:", error.response?.data);
        console.log("Error Completo:", error);
        console.groupEnd();

        if (error.response?.status === 401) {
          localStorage.removeItem("access_token");
          localStorage.removeItem("user");
          window.location.href = "/login";
        }
        return Promise.reject(error);
      }
    );
  }

  // Authentication
  async register(data: UsuarioRegister): Promise<Usuario> {
    const response = await this.api.post<Usuario>("/auth/register", data);
    return response.data;
  }

  async login(credentials: LoginCredentials): Promise<Token> {
    const formData = new FormData();
    formData.append("username", credentials.username);
    formData.append("password", credentials.password);

    const response = await this.api.post<Token>("/auth/login", formData, {
      headers: {
        "Content-Type": "application/x-www-form-urlencoded",
      },
    });
    return response.data;
  }

  async getCurrentUser(): Promise<Usuario> {
    const response = await this.api.get<Usuario>("/auth/me");
    return response.data;
  }

  // Celulares
  async getCelulares(): Promise<Celular[]> {
    const response = await this.api.get<Celular[]>("/celulares/");
    return response.data;
  }

  async searchCelulares(
    filters: SearchFilters
  ): Promise<PaginatedResponse<Celular>> {
    // Transformar 'busqueda' a 'q' para el backend
    const backendParams: any = { ...filters };
    if (filters.busqueda) {
      backendParams.q = filters.busqueda;
      delete backendParams.busqueda;
    }

    const response = await this.api.get<PaginatedResponse<Celular>>(
      "/celulares/search",
      {
        params: backendParams,
      }
    );
    return response.data;
  }

  async searchVariantes(
    filters: SearchFilters
  ): Promise<PaginatedResponse<VarianteCompleta>> {
    // Transformar 'busqueda' a 'q' para el backend
    const backendParams: any = { ...filters };
    if (filters.busqueda) {
      backendParams.q = filters.busqueda;
      delete backendParams.busqueda;
    }

    const response = await this.api.get<PaginatedResponse<VarianteCompleta>>(
      "/variantes/search",
      {
        params: backendParams,
      }
    );
    return response.data;
  }

  async getCelularById(id: number): Promise<VarianteCompleta> {
    const response = await this.api.get<VarianteCompleta>(`/celulares/${id}`);
    return response.data;
  }

  async getVarianteById(varianteId: number): Promise<VarianteCompleta> {
    const response = await this.api.get<VarianteCompleta>(
      `/variantes/${varianteId}`
    );
    return response.data;
  }

  // Precios
  async getPreciosVariante(varianteId: number): Promise<ResumenPrecios> {
    const response = await this.api.get<ResumenPrecios>(
      `/precios/variante/${varianteId}`
    );
    return response.data;
  }

  // Reseñas
  async getReseñasVariante(varianteId: number): Promise<Reseña[]> {
    const response = await this.api.get<Reseña[]>(
      `/resenas/variante/${varianteId}`
    );
    return response.data;
  }

  async getMisReseñas(): Promise<Reseña[]> {
    const response = await this.api.get<Reseña[]>("/resenas/mis-resenas");
    return response.data;
  }

  async createReseña(data: ReseñaCreate): Promise<Reseña> {
    const response = await this.api.post<Reseña>("/resenas/", data);
    return response.data;
  }

  async updateReseña(id: number, data: ReseñaUpdate): Promise<Reseña> {
    const response = await this.api.put<Reseña>(`/resenas/${id}`, data);
    return response.data;
  }

  async deleteReseña(id: number): Promise<{ message: string }> {
    const response = await this.api.delete<{ message: string }>(
      `/resenas/${id}`
    );
    return response.data;
  }

  // Puntajes
  async getPuntajeVariante(varianteId: number): Promise<Puntaje> {
    const response = await this.api.get<Puntaje>(
      `/puntajes/variante/${varianteId}`
    );
    return response.data;
  }

  async getMiPuntaje(varianteId: number): Promise<PuntajeUsuario | null> {
    try {
      const response = await this.api.get<PuntajeUsuario>(
        `/puntajes/mi-puntaje/${varianteId}`
      );
      return response.data;
    } catch (error: any) {
      if (error.response?.status === 404) {
        return null;
      }
      throw error;
    }
  }

  async createOrUpdatePuntaje(data: PuntajeCreate): Promise<PuntajeUsuario> {
    const response = await this.api.post<PuntajeUsuario>("/puntajes/", data);
    return response.data;
  }

  // Favoritos
  async getFavoritos(): Promise<Favorito[]> {
    const response = await this.api.get<Favorito[]>("/favoritos/");
    return response.data;
  }

  async addFavorito(data: FavoritoCreate): Promise<Favorito> {
    const response = await this.api.post<Favorito>("/favoritos/", data);
    return response.data;
  }

  async removeFavorito(id: number): Promise<{ message: string }> {
    const response = await this.api.delete<{ message: string }>(
      `/favoritos/${id}`
    );
    return response.data;
  }

  // Comparación
  async compareVariantes(
    data: ComparacionRequest
  ): Promise<ComparacionResponse> {
    const response = await this.api.post<ComparacionResponse>(
      "/comparacion/compare",
      data
    );
    return response.data;
  }

  // Gráficos
  async getGraficoPrecioHistorico(varianteId: number): Promise<ChartResponse> {
    const response = await this.api.get<ChartResponse>(
      `/graficos/precio-historico/${varianteId}`
    );
    return response.data;
  }

  async getGraficosPrecioHistoricoProductos(
    varianteId: number
  ): Promise<ProductChartsResponse> {
    const response = await this.api.get<ProductChartsResponse>(
      `/graficos/precio-historico-productos/${varianteId}`
    );
    return response.data;
  }

  async getGraficoEspecificacion(specName: string): Promise<ChartResponse> {
    const response = await this.api.get<ChartResponse>(
      `/graficos/especificacion/${specName}`
    );
    return response.data;
  }

  async getGraficoComparacionPrecios(
    varianteId1: number,
    varianteId2: number
  ): Promise<ChartResponse> {
    const response = await this.api.post<ChartResponse>(
      "/graficos/comparacion-precios",
      null,
      {
        params: {
          variante_id_1: varianteId1,
          variante_id_2: varianteId2,
        },
      }
    );
    return response.data;
  }

  async getGraficoComparacionEspecificaciones(
    varianteId1: number,
    varianteId2: number
  ): Promise<ChartResponse> {
    const response = await this.api.post<ChartResponse>(
      "/graficos/comparacion-especificaciones",
      null,
      {
        params: {
          variante_id_1: varianteId1,
          variante_id_2: varianteId2,
        },
      }
    );
    return response.data;
  }

  async getGraficoComparacionCampo(
    varianteId: number,
    field: string,
    varianteId2?: number
  ): Promise<ChartResponse> {
    const params = varianteId2 ? { variante_id_2: varianteId2 } : {};
    const response = await this.api.get<ChartResponse>(
      `/graficos/comparacion/${varianteId}/${field}`,
      { params }
    );
    return response.data;
  }
}

export const apiService = new ApiService();
