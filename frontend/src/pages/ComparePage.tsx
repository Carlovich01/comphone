import { useState, useEffect } from "react";
import { useSearchParams } from "react-router-dom";
import {
  Container,
  Paper,
  Typography,
  Box,
  Autocomplete,
  TextField,
  Button,
  CircularProgress,
  Alert,
  Stack,
  Dialog,
  DialogContent,
  IconButton,
  Avatar,
  Chip,
} from "@mui/material";
import {
  Compare,
  Close,
  Memory,
  Storage,
  BatteryFull,
  NetworkCell,
  ShowChart,
  CheckCircle,
} from "@mui/icons-material";
import { apiService } from "../services/api";
import { DualComparisonChart } from "../components/phone/DualComparisonChart";
import { RatingStars } from "../components/common/RatingStars";
import type {
  Celular,
  ComparacionResponse,
  VarianteCompleta,
  ResumenPrecios,
  Puntaje,
  ProductChartResponse,
} from "../types";

export const ComparePage = () => {
  const [searchParams] = useSearchParams();
  const [phones, setPhones] = useState<Celular[]>([]);
  const [phone1, setPhone1] = useState<Celular | null>(null);
  const [phone2, setPhone2] = useState<Celular | null>(null);
  const [variantId1, setVariantId1] = useState<number | null>(null);
  const [variantId2, setVariantId2] = useState<number | null>(null);

  const [variant1, setVariant1] = useState<VarianteCompleta | null>(null);
  const [variant2, setVariant2] = useState<VarianteCompleta | null>(null);
  const [prices1, setPrices1] = useState<ResumenPrecios | null>(null);
  const [prices2, setPrices2] = useState<ResumenPrecios | null>(null);
  const [rating1, setRating1] = useState<Puntaje | null>(null);
  const [rating2, setRating2] = useState<Puntaje | null>(null);
  const [priceCharts1, setPriceCharts1] = useState<ProductChartResponse[]>([]);
  const [priceCharts2, setPriceCharts2] = useState<ProductChartResponse[]>([]);
  const [comparison, setComparison] = useState<ComparacionResponse | null>(
    null
  );

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [fullscreenImage, setFullscreenImage] = useState<string | null>(null);
  const [selectedChart, setSelectedChart] =
    useState<ProductChartResponse | null>(null);
  const [chartDialogOpen, setChartDialogOpen] = useState(false);

  useEffect(() => {
    const fetchPhones = async () => {
      try {
        const phones = await apiService.getCelulares();
        setPhones(phones);
      } catch (err) {
        console.error("Error fetching phones:", err);
      }
    };
    fetchPhones();
  }, []);

  // Pre-select phone from URL parameter
  useEffect(() => {
    const variantIdParam = searchParams.get("variantId");
    if (variantIdParam && phones.length > 0) {
      const variantId = Number(variantIdParam);
      const phoneWithVariant = phones.find((phone) =>
        phone.variantes.some((v) => v.id === variantId)
      );
      if (phoneWithVariant) {
        setPhone1(phoneWithVariant);
        setVariantId1(variantId);
      }
    }
  }, [searchParams, phones]);

  useEffect(() => {
    if (phone1 && phone1.variantes.length > 0 && !variantId1) {
      setVariantId1(phone1.variantes[0].id);
    }
  }, [phone1, variantId1]);

  useEffect(() => {
    if (phone2 && phone2.variantes.length > 0 && !variantId2) {
      setVariantId2(phone2.variantes[0].id);
    }
  }, [phone2, variantId2]);

  const handleCompare = async () => {
    if (!variantId1 || !variantId2) {
      setError("Por favor selecciona dos teléfonos para comparar");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const [
        variant1Data,
        variant2Data,
        prices1Data,
        prices2Data,
        rating1Data,
        rating2Data,
        comparisonData,
      ] = await Promise.all([
        apiService.getVarianteById(variantId1),
        apiService.getVarianteById(variantId2),
        apiService.getPreciosVariante(variantId1),
        apiService.getPreciosVariante(variantId2),
        apiService.getPuntajeVariante(variantId1),
        apiService.getPuntajeVariante(variantId2),
        apiService.compareVariantes({
          variante_id_1: variantId1,
          variante_id_2: variantId2,
        }),
      ]);

      setVariant1(variant1Data);
      setVariant2(variant2Data);
      setPrices1(prices1Data);
      setPrices2(prices2Data);
      setRating1(rating1Data);
      setRating2(rating2Data);
      setComparison(comparisonData);

      // Fetch price history charts
      try {
        const charts1Data =
          await apiService.getGraficosPrecioHistoricoProductos(variantId1);
        setPriceCharts1(charts1Data.charts);
      } catch (err) {
        console.error("Error fetching charts for variant 1:", err);
      }

      try {
        const charts2Data =
          await apiService.getGraficosPrecioHistoricoProductos(variantId2);
        setPriceCharts2(charts2Data.charts);
      } catch (err) {
        console.error("Error fetching charts for variant 2:", err);
      }
    } catch (err: any) {
      setError("Error al comparar los teléfonos. Por favor, intenta de nuevo.");
      console.error("Error comparing phones:", err);
    } finally {
      setLoading(false);
    }
  };

  const formatPrice = (price?: number) => {
    if (!price) return "N/A";
    return new Intl.NumberFormat("es-AR", {
      style: "currency",
      currency: "ARS",
      minimumFractionDigits: 0,
    }).format(price);
  };

  const getPhoneLabel = (phone: Celular) => {
    return `${phone.nombre}${phone.modelo ? ` (${phone.modelo})` : ""}`;
  };

  const getVariantLabel = (phone: Celular, variantId: number) => {
    const variant = phone.variantes.find((v) => v.id === variantId);
    if (!variant) return "";
    const parts: string[] = [];
    if (variant.ram_gb) parts.push(`${variant.ram_gb}GB RAM`);
    if (variant.almacenamiento_gb) parts.push(`${variant.almacenamiento_gb}GB`);
    if (variant.color) parts.push(variant.color);
    return parts.join(" | ") || "Variante estándar";
  };

  // Helper functions to determine the better variant for each category
  const getBetterFechaLanzamiento = (): 1 | 2 | null => {
    if (!variant1?.fecha_lanzamiento || !variant2?.fecha_lanzamiento)
      return null;
    const date1 = new Date(variant1.fecha_lanzamiento).getTime();
    const date2 = new Date(variant2.fecha_lanzamiento).getTime();
    if (date1 > date2) return 1;
    if (date2 > date1) return 2;
    return null;
  };

  const getBetterCertificadoIP = (): 1 | 2 | null => {
    if (!variant1?.certificado_ip_nombre || !variant2?.certificado_ip_nombre)
      return null;

    // Jerarquía de certificados IP (mayor número = mejor protección)
    const ipRanking: Record<string, number> = {
      IP68: 6,
      IP67: 5,
      IP66: 4,
      IP65: 3,
      IP54: 2,
      IP53: 1,
    };

    const rank1 = ipRanking[variant1.certificado_ip_nombre] || 0;
    const rank2 = ipRanking[variant2.certificado_ip_nombre] || 0;

    if (rank1 > rank2) return 1;
    if (rank2 > rank1) return 2;
    return null;
  };

  const getBetterTipoPantalla = (): 1 | 2 | null => {
    if (!variant1?.tipo_pantalla_nombre || !variant2?.tipo_pantalla_nombre)
      return null;

    // Jerarquía de tipos de pantalla (mayor número = mejor calidad)
    const pantallaRanking: Record<string, number> = {
      "Dynamic AMOLED 2X": 10,
      "Super Retina XDR": 9,
      "LTPO AMOLED": 8,
      AMOLED: 7,
      "Super AMOLED": 7,
      OLED: 6,
      "P-OLED": 6,
      "IPS LCD": 5,
      "Liquid Retina": 5,
      PLS: 4,
      TFT: 3,
      LCD: 2,
    };

    const rank1 = pantallaRanking[variant1.tipo_pantalla_nombre] || 0;
    const rank2 = pantallaRanking[variant2.tipo_pantalla_nombre] || 0;

    if (rank1 > rank2) return 1;
    if (rank2 > rank1) return 2;
    return null;
  };

  const getBetterProteccionPantalla = (): 1 | 2 | null => {
    if (
      !variant1?.proteccion_pantalla_nombre ||
      !variant2?.proteccion_pantalla_nombre
    )
      return null;

    // Jerarquía de protección de pantalla (mayor número = mejor protección)
    const proteccionRanking: Record<string, number> = {
      "Gorilla Glass Victus 2": 9,
      "Gorilla Glass Victus": 8,
      "Ceramic Shield": 7,
      "Gorilla Glass 6": 6,
      "Gorilla Glass 5": 5,
      "Gorilla Glass 4": 4,
      "Gorilla Glass 3": 3,
      "Gorilla Glass": 2,
      "Tempered Glass": 1,
    };

    const rank1 = proteccionRanking[variant1.proteccion_pantalla_nombre] || 0;
    const rank2 = proteccionRanking[variant2.proteccion_pantalla_nombre] || 0;

    if (rank1 > rank2) return 1;
    if (rank2 > rank1) return 2;
    return null;
  };

  const getBetterSistemaOperativo = (): 1 | 2 | null => {
    if (
      !variant1?.sistema_operativo_nombre ||
      !variant2?.sistema_operativo_nombre
    )
      return null;

    // Si son el mismo SO, comparar por versión
    if (
      variant1.sistema_operativo_nombre === variant2.sistema_operativo_nombre
    ) {
      if (variant1.so_version && variant2.so_version) {
        if (variant1.so_version > variant2.so_version) return 1;
        if (variant2.so_version > variant1.so_version) return 2;
      }
      return null;
    }

    // Si son diferentes SO, no hay ganador claro (preferencia subjetiva)
    return null;
  };

  const getBetterPantallaPulgadas = (): 1 | 2 | null => {
    if (!variant1?.pantalla_pulgadas || !variant2?.pantalla_pulgadas)
      return null;
    if (variant1.pantalla_pulgadas > variant2.pantalla_pulgadas) return 1;
    if (variant2.pantalla_pulgadas > variant1.pantalla_pulgadas) return 2;
    return null;
  };

  const getBetterResolucion = (): 1 | 2 | null => {
    if (
      !variant1?.resolucion_ancho ||
      !variant1?.resolucion_alto ||
      !variant2?.resolucion_ancho ||
      !variant2?.resolucion_alto
    )
      return null;
    const res1 = variant1.resolucion_ancho * variant1.resolucion_alto;
    const res2 = variant2.resolucion_ancho * variant2.resolucion_alto;
    if (res1 > res2) return 1;
    if (res2 > res1) return 2;
    return null;
  };

  const getBetter5G = (): 1 | 2 | null => {
    if (variant1?.tiene_5g && !variant2?.tiene_5g) return 1;
    if (variant2?.tiene_5g && !variant1?.tiene_5g) return 2;
    return null;
  };

  const getBetter4G = (): 1 | 2 | null => {
    if (variant1?.tiene_4g && !variant2?.tiene_4g) return 1;
    if (variant2?.tiene_4g && !variant1?.tiene_4g) return 2;
    return null;
  };

  const getBetterCargaRapida = (): 1 | 2 | null => {
    if (!variant1?.carga_rapida_watts || !variant2?.carga_rapida_watts)
      return null;
    if (variant1.carga_rapida_watts > variant2.carga_rapida_watts) return 1;
    if (variant2.carga_rapida_watts > variant1.carga_rapida_watts) return 2;
    return null;
  };

  const getBetterRAM = (): 1 | 2 | null => {
    if (!variant1?.ram_gb || !variant2?.ram_gb) return null;
    if (variant1.ram_gb > variant2.ram_gb) return 1;
    if (variant2.ram_gb > variant1.ram_gb) return 2;
    return null;
  };

  const getBetterAlmacenamiento = (): 1 | 2 | null => {
    if (!variant1?.almacenamiento_gb || !variant2?.almacenamiento_gb)
      return null;
    if (variant1.almacenamiento_gb > variant2.almacenamiento_gb) return 1;
    if (variant2.almacenamiento_gb > variant1.almacenamiento_gb) return 2;
    return null;
  };

  const getBetterBateria = (): 1 | 2 | null => {
    if (!variant1?.bateria_capacidad_mah || !variant2?.bateria_capacidad_mah)
      return null;
    if (variant1.bateria_capacidad_mah > variant2.bateria_capacidad_mah)
      return 1;
    if (variant2.bateria_capacidad_mah > variant1.bateria_capacidad_mah)
      return 2;
    return null;
  };

  const getBetterCamaraPrincipal = (): 1 | 2 | null => {
    if (
      !variant1?.camara_principal_px_ancho ||
      !variant1?.camara_principal_px_alto ||
      !variant2?.camara_principal_px_ancho ||
      !variant2?.camara_principal_px_alto
    )
      return null;
    const cam1 =
      variant1.camara_principal_px_ancho * variant1.camara_principal_px_alto;
    const cam2 =
      variant2.camara_principal_px_ancho * variant2.camara_principal_px_alto;
    if (cam1 > cam2) return 1;
    if (cam2 > cam1) return 2;
    return null;
  };

  const getBetterCamaraFrontal = (): 1 | 2 | null => {
    if (
      !variant1?.camara_frontal_px_ancho ||
      !variant1?.camara_frontal_px_alto ||
      !variant2?.camara_frontal_px_ancho ||
      !variant2?.camara_frontal_px_alto
    )
      return null;
    const cam1 =
      variant1.camara_frontal_px_ancho * variant1.camara_frontal_px_alto;
    const cam2 =
      variant2.camara_frontal_px_ancho * variant2.camara_frontal_px_alto;
    if (cam1 > cam2) return 1;
    if (cam2 > cam1) return 2;
    return null;
  };

  const getBetterAntutu = (): 1 | 2 | null => {
    if (!variant1?.benchmark_antutu || !variant2?.benchmark_antutu) return null;
    if (variant1.benchmark_antutu > variant2.benchmark_antutu) return 1;
    if (variant2.benchmark_antutu > variant1.benchmark_antutu) return 2;
    return null;
  };

  const getBetterGeekbench = (): 1 | 2 | null => {
    if (!variant1?.benchmark_geekbench || !variant2?.benchmark_geekbench)
      return null;
    if (variant1.benchmark_geekbench > variant2.benchmark_geekbench) return 1;
    if (variant2.benchmark_geekbench > variant1.benchmark_geekbench) return 2;
    return null;
  };

  const getBetterTasaRefresco = (): 1 | 2 | null => {
    if (!variant1?.tasa_refresco_hz || !variant2?.tasa_refresco_hz) return null;
    if (variant1.tasa_refresco_hz > variant2.tasa_refresco_hz) return 1;
    if (variant2.tasa_refresco_hz > variant1.tasa_refresco_hz) return 2;
    return null;
  };

  const calculateScores = (): { score1: number; score2: number } => {
    if (!variant1 || !variant2 || !prices1 || !prices2) {
      return { score1: 0, score2: 0 };
    }

    let score1 = 0;
    let score2 = 0;

    // 1. Fecha de Lanzamiento
    const fechaBetter = getBetterFechaLanzamiento();
    if (fechaBetter === 1) score1++;
    else if (fechaBetter === 2) score2++;

    // 2. Certificado IP
    const certBetter = getBetterCertificadoIP();
    if (certBetter === 1) score1++;
    else if (certBetter === 2) score2++;

    // 3. Tipo de Pantalla
    const pantallaBetter = getBetterTipoPantalla();
    if (pantallaBetter === 1) score1++;
    else if (pantallaBetter === 2) score2++;

    // 4. Tamaño de Pantalla
    const tamañoPantallaBetter = getBetterPantallaPulgadas();
    if (tamañoPantallaBetter === 1) score1++;
    else if (tamañoPantallaBetter === 2) score2++;

    // 5. Resolución de Pantalla
    const resolucionBetter = getBetterResolucion();
    if (resolucionBetter === 1) score1++;
    else if (resolucionBetter === 2) score2++;

    // 6. Protección de Pantalla
    const proteccionBetter = getBetterProteccionPantalla();
    if (proteccionBetter === 1) score1++;
    else if (proteccionBetter === 2) score2++;

    // 7. Tasa de Refresco
    const refrescoBetter = getBetterTasaRefresco();
    if (refrescoBetter === 1) score1++;
    else if (refrescoBetter === 2) score2++;

    // 8. Sistema Operativo
    const soBetter = getBetterSistemaOperativo();
    if (soBetter === 1) score1++;
    else if (soBetter === 2) score2++;

    // 9. Benchmark AnTuTu
    const antutuBetter = getBetterAntutu();
    if (antutuBetter === 1) score1++;
    else if (antutuBetter === 2) score2++;

    // 10. Benchmark Geekbench
    const geekbenchBetter = getBetterGeekbench();
    if (geekbenchBetter === 1) score1++;
    else if (geekbenchBetter === 2) score2++;

    // 11. RAM
    const ramBetter = getBetterRAM();
    if (ramBetter === 1) score1++;
    else if (ramBetter === 2) score2++;

    // 12. Almacenamiento
    const almacenamientoBetter = getBetterAlmacenamiento();
    if (almacenamientoBetter === 1) score1++;
    else if (almacenamientoBetter === 2) score2++;

    // 13. 5G
    const better5G = getBetter5G();
    if (better5G === 1) score1++;
    else if (better5G === 2) score2++;

    // 14. 4G
    const better4G = getBetter4G();
    if (better4G === 1) score1++;
    else if (better4G === 2) score2++;

    // 15. Cámara Principal
    const camaraPrincipalBetter = getBetterCamaraPrincipal();
    if (camaraPrincipalBetter === 1) score1++;
    else if (camaraPrincipalBetter === 2) score2++;

    // 16. Cámara Frontal
    const camaraFrontalBetter = getBetterCamaraFrontal();
    if (camaraFrontalBetter === 1) score1++;
    else if (camaraFrontalBetter === 2) score2++;

    // 17. Batería
    const bateriaBetter = getBetterBateria();
    if (bateriaBetter === 1) score1++;
    else if (bateriaBetter === 2) score2++;

    // 18. Carga Rápida
    const cargaBetter = getBetterCargaRapida();
    if (cargaBetter === 1) score1++;
    else if (cargaBetter === 2) score2++;

    // 19. Precio (más barato gana)
    const price1 = prices1.precio_actual_min;
    const price2 = prices2.precio_actual_min;
    if (price1 && price2) {
      if (price1 < price2) score1++;
      else if (price2 < price1) score2++;
    }

    return { score1, score2 };
  };

  const handleResetComparison = () => {
    setComparison(null);
    setVariant1(null);
    setVariant2(null);
    setPrices1(null);
    setPrices2(null);
    setRating1(null);
    setRating2(null);
    setPriceCharts1([]);
    setPriceCharts2([]);
  };

  return (
    <Container
      maxWidth="xl"
      sx={{ mt: { xs: 2, md: 4 }, mb: { xs: 2, md: 4 }, px: { xs: 2, sm: 3 } }}
    >
      {!comparison && (
        <Paper sx={{ p: { xs: 2, sm: 3 }, mb: 3 }}>
          <Box sx={{ display: "flex", alignItems: "center", mb: 3 }}>
            <Compare
              sx={{
                fontSize: { xs: 32, sm: 40 },
                mr: 2,
                color: "primary.main",
              }}
            />
            <Typography
              variant="h4"
              component="h1"
              sx={{ fontSize: { xs: "1.5rem", sm: "2.125rem" } }}
            >
              Comparar Teléfonos
            </Typography>
          </Box>

          <Box
            sx={{
              display: "grid",
              gridTemplateColumns: { xs: "1fr", md: "2fr 1fr 2fr" },
              gap: 3,
            }}
          >
            <Box>
              <Autocomplete
                options={phones}
                getOptionLabel={getPhoneLabel}
                renderInput={(params) => (
                  <TextField {...params} label="Teléfono 1" />
                )}
                value={phone1}
                onChange={(_, newValue) => setPhone1(newValue)}
              />
              {phone1 && phone1.variantes.length > 1 && (
                <Autocomplete
                  options={phone1.variantes.map((v) => v.id)}
                  getOptionLabel={(id) => getVariantLabel(phone1, id)}
                  renderInput={(params) => (
                    <TextField {...params} label="Variante" />
                  )}
                  value={variantId1}
                  onChange={(_, newValue) => setVariantId1(newValue)}
                  sx={{ mt: 2 }}
                />
              )}
            </Box>

            <Box
              sx={{
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
              }}
            >
              <Button
                variant="contained"
                startIcon={<Compare />}
                onClick={handleCompare}
                disabled={!variantId1 || !variantId2 || loading}
                sx={{
                  fontSize: { xs: "0.875rem", sm: "1rem" },
                  width: { xs: "100%", md: "auto" },
                  py: { xs: 1, sm: 1.5 },
                }}
              >
                Comparar
              </Button>
            </Box>

            <Box>
              <Autocomplete
                options={phones}
                getOptionLabel={getPhoneLabel}
                renderInput={(params) => (
                  <TextField {...params} label="Teléfono 2" />
                )}
                value={phone2}
                onChange={(_, newValue) => setPhone2(newValue)}
              />
              {phone2 && phone2.variantes.length > 1 && (
                <Autocomplete
                  options={phone2.variantes.map((v) => v.id)}
                  getOptionLabel={(id) => getVariantLabel(phone2, id)}
                  renderInput={(params) => (
                    <TextField {...params} label="Variante" />
                  )}
                  value={variantId2}
                  onChange={(_, newValue) => setVariantId2(newValue)}
                  sx={{ mt: 2 }}
                />
              )}
            </Box>
          </Box>

          {error && (
            <Alert severity="error" sx={{ mt: 3 }}>
              {error}
            </Alert>
          )}
        </Paper>
      )}

      {loading && (
        <Box sx={{ display: "flex", justifyContent: "center", py: 8 }}>
          <CircularProgress />
        </Box>
      )}

      {comparison && variant1 && variant2 && !loading && (
        <Stack spacing={3}>
          {/* Back to Selection Button */}
          <Box
            sx={{
              display: "flex",
              flexDirection: { xs: "column", sm: "row" },
              justifyContent: "space-between",
              alignItems: { xs: "stretch", sm: "center" },
              gap: 2,
            }}
          >
            <Typography
              variant="h5"
              component="h2"
              sx={{ fontSize: { xs: "1.25rem", sm: "1.5rem" } }}
            >
              Comparación Detallada
            </Typography>
            <Button
              variant="outlined"
              startIcon={<Compare />}
              onClick={handleResetComparison}
              sx={{
                fontSize: { xs: "0.875rem", sm: "1rem" },
                whiteSpace: "nowrap",
              }}
            >
              Nueva Comparación
            </Button>
          </Box>

          {/* Header with Phone Info Side by Side */}
          <Paper sx={{ p: { xs: 2, sm: 3 } }}>
            <Box
              sx={{
                display: "grid",
                gridTemplateColumns: { xs: "1fr", md: "1fr 1fr" },
                gap: 3,
              }}
            >
              {/* Phone 1 */}
              <Box
                sx={{
                  display: "flex",
                  flexDirection: { xs: "column", sm: "row" },
                  gap: 2,
                  alignItems: { xs: "center", sm: "start" },
                }}
              >
                {variant1.imagen_url && (
                  <Box
                    component="img"
                    src={variant1.imagen_url}
                    alt={`${variant1.celular_nombre}`}
                    sx={{
                      width: { xs: "100%", sm: 200 },
                      height: { xs: "auto", sm: 200 },
                      maxWidth: 200,
                      objectFit: "contain",
                      backgroundColor: "#fff",
                      borderRadius: 2,
                      p: 2,
                    }}
                  />
                )}
                <Box sx={{ flexGrow: 1 }}>
                  <Box
                    sx={{
                      display: "flex",
                      alignItems: "center",
                      gap: 1.5,
                      flexWrap: "wrap",
                      mb: 1,
                    }}
                  >
                    <Typography
                      variant="h5"
                      sx={{ fontSize: { xs: "1.25rem", sm: "1.5rem" } }}
                    >
                      {variant1.celular_nombre}
                    </Typography>
                    <Box
                      sx={{
                        display: "inline-flex",
                        alignItems: "center",
                        justifyContent: "center",
                        minWidth: 60,
                        height: 60,
                        borderRadius: "50%",
                        backgroundColor:
                          calculateScores().score1 > calculateScores().score2
                            ? "success.main"
                            : calculateScores().score1 ===
                              calculateScores().score2
                            ? "info.main"
                            : "error.main",
                        color: "white",
                        fontWeight: "bold",
                        boxShadow: 2,
                        flexDirection: "column",
                        px: 1,
                      }}
                    >
                      <Typography
                        variant="h5"
                        sx={{ fontWeight: "bold", lineHeight: 1 }}
                      >
                        {calculateScores().score1}
                      </Typography>
                      <Typography
                        variant="caption"
                        sx={{ fontSize: "0.65rem", lineHeight: 1.2 }}
                      >
                        / 19
                      </Typography>
                    </Box>
                  </Box>
                  {variant1.modelo && (
                    <Typography variant="subtitle1" color="text.secondary">
                      {variant1.modelo}
                    </Typography>
                  )}
                  {variant1.modelo && (
                    <Typography variant="subtitle1" color="text.secondary">
                      {variant1.modelo}
                    </Typography>
                  )}
                  <Box
                    sx={{ mt: 2, display: "flex", gap: 1, flexWrap: "wrap" }}
                  >
                    {variant1.ram_gb && (
                      <Chip
                        icon={<Memory />}
                        label={`${variant1.ram_gb}GB RAM`}
                        size="small"
                      />
                    )}
                    {variant1.almacenamiento_gb && (
                      <Chip
                        icon={<Storage />}
                        label={`${variant1.almacenamiento_gb}GB`}
                        size="small"
                      />
                    )}
                    {variant1.bateria_capacidad_mah && (
                      <Chip
                        icon={<BatteryFull />}
                        label={`${variant1.bateria_capacidad_mah}mAh`}
                        size="small"
                      />
                    )}
                    {variant1.tiene_5g && (
                      <Chip icon={<NetworkCell />} label="5G" size="small" />
                    )}
                  </Box>
                  {rating1 && (
                    <Box sx={{ mt: 2 }}>
                      <RatingStars
                        value={rating1.puntaje_promedio}
                        total={rating1.total_puntajes}
                        showCount={true}
                      />
                    </Box>
                  )}
                </Box>
              </Box>

              {/* Phone 2 */}
              <Box
                sx={{
                  display: "flex",
                  flexDirection: { xs: "column", sm: "row-reverse" },
                  gap: 2,
                  alignItems: { xs: "center", sm: "start" },
                }}
              >
                {variant2.imagen_url && (
                  <Box
                    component="img"
                    src={variant2.imagen_url}
                    alt={`${variant2.celular_nombre}`}
                    sx={{
                      width: { xs: "100%", sm: 200 },
                      height: { xs: "auto", sm: 200 },
                      maxWidth: 200,
                      objectFit: "contain",
                      backgroundColor: "#fff",
                      borderRadius: 2,
                      p: 2,
                    }}
                  />
                )}
                <Box
                  sx={{ flexGrow: 1, textAlign: { xs: "center", sm: "right" } }}
                >
                  <Box
                    sx={{
                      display: "flex",
                      alignItems: "center",
                      gap: 1.5,
                      flexWrap: "wrap",
                      mb: 1,
                      justifyContent: { xs: "center", sm: "flex-end" },
                    }}
                  >
                    <Box
                      sx={{
                        display: "inline-flex",
                        alignItems: "center",
                        justifyContent: "center",
                        minWidth: 60,
                        height: 60,
                        borderRadius: "50%",
                        backgroundColor:
                          calculateScores().score2 > calculateScores().score1
                            ? "success.main"
                            : calculateScores().score2 ===
                              calculateScores().score1
                            ? "info.main"
                            : "error.main",
                        color: "white",
                        fontWeight: "bold",
                        boxShadow: 2,
                        flexDirection: "column",
                        px: 1,
                        order: { xs: 2, sm: 1 },
                      }}
                    >
                      <Typography
                        variant="h5"
                        sx={{ fontWeight: "bold", lineHeight: 1 }}
                      >
                        {calculateScores().score2}
                      </Typography>
                      <Typography
                        variant="caption"
                        sx={{ fontSize: "0.65rem", lineHeight: 1.2 }}
                      >
                        / 19
                      </Typography>
                    </Box>
                    <Typography
                      variant="h5"
                      sx={{
                        fontSize: { xs: "1.25rem", sm: "1.5rem" },
                        order: { xs: 1, sm: 2 },
                      }}
                    >
                      {variant2.celular_nombre}
                    </Typography>
                  </Box>
                  {variant2.modelo && (
                    <Typography variant="subtitle1" color="text.secondary">
                      {variant2.modelo}
                    </Typography>
                  )}
                  <Box
                    sx={{
                      mt: 2,
                      display: "flex",
                      gap: 1,
                      flexWrap: "wrap",
                      justifyContent: { xs: "center", sm: "flex-end" },
                    }}
                  >
                    {variant2.ram_gb && (
                      <Chip
                        icon={<Memory />}
                        label={`${variant2.ram_gb}GB RAM`}
                        size="small"
                      />
                    )}
                    {variant2.almacenamiento_gb && (
                      <Chip
                        icon={<Storage />}
                        label={`${variant2.almacenamiento_gb}GB`}
                        size="small"
                      />
                    )}
                    {variant2.bateria_capacidad_mah && (
                      <Chip
                        icon={<BatteryFull />}
                        label={`${variant2.bateria_capacidad_mah}mAh`}
                        size="small"
                      />
                    )}
                    {variant2.tiene_5g && (
                      <Chip icon={<NetworkCell />} label="5G" size="small" />
                    )}
                  </Box>
                  {rating2 && (
                    <Box
                      sx={{
                        mt: 2,
                        display: "flex",
                        justifyContent: { xs: "center", sm: "flex-end" },
                      }}
                    >
                      <RatingStars
                        value={rating2.puntaje_promedio}
                        total={rating2.total_puntajes}
                        showCount={true}
                      />
                    </Box>
                  )}
                </Box>
              </Box>
            </Box>
          </Paper>

          {/* Detailed Specifications Comparison with Individual Charts */}
          <Paper sx={{ p: { xs: 2, sm: 3 } }}>
            <Typography variant="h6" gutterBottom sx={{ mb: 2 }}>
              Especificaciones Técnicas Detalladas
            </Typography>

            {variant1.fecha_lanzamiento && variant2.fecha_lanzamiento && (
              <DualComparisonChart
                varianteId1={variantId1!}
                varianteId2={variantId2!}
                field="fecha_lanzamiento"
                label="Fecha de Lanzamiento"
                value1={variant1.fecha_lanzamiento}
                value2={variant2.fecha_lanzamiento}
                formatValue={(v) => new Date(v).toLocaleDateString("es-AR")}
                better={getBetterFechaLanzamiento()}
                onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
              />
            )}

            {variant1.certificado_ip_nombre &&
              variant2.certificado_ip_nombre && (
                <DualComparisonChart
                  varianteId1={variantId1!}
                  varianteId2={variantId2!}
                  field="certificado_ip"
                  label="Certificado IP"
                  value1={variant1.certificado_ip_nombre}
                  value2={variant2.certificado_ip_nombre}
                  better={getBetterCertificadoIP()}
                  onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
                />
              )}

            {variant1.tipo_pantalla_nombre && variant2.tipo_pantalla_nombre && (
              <DualComparisonChart
                varianteId1={variantId1!}
                varianteId2={variantId2!}
                field="tipo_pantalla"
                label="Tipo de Pantalla"
                value1={variant1.tipo_pantalla_nombre}
                value2={variant2.tipo_pantalla_nombre}
                better={getBetterTipoPantalla()}
                onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
              />
            )}

            {variant1.pantalla_pulgadas && variant2.pantalla_pulgadas && (
              <DualComparisonChart
                varianteId1={variantId1!}
                varianteId2={variantId2!}
                field="pantalla_pulgadas"
                label="Tamaño de Pantalla"
                value1={variant1.pantalla_pulgadas}
                value2={variant2.pantalla_pulgadas}
                formatValue={(v) => `${v}"`}
                better={getBetterPantallaPulgadas()}
                onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
              />
            )}

            {variant1.resolucion_ancho &&
              variant1.resolucion_alto &&
              variant2.resolucion_ancho &&
              variant2.resolucion_alto && (
                <DualComparisonChart
                  varianteId1={variantId1!}
                  varianteId2={variantId2!}
                  field="resolucion_pantalla"
                  label="Resolución de Pantalla"
                  value1={variant1.resolucion_ancho * variant1.resolucion_alto}
                  value2={variant2.resolucion_ancho * variant2.resolucion_alto}
                  formatValue={(v) => {
                    const isV1 =
                      v ===
                      variant1.resolucion_ancho! * variant1.resolucion_alto!;
                    const variant = isV1 ? variant1 : variant2;
                    return `${variant.resolucion_ancho} x ${
                      variant.resolucion_alto
                    } (${(v / 1000000).toFixed(2)}MP)`;
                  }}
                  better={getBetterResolucion()}
                  onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
                />
              )}

            {variant1.proteccion_pantalla_nombre &&
              variant2.proteccion_pantalla_nombre && (
                <DualComparisonChart
                  varianteId1={variantId1!}
                  varianteId2={variantId2!}
                  field="proteccion_pantalla"
                  label="Protección de Pantalla"
                  value1={variant1.proteccion_pantalla_nombre}
                  value2={variant2.proteccion_pantalla_nombre}
                  better={getBetterProteccionPantalla()}
                  onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
                />
              )}

            {variant1.tasa_refresco_hz && variant2.tasa_refresco_hz && (
              <DualComparisonChart
                varianteId1={variantId1!}
                varianteId2={variantId2!}
                field="tasa_refresco"
                label="Tasa de Refresco"
                value1={variant1.tasa_refresco_hz}
                value2={variant2.tasa_refresco_hz}
                formatValue={(v) => `${v}Hz`}
                better={getBetterTasaRefresco()}
                onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
              />
            )}

            {variant1.sistema_operativo_nombre &&
              variant2.sistema_operativo_nombre && (
                <DualComparisonChart
                  varianteId1={variantId1!}
                  varianteId2={variantId2!}
                  field="sistema_operativo"
                  label="Sistema Operativo"
                  value1={variant1.sistema_operativo_nombre}
                  value2={variant2.sistema_operativo_nombre}
                  formatValue={(v) => {
                    const isV1 = v === variant1.sistema_operativo_nombre;
                    const variant = isV1 ? variant1 : variant2;
                    return variant.so_version
                      ? `${v} ${variant.so_version}`
                      : v;
                  }}
                  better={getBetterSistemaOperativo()}
                  onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
                />
              )}

            {variant1.benchmark_antutu && variant2.benchmark_antutu && (
              <DualComparisonChart
                varianteId1={variantId1!}
                varianteId2={variantId2!}
                field="benchmark_antutu"
                label="Benchmark AnTuTu"
                value1={variant1.benchmark_antutu}
                value2={variant2.benchmark_antutu}
                formatValue={(v) => v.toLocaleString()}
                better={getBetterAntutu()}
                onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
              />
            )}

            {variant1.benchmark_geekbench && variant2.benchmark_geekbench && (
              <DualComparisonChart
                varianteId1={variantId1!}
                varianteId2={variantId2!}
                field="benchmark_geekbench"
                label="Benchmark Geekbench"
                value1={variant1.benchmark_geekbench}
                value2={variant2.benchmark_geekbench}
                formatValue={(v) => v.toLocaleString()}
                better={getBetterGeekbench()}
                onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
              />
            )}

            {variant1.ram_gb && variant2.ram_gb && (
              <DualComparisonChart
                varianteId1={variantId1!}
                varianteId2={variantId2!}
                field="ram"
                label="RAM"
                value1={variant1.ram_gb}
                value2={variant2.ram_gb}
                formatValue={(v) => `${v}GB`}
                better={getBetterRAM()}
                onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
              />
            )}

            {variant1.almacenamiento_gb && variant2.almacenamiento_gb && (
              <DualComparisonChart
                varianteId1={variantId1!}
                varianteId2={variantId2!}
                field="almacenamiento"
                label="Almacenamiento"
                value1={variant1.almacenamiento_gb}
                value2={variant2.almacenamiento_gb}
                formatValue={(v) => `${v}GB`}
                better={getBetterAlmacenamiento()}
                onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
              />
            )}

            <DualComparisonChart
              varianteId1={variantId1!}
              varianteId2={variantId2!}
              field="tiene_5g"
              label="5G"
              value1={variant1.tiene_5g ? "Sí" : "No"}
              value2={variant2.tiene_5g ? "Sí" : "No"}
              better={getBetter5G()}
              onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
            />

            <DualComparisonChart
              varianteId1={variantId1!}
              varianteId2={variantId2!}
              field="tiene_4g"
              label="4G"
              value1={variant1.tiene_4g ? "Sí" : "No"}
              value2={variant2.tiene_4g ? "Sí" : "No"}
              better={getBetter4G()}
              onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
            />

            {variant1.camara_principal_px_ancho &&
              variant1.camara_principal_px_alto &&
              variant2.camara_principal_px_ancho &&
              variant2.camara_principal_px_alto && (
                <DualComparisonChart
                  varianteId1={variantId1!}
                  varianteId2={variantId2!}
                  field="camara_principal"
                  label="Cámara Principal"
                  value1={
                    variant1.camara_principal_px_ancho *
                    variant1.camara_principal_px_alto
                  }
                  value2={
                    variant2.camara_principal_px_ancho *
                    variant2.camara_principal_px_alto
                  }
                  formatValue={(v) => {
                    const isV1 =
                      v ===
                      variant1.camara_principal_px_ancho! *
                        variant1.camara_principal_px_alto!;
                    const variant = isV1 ? variant1 : variant2;
                    return `${variant.camara_principal_px_ancho} x ${
                      variant.camara_principal_px_alto
                    } (${(v / 1000000).toFixed(1)}MP)`;
                  }}
                  better={getBetterCamaraPrincipal()}
                  onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
                />
              )}

            {variant1.camara_frontal_px_ancho &&
              variant1.camara_frontal_px_alto &&
              variant2.camara_frontal_px_ancho &&
              variant2.camara_frontal_px_alto && (
                <DualComparisonChart
                  varianteId1={variantId1!}
                  varianteId2={variantId2!}
                  field="camara_frontal"
                  label="Cámara Frontal"
                  value1={
                    variant1.camara_frontal_px_ancho *
                    variant1.camara_frontal_px_alto
                  }
                  value2={
                    variant2.camara_frontal_px_ancho *
                    variant2.camara_frontal_px_alto
                  }
                  formatValue={(v) => {
                    const isV1 =
                      v ===
                      variant1.camara_frontal_px_ancho! *
                        variant1.camara_frontal_px_alto!;
                    const variant = isV1 ? variant1 : variant2;
                    return `${variant.camara_frontal_px_ancho} x ${
                      variant.camara_frontal_px_alto
                    } (${(v / 1000000).toFixed(1)}MP)`;
                  }}
                  better={getBetterCamaraFrontal()}
                  onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
                />
              )}

            {variant1.bateria_capacidad_mah &&
              variant2.bateria_capacidad_mah && (
                <DualComparisonChart
                  varianteId1={variantId1!}
                  varianteId2={variantId2!}
                  field="bateria"
                  label="Capacidad de Batería"
                  value1={variant1.bateria_capacidad_mah}
                  value2={variant2.bateria_capacidad_mah}
                  formatValue={(v) => `${v}mAh`}
                  better={getBetterBateria()}
                  onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
                />
              )}

            {variant1.carga_rapida_watts && variant2.carga_rapida_watts && (
              <DualComparisonChart
                varianteId1={variantId1!}
                varianteId2={variantId2!}
                field="carga_watts"
                label="Carga Rápida"
                value1={variant1.carga_rapida_watts}
                value2={variant2.carga_rapida_watts}
                formatValue={(v) => `${v}W`}
                better={getBetterCargaRapida()}
                onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
              />
            )}
          </Paper>

          {/* Prices Side by Side */}
          <Paper sx={{ p: { xs: 2, sm: 3 } }}>
            <Typography variant="h6" gutterBottom sx={{ mb: 2 }}>
              Precios Actuales
            </Typography>
            {(() => {
              // Calculate global best price
              const allPrices = [
                ...(prices1?.precios_por_tienda || []).map((p) => ({
                  ...p,
                  variant: 1,
                })),
                ...(prices2?.precios_por_tienda || []).map((p) => ({
                  ...p,
                  variant: 2,
                })),
              ];
              const bestPrice =
                allPrices.length > 0
                  ? Math.min(...allPrices.map((p) => p.precio))
                  : null;

              // Determine which variant has better price overall
              const price1 = prices1?.precio_actual_min;
              const price2 = prices2?.precio_actual_min;
              let betterPrice: 1 | 2 | null = null;
              if (price1 && price2) {
                if (price1 < price2) betterPrice = 1;
                else if (price2 < price1) betterPrice = 2;
              }

              return (
                <Box
                  sx={{
                    display: "grid",
                    gridTemplateColumns: { xs: "1fr", md: "1fr 1fr" },
                    gap: 3,
                  }}
                >
                  {/* Prices 1 */}
                  <Box>
                    <Box
                      sx={{
                        display: "flex",
                        alignItems: "center",
                        gap: 1,
                        mb: 1,
                      }}
                    >
                      <Typography variant="subtitle2" color="text.secondary">
                        {variant1.celular_nombre}
                      </Typography>
                      {betterPrice === 1 && (
                        <CheckCircle color="success" fontSize="small" />
                      )}
                    </Box>
                    {prices1?.precios_por_tienda &&
                    prices1.precios_por_tienda.length > 0 ? (
                      <Stack spacing={2}>
                        {prices1.precios_por_tienda.map((precio) => {
                          const productName =
                            precio.nombre_producto ||
                            `${variant1.celular_nombre}`;
                          const isBestPrice =
                            bestPrice !== null && precio.precio === bestPrice;

                          const chart = priceCharts1.find(
                            (c) =>
                              c.tienda === precio.tienda &&
                              c.nombre_tienda_vendedora ===
                                precio.nombre_tienda_vendedora
                          );

                          const handleViewChart = (e: React.MouseEvent) => {
                            e.preventDefault();
                            e.stopPropagation();
                            if (chart) {
                              setSelectedChart(chart);
                              setChartDialogOpen(true);
                            }
                          };

                          return (
                            <Box
                              key={precio.id}
                              sx={{
                                position: "relative",
                                display: "flex",
                                flexDirection: { xs: "column", sm: "row" },
                                alignItems: { xs: "center", sm: "center" },
                                gap: 2,
                                p: 2,
                                border: "1px solid",
                                borderColor: isBestPrice
                                  ? "success.main"
                                  : "divider",
                                borderRadius: 2,
                                transition: "all 0.2s",
                              }}
                            >
                              {/* Best Price Badge */}
                              {isBestPrice && (
                                <Chip
                                  label="Mejor Precio"
                                  color="success"
                                  size="small"
                                  sx={{
                                    position: "absolute",
                                    top: 8,
                                    right: 8,
                                    fontWeight: 600,
                                  }}
                                />
                              )}

                              {/* Store Logo */}
                              {precio.imagen_url && (
                                <Avatar
                                  src={precio.imagen_url}
                                  alt={precio.tienda}
                                  sx={{
                                    width: { xs: 60, sm: 80 },
                                    height: { xs: 60, sm: 80 },
                                    border: "1px solid",
                                    borderColor: "divider",
                                  }}
                                  variant="rounded"
                                />
                              )}

                              {/* Product Info */}
                              <Box
                                sx={{
                                  flexGrow: 1,
                                  textAlign: { xs: "center", sm: "left" },
                                  width: { xs: "100%", sm: "auto" },
                                }}
                              >
                                <Typography
                                  variant="subtitle2"
                                  color="text.secondary"
                                  gutterBottom
                                >
                                  {precio.tienda}
                                  {precio.nombre_tienda_vendedora && (
                                    <> • {precio.nombre_tienda_vendedora}</>
                                  )}
                                </Typography>
                                <Typography
                                  variant="body1"
                                  sx={{ fontWeight: 500 }}
                                >
                                  {productName}
                                </Typography>

                                {/* Action Buttons */}
                                <Stack
                                  direction="row"
                                  spacing={1}
                                  sx={{
                                    mt: 1.5,
                                    justifyContent: {
                                      xs: "center",
                                      sm: "flex-start",
                                    },
                                  }}
                                >
                                  <Button
                                    variant="outlined"
                                    size="small"
                                    href={precio.url_producto}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    sx={{ textTransform: "none" }}
                                  >
                                    Ir a la tienda
                                  </Button>
                                  {chart && (
                                    <Button
                                      variant="contained"
                                      size="small"
                                      startIcon={<ShowChart />}
                                      onClick={handleViewChart}
                                      sx={{ textTransform: "none" }}
                                    >
                                      Ver historial
                                    </Button>
                                  )}
                                </Stack>
                              </Box>

                              {/* Price */}
                              <Box
                                sx={{
                                  textAlign: { xs: "center", sm: "right" },
                                  minWidth: { sm: 150 },
                                }}
                              >
                                <Typography
                                  variant="h5"
                                  color="primary"
                                  sx={{ fontWeight: 600 }}
                                >
                                  {precio.precio_texto ||
                                    formatPrice(precio.precio)}
                                </Typography>
                                <Typography
                                  variant="caption"
                                  color="text.secondary"
                                >
                                  {new Date(
                                    precio.fecha_scraping
                                  ).toLocaleDateString("es-AR", {
                                    year: "numeric",
                                    month: "2-digit",
                                    day: "2-digit",
                                  })}
                                </Typography>
                              </Box>
                            </Box>
                          );
                        })}
                      </Stack>
                    ) : (
                      <Typography color="text.secondary">
                        No hay precios disponibles
                      </Typography>
                    )}
                  </Box>

                  {/* Prices 2 */}
                  <Box>
                    <Box
                      sx={{
                        display: "flex",
                        alignItems: "center",
                        gap: 1,
                        mb: 1,
                      }}
                    >
                      <Typography variant="subtitle2" color="text.secondary">
                        {variant2.celular_nombre}
                      </Typography>
                      {betterPrice === 2 && (
                        <CheckCircle color="success" fontSize="small" />
                      )}
                    </Box>
                    {prices2?.precios_por_tienda &&
                    prices2.precios_por_tienda.length > 0 ? (
                      <Stack spacing={2}>
                        {prices2.precios_por_tienda.map((precio) => {
                          const productName =
                            precio.nombre_producto ||
                            `${variant2.celular_nombre}`;
                          const isBestPrice =
                            bestPrice !== null && precio.precio === bestPrice;

                          const chart = priceCharts2.find(
                            (c) =>
                              c.tienda === precio.tienda &&
                              c.nombre_tienda_vendedora ===
                                precio.nombre_tienda_vendedora
                          );

                          const handleViewChart = (e: React.MouseEvent) => {
                            e.preventDefault();
                            e.stopPropagation();
                            if (chart) {
                              setSelectedChart(chart);
                              setChartDialogOpen(true);
                            }
                          };

                          return (
                            <Box
                              key={precio.id}
                              sx={{
                                position: "relative",
                                display: "flex",
                                flexDirection: { xs: "column", sm: "row" },
                                alignItems: { xs: "center", sm: "center" },
                                gap: 2,
                                p: 2,
                                border: "1px solid",
                                borderColor: isBestPrice
                                  ? "success.main"
                                  : "divider",
                                borderRadius: 2,
                                transition: "all 0.2s",
                              }}
                            >
                              {/* Best Price Badge */}
                              {isBestPrice && (
                                <Chip
                                  label="Mejor Precio"
                                  color="success"
                                  size="small"
                                  sx={{
                                    position: "absolute",
                                    top: 8,
                                    right: 8,
                                    fontWeight: 600,
                                  }}
                                />
                              )}

                              {/* Store Logo */}
                              {precio.imagen_url && (
                                <Avatar
                                  src={precio.imagen_url}
                                  alt={precio.tienda}
                                  sx={{
                                    width: { xs: 60, sm: 80 },
                                    height: { xs: 60, sm: 80 },
                                    border: "1px solid",
                                    borderColor: "divider",
                                  }}
                                  variant="rounded"
                                />
                              )}

                              {/* Product Info */}
                              <Box
                                sx={{
                                  flexGrow: 1,
                                  textAlign: { xs: "center", sm: "left" },
                                  width: { xs: "100%", sm: "auto" },
                                }}
                              >
                                <Typography
                                  variant="subtitle2"
                                  color="text.secondary"
                                  gutterBottom
                                >
                                  {precio.tienda}
                                  {precio.nombre_tienda_vendedora && (
                                    <> • {precio.nombre_tienda_vendedora}</>
                                  )}
                                </Typography>
                                <Typography
                                  variant="body1"
                                  sx={{ fontWeight: 500 }}
                                >
                                  {productName}
                                </Typography>

                                {/* Action Buttons */}
                                <Stack
                                  direction="row"
                                  spacing={1}
                                  sx={{
                                    mt: 1.5,
                                    justifyContent: {
                                      xs: "center",
                                      sm: "flex-start",
                                    },
                                  }}
                                >
                                  <Button
                                    variant="outlined"
                                    size="small"
                                    href={precio.url_producto}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    sx={{ textTransform: "none" }}
                                  >
                                    Ir a la tienda
                                  </Button>
                                  {chart && (
                                    <Button
                                      variant="contained"
                                      size="small"
                                      startIcon={<ShowChart />}
                                      onClick={handleViewChart}
                                      sx={{ textTransform: "none" }}
                                    >
                                      Ver historial
                                    </Button>
                                  )}
                                </Stack>
                              </Box>

                              {/* Price */}
                              <Box
                                sx={{
                                  textAlign: { xs: "center", sm: "right" },
                                  minWidth: { sm: 150 },
                                }}
                              >
                                <Typography
                                  variant="h5"
                                  color="primary"
                                  sx={{ fontWeight: 600 }}
                                >
                                  {precio.precio_texto ||
                                    formatPrice(precio.precio)}
                                </Typography>
                                <Typography
                                  variant="caption"
                                  color="text.secondary"
                                >
                                  {new Date(
                                    precio.fecha_scraping
                                  ).toLocaleDateString("es-AR", {
                                    year: "numeric",
                                    month: "2-digit",
                                    day: "2-digit",
                                  })}
                                </Typography>
                              </Box>
                            </Box>
                          );
                        })}
                      </Stack>
                    ) : (
                      <Typography color="text.secondary">
                        No hay precios disponibles
                      </Typography>
                    )}
                  </Box>
                </Box>
              );
            })()}
          </Paper>
        </Stack>
      )}

      {/* Chart Dialog */}
      {selectedChart && (
        <Dialog
          open={chartDialogOpen}
          onClose={() => setChartDialogOpen(false)}
          maxWidth="lg"
          fullWidth
        >
          <DialogContent>
            <Box sx={{ textAlign: "center" }}>
              <img
                src={selectedChart.image}
                alt={`Gráfico de ${selectedChart.tienda}`}
                style={{ maxWidth: "100%", height: "auto", cursor: "pointer" }}
                onClick={() => {
                  setFullscreenImage(selectedChart.image);
                  setChartDialogOpen(false);
                }}
              />
            </Box>
          </DialogContent>
        </Dialog>
      )}

      {/* Fullscreen Image Dialog */}
      <Dialog
        open={!!fullscreenImage}
        onClose={() => setFullscreenImage(null)}
        maxWidth={false}
        PaperProps={{
          sx: {
            backgroundColor: "rgba(0, 0, 0, 0.9)",
            boxShadow: "none",
          },
        }}
      >
        <IconButton
          onClick={() => setFullscreenImage(null)}
          sx={{
            position: "absolute",
            right: 8,
            top: 8,
            color: "white",
            backgroundColor: "rgba(255, 255, 255, 0.1)",
            "&:hover": {
              backgroundColor: "rgba(255, 255, 255, 0.2)",
            },
          }}
        >
          <Close />
        </IconButton>
        <DialogContent sx={{ p: 0, overflow: "hidden" }}>
          {fullscreenImage && (
            <img
              src={fullscreenImage}
              alt="Imagen en pantalla completa"
              style={{
                maxWidth: "95vw",
                maxHeight: "95vh",
                width: "auto",
                height: "auto",
                display: "block",
              }}
            />
          )}
        </DialogContent>
      </Dialog>
    </Container>
  );
};

export default ComparePage;
