import { useState, useEffect } from "react";
import {
  Container,
  Paper,
  Typography,
  Box,
  Tabs,
  Tab,
  Card,
  CardContent,
  CardActions,
  CardMedia,
  Button,
  IconButton,
  Alert,
  CircularProgress,
  Divider,
  Stack,
} from "@mui/material";
import {
  Favorite,
  Delete,
  Visibility,
  AccountCircle,
  RateReview,
} from "@mui/icons-material";
import { useNavigate } from "react-router-dom";
import { apiService } from "../services/api";
import { useAuth } from "../contexts/AuthContext";
import type { Favorito, Reseña } from "../types";

export const ProfilePage = () => {
  const navigate = useNavigate();
  const { user, isAuthenticated } = useAuth();
  const [activeTab, setActiveTab] = useState(0);
  const [favorites, setFavorites] = useState<Favorito[]>([]);
  const [reviews, setReviews] = useState<Reseña[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!isAuthenticated) {
      navigate("/login");
      return;
    }
    fetchData();
  }, [isAuthenticated]);

  const fetchData = async () => {
    setLoading(true);
    setError("");

    try {
      const [favoritesData, reviewsData] = await Promise.all([
        apiService.getFavoritos(),
        apiService.getMisReseñas(),
      ]);

      setFavorites(favoritesData);
      setReviews(reviewsData);
    } catch (err: any) {
      setError("Error al cargar tus datos");
      console.error("Error fetching profile data:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleRemoveFavorite = async (id: number) => {
    try {
      await apiService.removeFavorito(id);
      setFavorites(favorites.filter((f) => f.id !== id));
    } catch (err) {
      console.error("Error removing favorite:", err);
    }
  };

  const handleDeleteReview = async (id: number) => {
    if (!confirm("¿Estás seguro de que quieres eliminar esta reseña?")) {
      return;
    }

    try {
      await apiService.deleteReseña(id);
      setReviews(reviews.filter((r) => r.id !== id));
    } catch (err) {
      console.error("Error deleting review:", err);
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

  if (!isAuthenticated) {
    return null;
  }

  return (
    <Container maxWidth="lg" sx={{ mt: 4, mb: 4 }}>
      <Paper sx={{ p: 3, mb: 3 }}>
        <Box sx={{ display: "flex", alignItems: "center", mb: 2 }}>
          <AccountCircle sx={{ fontSize: 50, mr: 2, color: "primary.main" }} />
          <Box>
            <Typography variant="h4" component="h1">
              Mi Perfil
            </Typography>
            <Typography variant="body1" color="text.secondary">
              {user?.nombre_usuario}
            </Typography>
            {user?.nombre_completo && (
              <Typography variant="body2" color="text.secondary">
                {user.nombre_completo}
              </Typography>
            )}
          </Box>
        </Box>
      </Paper>

      <Tabs
        value={activeTab}
        onChange={(_, v) => setActiveTab(v)}
        sx={{ mb: 3 }}
      >
        <Tab icon={<Favorite />} label={`Favoritos (${favorites.length})`} />
        <Tab icon={<RateReview />} label={`Mis Reseñas (${reviews.length})`} />
      </Tabs>

      {error && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {error}
        </Alert>
      )}

      {loading ? (
        <Box sx={{ display: "flex", justifyContent: "center", py: 8 }}>
          <CircularProgress />
        </Box>
      ) : (
        <>
          {/* Favorites Tab */}
          {activeTab === 0 && (
            <>
              {favorites.length === 0 ? (
                <Alert severity="info">
                  No tienes favoritos todavía. Explora nuestro catálogo y agrega
                  tus teléfonos favoritos.
                </Alert>
              ) : (
                <Box
                  sx={{
                    display: "grid",
                    gridTemplateColumns: {
                      xs: "1fr",
                      sm: "repeat(2, 1fr)",
                      md: "repeat(3, 1fr)",
                    },
                    gap: 3,
                  }}
                >
                  {favorites.map((favorite) => (
                    <Card key={favorite.id}>
                      {favorite.imagen_url && (
                        <CardMedia
                          component="img"
                          height="200"
                          image={favorite.imagen_url}
                          alt={favorite.celular_nombre}
                          sx={{
                            objectFit: "contain",
                            bgcolor: "white.100",
                            p: 2,
                          }}
                        />
                      )}
                      <CardContent>
                        <Typography variant="h6" gutterBottom>
                          {favorite.celular_nombre}
                        </Typography>
                        {favorite.variante_modelo && (
                          <Typography
                            variant="body2"
                            color="text.secondary"
                            gutterBottom
                          >
                            {favorite.variante_modelo}
                          </Typography>
                        )}
                        <Box sx={{ mt: 2 }}>
                          {favorite.ram_gb && (
                            <Typography variant="body2">
                              RAM: {favorite.ram_gb}GB
                            </Typography>
                          )}
                          {favorite.almacenamiento_gb && (
                            <Typography variant="body2">
                              Almacenamiento: {favorite.almacenamiento_gb}GB
                            </Typography>
                          )}
                          {favorite.color && (
                            <Typography variant="body2">
                              Color: {favorite.color}
                            </Typography>
                          )}
                        </Box>
                        <Box sx={{ mt: 2 }}>
                          <Typography variant="h6" color="primary">
                            {favorite.precio_actual
                              ? formatPrice(favorite.precio_actual)
                              : "Precio no disponible"}
                          </Typography>
                        </Box>
                      </CardContent>
                      <CardActions>
                        <Button
                          size="small"
                          startIcon={<Visibility />}
                          onClick={() =>
                            navigate(`/phone/${favorite.variante_id}`)
                          }
                        >
                          Ver
                        </Button>
                        <IconButton
                          size="small"
                          color="error"
                          onClick={() => handleRemoveFavorite(favorite.id)}
                        >
                          <Delete />
                        </IconButton>
                      </CardActions>
                    </Card>
                  ))}
                </Box>
              )}
            </>
          )}

          {/* Reviews Tab */}
          {activeTab === 1 && (
            <>
              {reviews.length === 0 ? (
                <Alert severity="info">
                  No has escrito reseñas todavía. Comparte tu experiencia con
                  otros usuarios.
                </Alert>
              ) : (
                <Stack spacing={2}>
                  {reviews.map((review) => (
                    <Paper key={review.id} sx={{ p: 3 }}>
                      <Box
                        sx={{
                          display: "flex",
                          justifyContent: "space-between",
                          alignItems: "start",
                          mb: 2,
                        }}
                      >
                        <Box>
                          <Typography variant="h6">{review.titulo}</Typography>
                          <Typography variant="body2" color="text.secondary">
                            {review.celular_nombre}
                            {review.variante_modelo &&
                              ` - ${review.variante_modelo}`}
                          </Typography>
                        </Box>
                        <Box>
                          <Button
                            size="small"
                            startIcon={<Visibility />}
                            onClick={() =>
                              navigate(`/phone/${review.variante_id}`)
                            }
                          >
                            Ver Teléfono
                          </Button>
                          <IconButton
                            color="error"
                            onClick={() => handleDeleteReview(review.id)}
                          >
                            <Delete />
                          </IconButton>
                        </Box>
                      </Box>

                      <Divider sx={{ mb: 2 }} />

                      <Typography variant="body1">
                        {review.contenido}
                      </Typography>

                      <Typography
                        variant="caption"
                        color="text.secondary"
                        sx={{ mt: 2, display: "block" }}
                      >
                        Publicado el{" "}
                        {new Date(review.created_at).toLocaleDateString(
                          "es-AR"
                        )}
                      </Typography>
                    </Paper>
                  ))}
                </Stack>
              )}
            </>
          )}
        </>
      )}
    </Container>
  );
};
