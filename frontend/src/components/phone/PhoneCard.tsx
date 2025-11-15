import {
  Card,
  CardContent,
  CardActions,
  CardMedia,
  Typography,
  Button,
  Chip,
  Box,
  MenuItem,
  Select,
  FormControl,
  InputLabel,
} from "@mui/material";
import { Memory, Storage, BatteryFull, NetworkCell } from "@mui/icons-material";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import type { Celular, Variante } from "../../types";

interface PhoneCardProps {
  phone: Celular;
}

export const PhoneCard = ({ phone }: PhoneCardProps) => {
  const navigate = useNavigate();
  const [selectedVariantId, setSelectedVariantId] = useState<number>(
    phone.variantes[0]?.id || 0
  );

  const selectedVariant = phone.variantes.find(
    (v) => v.id === selectedVariantId
  );


  const formatPrice = (price?: number) => {
    if (!price) return "N/A";
    return new Intl.NumberFormat("es-AR", {
      style: "currency",
      currency: "ARS",
      minimumFractionDigits: 0,
    }).format(price);
  };

  const getVariantLabel = (variant: Variante) => {
    const parts: string[] = [];
    if (variant.ram_gb) parts.push(`${variant.ram_gb}GB RAM`);
    if (variant.almacenamiento_gb) parts.push(`${variant.almacenamiento_gb}GB`);
    if (variant.color) parts.push(variant.color);
    return parts.join(" | ") || variant.modelo || "Variante";
  };

  return (
    <Card sx={{ height: "100%", display: "flex", flexDirection: "column" }}>
      {phone.imagen_url && (
        <CardMedia
          component="img"
          height="200"
          image={phone.imagen_url}
          alt={phone.nombre}
          sx={{ objectFit: "contain", backgroundColor: "#ffffff", p: 2 }}
        />
      )}
      <CardContent sx={{ flexGrow: 1 }}>
        <Typography gutterBottom variant="h6" component="div">
          {phone.nombre}
        </Typography>

        {phone.modelo && (
          <Typography variant="body2" color="text.secondary" gutterBottom>
            {phone.modelo}
          </Typography>
        )}

        {phone.variantes.length > 1 && (
          <FormControl fullWidth size="small" sx={{ mt: 2, mb: 2 }}>
            <InputLabel>Variante</InputLabel>
            <Select
              value={selectedVariantId}
              label="Variante"
              onChange={(e) => setSelectedVariantId(Number(e.target.value))}
            >
              {phone.variantes.map((variant) => (
                <MenuItem key={variant.id} value={variant.id}>
                  {getVariantLabel(variant)}
                </MenuItem>
              ))}
            </Select>
          </FormControl>
        )}

        {selectedVariant && (
          <>
            <Box sx={{ display: "flex", gap: 1, flexWrap: "wrap", my: 2 }}>
              {selectedVariant.ram_gb && (
                <Chip
                  icon={<Memory />}
                  label={`${selectedVariant.ram_gb}GB RAM`}
                  size="small"
                  variant="outlined"
                />
              )}
              {selectedVariant.almacenamiento_gb && (
                <Chip
                  icon={<Storage />}
                  label={`${selectedVariant.almacenamiento_gb}GB`}
                  size="small"
                  variant="outlined"
                />
              )}
              {selectedVariant.bateria_capacidad_mah && (
                <Chip
                  icon={<BatteryFull />}
                  label={`${selectedVariant.bateria_capacidad_mah}mAh`}
                  size="small"
                  variant="outlined"
                />
              )}
              {selectedVariant.tiene_5g && (
                <Chip
                  icon={<NetworkCell />}
                  label="5G"
                  size="small"
                  variant="outlined"
                />
              )}
            </Box>

            <Box sx={{ mt: 2 }}>
              <Typography variant="h6" color="primary">
                {selectedVariant.precio_minimo || selectedVariant.precio_min
                  ? formatPrice(
                      selectedVariant.precio_minimo ||
                        selectedVariant.precio_min
                    )
                  : "Precio no disponible"}
              </Typography>
              {selectedVariant.precio_max &&
                selectedVariant.precio_max !==
                  (selectedVariant.precio_minimo ||
                    selectedVariant.precio_min) && (
                  <Typography variant="body2" color="text.secondary">
                    hasta {formatPrice(selectedVariant.precio_max)}
                  </Typography>
                )}
            </Box>

            {selectedVariant.calidad_precio_score && (
              <Box sx={{ mt: 1 }}>
                <Chip
                  label={`Calidad-Precio: ${selectedVariant.calidad_precio_score}/10`}
                  color="success"
                  size="small"
                />
              </Box>
            )}
          </>
        )}
      </CardContent>

      <CardActions>
        <Button
          size="small"
          fullWidth
          variant="contained"
          onClick={() => navigate(`/phone/${selectedVariantId}`)}
        >
          Ver Detalles
        </Button>
      </CardActions>
    </Card>
  );
};
