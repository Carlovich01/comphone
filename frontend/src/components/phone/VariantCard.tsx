import {
  Card,
  CardContent,
  CardActions,
  Typography,
  Button,
  Chip,
  Box,
} from '@mui/material';
import { Memory, Storage, BatteryFull } from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import type { VarianteCompleta } from '../../types';

interface VariantCardProps {
  variant: VarianteCompleta;
}

export const VariantCard = ({ variant }: VariantCardProps) => {
  const navigate = useNavigate();

  const formatPrice = (price?: number | null) => {
    if (!price) return 'N/A';
    return new Intl.NumberFormat('es-AR', {
      style: 'currency',
      currency: 'ARS',
      minimumFractionDigits: 0,
    }).format(price);
  };

  const precio = variant.precio_minimo || variant.precio_min;

  return (
    <Card sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      <CardContent sx={{ flexGrow: 1 }}>
        <Typography gutterBottom variant="h6" component="div">
          {variant.marca} {variant.celular_nombre}
        </Typography>

        {variant.modelo && (
          <Typography variant="body2" color="text.secondary" gutterBottom>
            {variant.modelo}
          </Typography>
        )}

        <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', my: 2 }}>
          {variant.ram_gb && (
            <Chip
              icon={<Memory />}
              label={`${variant.ram_gb}GB RAM`}
              size="small"
              variant="outlined"
            />
          )}
          {variant.almacenamiento_gb && (
            <Chip
              icon={<Storage />}
              label={`${variant.almacenamiento_gb}GB`}
              size="small"
              variant="outlined"
            />
          )}
          {variant.bateria_capacidad_mah && (
            <Chip
              icon={<BatteryFull />}
              label={`${variant.bateria_capacidad_mah}mAh`}
              size="small"
              variant="outlined"
            />
          )}
          {variant.tiene_5g && (
            <Chip label="5G" size="small" color="primary" />
          )}
        </Box>

        <Box sx={{ mt: 2 }}>
          <Typography variant="h6" color="primary">
            {precio ? formatPrice(precio) : 'Precio no disponible'}
          </Typography>
        </Box>

        {variant.calidad_precio_score && (
          <Box sx={{ mt: 1 }}>
            <Chip
              label={`Calidad-Precio: ${variant.calidad_precio_score}/10`}
              color="success"
              size="small"
            />
          </Box>
        )}
      </CardContent>

      <CardActions>
        <Button
          size="small"
          fullWidth
          variant="contained"
          onClick={() => navigate(`/phone/${variant.id}`)}
        >
          Ver Detalles
        </Button>
      </CardActions>
    </Card>
  );
};
