import { useState, useEffect, useMemo } from "react";
import {
  Container,
  Typography,
  Box,
  CircularProgress,
  Alert,
  Pagination,
  Drawer,
  Button,
  IconButton,
  useMediaQuery,
  useTheme,
} from "@mui/material";
import { FilterList, Close } from "@mui/icons-material";
import { useSearchParams } from "react-router-dom";
import { apiService } from "../services/api";
import { PhoneCard } from "../components/phone/PhoneCard";
import { PhoneFilters } from "../components/phone/PhoneFilters";
import type { Celular, SearchFilters } from "../types";

const ITEMS_PER_PAGE = 12;

export const HomePage = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [phones, setPhones] = useState<Celular[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [mobileFiltersOpen, setMobileFiltersOpen] = useState(false);

  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down("md"));

  // Memorizar filtros para evitar recrear objeto en cada render
  const currentFilters = useMemo(() => {
    const filters: SearchFilters = {};
    const busqueda = searchParams.get("busqueda");
    if (busqueda) filters.busqueda = busqueda;

    const marca = searchParams.get("marca");
    if (marca) filters.marca = marca;

    const sistema_operativo = searchParams.get("sistema_operativo");
    if (sistema_operativo) filters.sistema_operativo = sistema_operativo;

    const precio_min = searchParams.get("precio_min");
    if (precio_min) filters.precio_min = Number(precio_min);

    const precio_max = searchParams.get("precio_max");
    if (precio_max) filters.precio_max = Number(precio_max);

    const ram_min = searchParams.get("ram_min");
    if (ram_min) filters.ram_min = Number(ram_min);

    const almacenamiento_min = searchParams.get("almacenamiento_min");
    if (almacenamiento_min)
      filters.almacenamiento_min = Number(almacenamiento_min);

    const pantalla_min = searchParams.get("pantalla_min");
    if (pantalla_min) filters.pantalla_min = Number(pantalla_min);

    const bateria_min = searchParams.get("bateria_min");
    if (bateria_min) filters.bateria_min = Number(bateria_min);

    const tiene_5g = searchParams.get("tiene_5g");
    if (tiene_5g === "true") filters.tiene_5g = true;

    return filters;
  }, [searchParams]);

  const fetchPhones = async () => {
    setLoading(true);
    setError("");

    try {
      const response = await apiService.searchCelulares({
        ...currentFilters,
        limite: ITEMS_PER_PAGE,
        pagina: page,
      });

      setPhones(response.data);
      setTotal(response.total);
      setTotalPages(response.total_paginas);
    } catch (err: any) {
      setError("Error al cargar los teléfonos. Por favor, intenta de nuevo.");
      console.error("Error fetching phones:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPhones();
  }, [currentFilters, page]);

  const handleFilterChange = (filters: SearchFilters) => {
    const params = new URLSearchParams();

    Object.entries(filters).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== "") {
        params.set(key, String(value));
      }
    });

    setSearchParams(params);
    setPage(1);

    // Cerrar drawer en móvil después de aplicar filtros
    if (isMobile) {
      setMobileFiltersOpen(false);
    }
  };

  const handlePageChange = (_: React.ChangeEvent<unknown>, value: number) => {
    setPage(value);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  return (
    <Container maxWidth="xl" sx={{ mt: 4, mb: 4 }}>
      <Box
        sx={{
          display: "grid",
          gridTemplateColumns: { xs: "1fr", md: "300px 1fr" },
          gap: 3,
        }}
      >
        {/* Filters Sidebar - Desktop */}
        <Box sx={{ display: { xs: "none", md: "block" } }}>
          <PhoneFilters
            onFilterChange={handleFilterChange}
            initialFilters={currentFilters}
          />
        </Box>

        {/* Filters Drawer - Mobile */}
        <Drawer
          anchor="left"
          open={mobileFiltersOpen}
          onClose={() => setMobileFiltersOpen(false)}
          sx={{ display: { xs: "block", md: "none" } }}
        >
          <Box sx={{ width: 300, p: 2 }}>
            <Box
              sx={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                mb: 2,
              }}
            >
              <Typography variant="h6">Filtros</Typography>
              <IconButton onClick={() => setMobileFiltersOpen(false)}>
                <Close />
              </IconButton>
            </Box>
            <PhoneFilters
              onFilterChange={handleFilterChange}
              initialFilters={currentFilters}
            />
          </Box>
        </Drawer>

        {/* Phone Listing */}
        <Box>
          <Box sx={{ mb: 3 }}>
            <Box
              sx={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                flexWrap: "wrap",
                gap: 2,
              }}
            >
              <Box>
                <Typography variant="h4" component="h1" gutterBottom>
                  Catálogo de Celulares
                </Typography>
                <Typography variant="body1" color="text.secondary">
                  {total > 0
                    ? `${total} teléfonos encontrados`
                    : "Encuentra el teléfono perfecto para ti"}
                </Typography>
              </Box>
              {/* Mobile Filter Button */}
              <Button
                variant="outlined"
                startIcon={<FilterList />}
                onClick={() => setMobileFiltersOpen(true)}
                sx={{ display: { xs: "flex", md: "none" } }}
              >
                Filtros
              </Button>
            </Box>
          </Box>

          {error && (
            <Alert severity="error" sx={{ mb: 3 }}>
              {error}
            </Alert>
          )}

          {loading ? (
            <Box sx={{ display: "flex", justifyContent: "center", py: 8 }}>
              <CircularProgress />
            </Box>
          ) : phones.length === 0 ? (
            <Alert severity="info">
              No se encontraron teléfonos con los filtros seleccionados.
            </Alert>
          ) : (
            <>
              <Box
                sx={{
                  display: "grid",
                  gridTemplateColumns: {
                    xs: "1fr",
                    sm: "repeat(2, 1fr)",
                    lg: "repeat(3, 1fr)",
                  },
                  gap: 3,
                }}
              >
                {phones.map((phone) => (
                  <PhoneCard key={phone.id} phone={phone} />
                ))}
              </Box>

              {totalPages > 1 && (
                <Box sx={{ display: "flex", justifyContent: "center", mt: 4 }}>
                  <Pagination
                    count={totalPages}
                    page={page}
                    onChange={handlePageChange}
                    color="primary"
                    size="large"
                  />
                </Box>
              )}
            </>
          )}
        </Box>
      </Box>
    </Container>
  );
};
