import { useState, useEffect } from "react";
import {
  Container,
  Paper,
  Typography,
  Box,
  Chip,
  Table,
  TableBody,
  TableRow,
  TableCell,
  CircularProgress,
  Alert,
  Tabs,
  Tab,
  IconButton,
  Stack,
  Dialog,
  DialogContent,
  Avatar,
  Button,
} from "@mui/material";
import {
  Favorite,
  FavoriteBorder,
  ShowChart,
  Memory,
  Storage,
  BatteryFull,
  Close,
  CompareArrows,
  NetworkCell,
} from "@mui/icons-material";
import { useParams, useNavigate } from "react-router-dom";
import { apiService } from "../services/api";
import { useAuth } from "../contexts/AuthContext";
import { RatingStars } from "../components/common/RatingStars";
import { ReviewList } from "../components/review/ReviewList";
import { ReviewForm } from "../components/review/ReviewForm";
import { ComparisonChart } from "../components/phone/ComparisonChart";
import type {
  VarianteCompleta,
  ResumenPrecios,
  Reseña,
  Puntaje,
  PuntajeUsuario,
  ProductChartResponse,
} from "../types";

export const PhoneDetailPage = () => {
  const { varianteId } = useParams<{ varianteId: string }>();
  const navigate = useNavigate();
  const { isAuthenticated, user } = useAuth();

  const [variant, setVariant] = useState<VarianteCompleta | null>(null);
  const [prices, setPrices] = useState<ResumenPrecios | null>(null);
  const [reviews, setReviews] = useState<Reseña[]>([]);
  const [rating, setRating] = useState<Puntaje | null>(null);
  const [userRating, setUserRating] = useState<PuntajeUsuario | null>(null);
  const [priceCharts, setPriceCharts] = useState<ProductChartResponse[]>([]);
  const [selectedChart, setSelectedChart] =
    useState<ProductChartResponse | null>(null);
  const [chartDialogOpen, setChartDialogOpen] = useState(false);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [activeTab, setActiveTab] = useState(0);
  const [isFavorite, setIsFavorite] = useState(false);
  const [favoritoId, setFavoritoId] = useState<number | null>(null);
  const [fullscreenImage, setFullscreenImage] = useState<string | null>(null);

  const fetchData = async () => {
    if (!varianteId) return;

    setLoading(true);
    setError("");

    try {
      const [variantData, pricesData, reviewsData, ratingData] =
        await Promise.all([
          apiService.getVarianteById(Number(varianteId)),
          apiService.getPreciosVariante(Number(varianteId)),
          apiService.getReseñasVariante(Number(varianteId)),
          apiService.getPuntajeVariante(Number(varianteId)),
        ]);

      setVariant(variantData);
      setPrices(pricesData);
      setReviews(reviewsData);
      setRating(ratingData);

      // Fetch price history charts (one per product)
      try {
        const chartsData = await apiService.getGraficosPrecioHistoricoProductos(
          Number(varianteId)
        );
        setPriceCharts(chartsData.charts);
      } catch (err) {
        console.error("Error fetching charts:", err);
      }

      // Fetch user rating and favorite status if authenticated
      if (isAuthenticated) {
        try {
          const userRatingData = await apiService.getMiPuntaje(
            Number(varianteId)
          );
          setUserRating(userRatingData);
        } catch (err) {
          console.error("Error fetching user rating:", err);
        }

        // Check if this variant is in user's favorites
        try {
          const favoritos = await apiService.getFavoritos();
          const favorito = favoritos.find(
            (f) => f.variante_id === Number(varianteId)
          );
          if (favorito) {
            setIsFavorite(true);
            setFavoritoId(favorito.id);
          } else {
            setIsFavorite(false);
            setFavoritoId(null);
          }
        } catch (err) {
          console.error("Error fetching favorites:", err);
        }
      }
    } catch (err: any) {
      setError("Error al cargar los detalles del teléfono");
      console.error("Error fetching phone details:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();

    // Reset favorite state when user logs out
    if (!isAuthenticated) {
      setIsFavorite(false);
      setFavoritoId(null);
    }
  }, [varianteId, isAuthenticated]);

  const handleRatingChange = async (value: number) => {
    if (!isAuthenticated || !varianteId) {
      navigate("/login");
      return;
    }

    try {
      await apiService.createOrUpdatePuntaje({
        variante_id: Number(varianteId),
        puntaje: value,
      });
      // Refresh rating data
      const newRating = await apiService.getPuntajeVariante(Number(varianteId));
      setRating(newRating);
      const newUserRating = await apiService.getMiPuntaje(Number(varianteId));
      setUserRating(newUserRating);
    } catch (err) {
      console.error("Error saving rating:", err);
    }
  };

  const handleToggleFavorite = async () => {
    if (!isAuthenticated) {
      navigate("/login");
      return;
    }

    try {
      if (isFavorite && favoritoId) {
        // Remove from favorites
        await apiService.removeFavorito(favoritoId);
        setIsFavorite(false);
        setFavoritoId(null);
      } else {
        // Add to favorites
        const nuevoFavorito = await apiService.addFavorito({
          variante_id: Number(varianteId),
        });
        setIsFavorite(true);
        setFavoritoId(nuevoFavorito.id);
      }
    } catch (err: any) {
      console.error("Error toggling favorite:", err);
      // If error is "already in favorites", fetch the list to get the ID
      if (err.response?.status === 400) {
        try {
          const favoritos = await apiService.getFavoritos();
          const favorito = favoritos.find(
            (f) => f.variante_id === Number(varianteId)
          );
          if (favorito) {
            setIsFavorite(true);
            setFavoritoId(favorito.id);
          }
        } catch (fetchErr) {
          console.error("Error fetching favorites after 400:", fetchErr);
        }
      }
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

  if (loading) {
    return (
      <Container
        maxWidth="lg"
        sx={{ mt: 4, display: "flex", justifyContent: "center" }}
      >
        <CircularProgress />
      </Container>
    );
  }

  if (error || !variant) {
    return (
      <Container maxWidth="lg" sx={{ mt: 4 }}>
        <Alert severity="error">{error || "Teléfono no encontrado"}</Alert>
      </Container>
    );
  }

  return (
    <Container
      maxWidth="lg"
      sx={{ mt: { xs: 2, md: 4 }, mb: { xs: 2, md: 4 }, px: { xs: 2, sm: 3 } }}
    >
      <Stack spacing={3}>
        {/* Header */}
        <Paper sx={{ p: { xs: 2, sm: 3 } }}>
          <Box
            sx={{
              display: "flex",
              flexDirection: { xs: "column", md: "row" },
              gap: 3,
              alignItems: { xs: "center", md: "start" },
            }}
          >
            {/* Phone Image */}
            {variant.imagen_url && (
              <Box
                component="img"
                src={variant.imagen_url}
                alt={`${variant.marca} ${variant.celular_nombre}`}
                sx={{
                  width: { xs: "100%", sm: 250 },
                  height: { xs: "auto", sm: 250 },
                  maxWidth: 250,
                  objectFit: "contain",
                  backgroundColor: "#ffffffff",
                  borderRadius: 2,
                  p: 2,
                }}
              />
            )}

            {/* Phone Info */}
            <Box sx={{ flexGrow: 1, width: { xs: "100%", md: "auto" } }}>
              <Box
                sx={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "start",
                  gap: 1,
                }}
              >
                <Box sx={{ flexGrow: 1, minWidth: 0 }}>
                  <Typography
                    variant="h4"
                    component="h1"
                    gutterBottom
                    sx={{ fontSize: { xs: "1.5rem", sm: "2.125rem" } }}
                  >
                    {variant.marca} {variant.celular_nombre}
                  </Typography>
                  {variant.modelo && (
                    <Typography
                      variant="h6"
                      color="text.secondary"
                      sx={{ fontSize: { xs: "1rem", sm: "1.25rem" } }}
                    >
                      {variant.modelo}
                    </Typography>
                  )}
                </Box>
                <IconButton
                  onClick={handleToggleFavorite}
                  color="error"
                  size="large"
                  sx={{ flexShrink: 0 }}
                >
                  {isFavorite ? <Favorite /> : <FavoriteBorder />}
                </IconButton>
              </Box>

              <Box sx={{ mt: 2, display: "flex", gap: 1, flexWrap: "wrap" }}>
                {variant.ram_gb && (
                  <Chip icon={<Memory />} label={`${variant.ram_gb}GB RAM`} />
                )}
                {variant.almacenamiento_gb && (
                  <Chip
                    icon={<Storage />}
                    label={`${variant.almacenamiento_gb}GB`}
                  />
                )}
                {variant.bateria_capacidad_mah && (
                  <Chip
                    icon={<BatteryFull />}
                    label={`${variant.bateria_capacidad_mah}mAh`}
                  />
                )}
                {variant.tiene_5g && <Chip icon={<NetworkCell />} label="5G" />}
              </Box>

              <Box sx={{ mt: 3 }}>
                {isAuthenticated && (
                  <Box sx={{ mb: 2 }}>
                    <Typography variant="body2" fontWeight={600} gutterBottom>
                      Tu calificación:
                    </Typography>
                    <RatingStars
                      value={userRating?.puntaje || 0}
                      readOnly={false}
                      showCount={false}
                      onChange={handleRatingChange}
                    />
                  </Box>
                )}
                {rating && (
                  <Box>
                    <Typography variant="body2" fontWeight={600} gutterBottom>
                      Calificación Usuarios
                    </Typography>
                    <RatingStars
                      value={rating.puntaje_promedio}
                      total={rating.total_puntajes}
                      showCount={true}
                    />
                  </Box>
                )}

                <Button
                  variant="contained"
                  color="primary"
                  startIcon={<CompareArrows />}
                  onClick={() => navigate(`/compare?variantId=${varianteId}`)}
                  fullWidth
                  sx={{ mt: 3 }}
                >
                  Comparar con otros celulares
                </Button>
              </Box>
            </Box>
          </Box>
        </Paper>

        {/* Specifications */}
        <Paper sx={{ p: 3 }}>
          <Typography variant="h6" gutterBottom>
            Especificaciones Técnicas
          </Typography>

          {/* Campos solo mostrar */}
          <Box sx={{ mb: 3 }}>
            <Typography variant="subtitle2" color="text.secondary" gutterBottom>
              Información General
            </Typography>
            <Table size="small">
              <TableBody>
                {variant.modelo && (
                  <TableRow>
                    <TableCell>
                      <strong>Modelo</strong>
                    </TableCell>
                    <TableCell>{variant.modelo}</TableCell>
                  </TableRow>
                )}
                {variant.otros_nombres && (
                  <TableRow>
                    <TableCell>
                      <strong>Otros Nombres</strong>
                    </TableCell>
                    <TableCell>{variant.otros_nombres}</TableCell>
                  </TableRow>
                )}
                {variant.chipset && (
                  <TableRow>
                    <TableCell>
                      <strong>Chipset</strong>
                    </TableCell>
                    <TableCell>{variant.chipset}</TableCell>
                  </TableRow>
                )}
                {variant.cpu && (
                  <TableRow>
                    <TableCell>
                      <strong>CPU</strong>
                    </TableCell>
                    <TableCell>{variant.cpu}</TableCell>
                  </TableRow>
                )}
                {variant.gpu && (
                  <TableRow>
                    <TableCell>
                      <strong>GPU</strong>
                    </TableCell>
                    <TableCell>{variant.gpu}</TableCell>
                  </TableRow>
                )}
                {variant.url && (
                  <TableRow>
                    <TableCell>
                      <strong>Más Información</strong>
                    </TableCell>
                    <TableCell>
                      <a
                        href={variant.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        style={{ color: "#0e7db0ff", textDecoration: "none" }}
                      >
                        Ver en TíoMóvil
                      </a>
                    </TableCell>
                  </TableRow>
                )}
                {variant.updated_at && (
                  <TableRow>
                    <TableCell>
                      <strong>Fecha de Scraping</strong>
                    </TableCell>
                    <TableCell>
                      {new Date(variant.updated_at).toLocaleDateString(
                        "es-AR",
                        {
                          year: "numeric",
                          month: "long",
                          day: "numeric",
                          hour: "2-digit",
                          minute: "2-digit",
                        }
                      )}
                    </TableCell>
                  </TableRow>
                )}
              </TableBody>
            </Table>
          </Box>

          {/* Campos con gráfico comparativo */}
          <Box>
            <Typography
              variant="subtitle2"
              color="text.secondary"
              gutterBottom
              sx={{ mb: 1 }}
            >
              Información Detallada
            </Typography>

            {variant.fecha_lanzamiento && (
              <ComparisonChart
                varianteId={Number(varianteId)}
                field="fecha_lanzamiento"
                label="Fecha de Lanzamiento"
                value={variant.fecha_lanzamiento}
                formatValue={(v) => new Date(v).toLocaleDateString("es-AR")}
                onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
              />
            )}

            {variant.certificado_ip_nombre && (
              <ComparisonChart
                varianteId={Number(varianteId)}
                field="certificado_ip"
                label="Certificado IP"
                value={variant.certificado_ip_nombre}
                onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
              />
            )}

            {variant.tipo_pantalla_nombre && (
              <ComparisonChart
                varianteId={Number(varianteId)}
                field="tipo_pantalla"
                label="Tipo de Pantalla"
                value={variant.tipo_pantalla_nombre}
                onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
              />
            )}

            {variant.pantalla_pulgadas && (
              <ComparisonChart
                varianteId={Number(varianteId)}
                field="pantalla_pulgadas"
                label="Tamaño de Pantalla"
                value={variant.pantalla_pulgadas}
                formatValue={(v) => `${v}"`}
                onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
              />
            )}

            {variant.resolucion_ancho && variant.resolucion_alto && (
              <ComparisonChart
                varianteId={Number(varianteId)}
                field="resolucion_pantalla"
                label="Resolución de Pantalla"
                value={variant.resolucion_ancho * variant.resolucion_alto}
                formatValue={() =>
                  `${variant.resolucion_ancho} x ${variant.resolucion_alto} (${(
                    (variant.resolucion_ancho! * variant.resolucion_alto!) /
                    1000000
                  ).toFixed(2)}MP)`
                }
                onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
              />
            )}

            {variant.proteccion_pantalla_nombre && (
              <ComparisonChart
                varianteId={Number(varianteId)}
                field="proteccion_pantalla"
                label="Protección de Pantalla"
                value={variant.proteccion_pantalla_nombre}
                onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
              />
            )}

            {variant.tasa_refresco_hz && (
              <ComparisonChart
                varianteId={Number(varianteId)}
                field="tasa_refresco"
                label="Tasa de Refresco"
                value={variant.tasa_refresco_hz}
                formatValue={(v) => `${v}Hz`}
                onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
              />
            )}

            {variant.sistema_operativo_nombre && (
              <ComparisonChart
                varianteId={Number(varianteId)}
                field="sistema_operativo"
                label="Sistema Operativo"
                value={variant.sistema_operativo_nombre}
                formatValue={(v) =>
                  variant.so_version ? `${v} ${variant.so_version}` : v
                }
                onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
              />
            )}

            {variant.benchmark_antutu && (
              <ComparisonChart
                varianteId={Number(varianteId)}
                field="benchmark_antutu"
                label="Benchmark AnTuTu"
                value={variant.benchmark_antutu}
                formatValue={(v) => v.toLocaleString()}
                onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
              />
            )}

            {variant.benchmark_geekbench && (
              <ComparisonChart
                varianteId={Number(varianteId)}
                field="benchmark_geekbench"
                label="Benchmark Geekbench"
                value={variant.benchmark_geekbench}
                formatValue={(v) => v.toLocaleString()}
                onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
              />
            )}

            {variant.ram_gb && (
              <ComparisonChart
                varianteId={Number(varianteId)}
                field="ram"
                label="RAM"
                value={variant.ram_gb}
                formatValue={(v) => `${v}GB`}
                onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
              />
            )}

            {variant.almacenamiento_gb && (
              <ComparisonChart
                varianteId={Number(varianteId)}
                field="almacenamiento"
                label="Almacenamiento"
                value={variant.almacenamiento_gb}
                formatValue={(v) => `${v}GB`}
                onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
              />
            )}

            <ComparisonChart
              varianteId={Number(varianteId)}
              field="tiene_5g"
              label="5G"
              value={variant.tiene_5g ? "Sí" : "No"}
              onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
            />

            <ComparisonChart
              varianteId={Number(varianteId)}
              field="tiene_4g"
              label="4G"
              value={variant.tiene_4g ? "Sí" : "No"}
              onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
            />

            <ComparisonChart
              varianteId={Number(varianteId)}
              field="tiene_3g"
              label="3G"
              value={variant.tiene_3g ? "Sí" : "No"}
              onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
            />

            <ComparisonChart
              varianteId={Number(varianteId)}
              field="tiene_2g"
              label="2G"
              value={variant.tiene_2g ? "Sí" : "No"}
              onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
            />

            {variant.camara_principal_px_ancho &&
              variant.camara_principal_px_alto && (
                <ComparisonChart
                  varianteId={Number(varianteId)}
                  field="camara_principal"
                  label="Cámara Principal"
                  value={
                    variant.camara_principal_px_ancho *
                    variant.camara_principal_px_alto
                  }
                  formatValue={() =>
                    `${variant.camara_principal_px_ancho} x ${
                      variant.camara_principal_px_alto
                    } (${(
                      (variant.camara_principal_px_ancho! *
                        variant.camara_principal_px_alto!) /
                      1000000
                    ).toFixed(1)}MP)`
                  }
                  onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
                />
              )}

            {variant.camara_frontal_px_ancho &&
              variant.camara_frontal_px_alto && (
                <ComparisonChart
                  varianteId={Number(varianteId)}
                  field="camara_frontal"
                  label="Cámara Frontal"
                  value={
                    variant.camara_frontal_px_ancho *
                    variant.camara_frontal_px_alto
                  }
                  formatValue={() =>
                    `${variant.camara_frontal_px_ancho} x ${
                      variant.camara_frontal_px_alto
                    } (${(
                      (variant.camara_frontal_px_ancho! *
                        variant.camara_frontal_px_alto!) /
                      1000000
                    ).toFixed(1)}MP)`
                  }
                  onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
                />
              )}

            {variant.bateria_capacidad_mah && (
              <ComparisonChart
                varianteId={Number(varianteId)}
                field="bateria"
                label="Capacidad de Batería"
                value={variant.bateria_capacidad_mah}
                formatValue={(v) => `${v}mAh`}
                onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
              />
            )}

            {variant.carga_rapida_watts && (
              <ComparisonChart
                varianteId={Number(varianteId)}
                field="carga_watts"
                label="Carga Rápida"
                value={variant.carga_rapida_watts}
                formatValue={(v) => `${v}W`}
                onImageClick={(imageUrl) => setFullscreenImage(imageUrl)}
              />
            )}
          </Box>
        </Paper>

        {/* Prices */}
        <Paper sx={{ p: { xs: 2, sm: 3 } }}>
          <Typography variant="h6" gutterBottom>
            Precios Actuales
          </Typography>
          {prices?.precios_por_tienda &&
          prices.precios_por_tienda.length > 0 ? (
            <Box sx={{ display: "flex", flexDirection: "column", gap: 2 }}>
              {prices.precios_por_tienda.map((precio, index) => {
                const productName =
                  precio.nombre_producto ||
                  `${variant.marca} ${variant.celular_nombre}`;
                const isBestPrice = index === 0;

                // Find corresponding chart for this product
                const chart = priceCharts.find(
                  (c) =>
                    c.tienda === precio.tienda &&
                    c.nombre_tienda_vendedora === precio.nombre_tienda_vendedora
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
                      borderColor: isBestPrice ? "success.main" : "divider",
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
                      <Typography variant="body1" sx={{ fontWeight: 500 }}>
                        {productName}
                      </Typography>

                      {/* Action Buttons */}
                      <Stack direction="row" spacing={1} sx={{ mt: 1.5 }}>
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
                        {precio.precio_texto || formatPrice(precio.precio)}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        {new Date(precio.fecha_scraping).toLocaleDateString(
                          "es-AR",
                          {
                            year: "numeric",
                            month: "2-digit",
                            day: "2-digit",
                          }
                        )}
                      </Typography>
                    </Box>
                  </Box>
                );
              })}
            </Box>
          ) : (
            <Typography color="text.secondary">
              No hay precios disponibles actualmente
            </Typography>
          )}
        </Paper>

        {/* Reviews */}
        <Box>
          <Tabs value={activeTab} onChange={(_, v) => setActiveTab(v)}>
            <Tab label={`Reseñas (${reviews.length})`} />
            {isAuthenticated && <Tab label="Escribir Reseña" />}
          </Tabs>

          <Box sx={{ mt: 2 }}>
            {activeTab === 0 && (
              <ReviewList
                reviews={reviews}
                currentUserId={user?.id}
                onReviewUpdated={fetchData}
              />
            )}
            {activeTab === 1 && isAuthenticated && (
              <ReviewForm
                varianteId={Number(varianteId)}
                onSuccess={() => {
                  setActiveTab(0);
                  fetchData();
                }}
              />
            )}
          </Box>
        </Box>
      </Stack>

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

      {/* Price Chart Dialog */}
      <Dialog
        open={chartDialogOpen}
        onClose={() => setChartDialogOpen(false)}
        maxWidth="md"
        fullWidth
        PaperProps={{
          sx: {
            backgroundColor: "background.paper",
          },
        }}
      >
        <Box
          sx={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            p: 2,
            borderBottom: "1px solid",
            borderColor: "divider",
          }}
        >
          <Typography variant="h6" component="div">
            Historial de Precios - {selectedChart?.tienda}
            {selectedChart?.nombre_tienda_vendedora &&
              ` (${selectedChart.nombre_tienda_vendedora})`}
          </Typography>
          <IconButton onClick={() => setChartDialogOpen(false)} size="small">
            <Close />
          </IconButton>
        </Box>
        <DialogContent sx={{ p: 3 }}>
          {selectedChart && (
            <Box sx={{ textAlign: "center" }}>
              <img
                src={selectedChart.image}
                alt={`Historial de precios - ${selectedChart.tienda}`}
                style={{
                  maxWidth: "100%",
                  height: "auto",
                  cursor: "pointer",
                }}
                onClick={() => {
                  setFullscreenImage(selectedChart.image);
                  setChartDialogOpen(false);
                }}
              />
            </Box>
          )}
        </DialogContent>
      </Dialog>
    </Container>
  );
};
