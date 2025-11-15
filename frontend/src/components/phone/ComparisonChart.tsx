import { useState } from 'react';
import {
  Accordion,
  AccordionSummary,
  AccordionDetails,
  Box,
  CircularProgress,
  Typography,
} from '@mui/material';
import { ExpandMore } from '@mui/icons-material';
import { apiService } from '../../services/api';

interface ComparisonChartProps {
  varianteId: number;
  field: string;
  label: string;
  value: string | number | null | undefined;
  formatValue?: (value: any) => string;
  onImageClick?: (imageUrl: string) => void;
}

export const ComparisonChart = ({
  varianteId,
  field,
  label,
  value,
  formatValue = (v) => String(v),
  onImageClick,
}: ComparisonChartProps) => {
  const [chartImage, setChartImage] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleExpand = async (_event: React.SyntheticEvent, isExpanded: boolean) => {
    if (isExpanded && !chartImage && !loading) {
      setLoading(true);
      setError('');

      try {
        const response = await apiService.getGraficoComparacionCampo(varianteId, field);
        setChartImage(response.image);
      } catch (err: any) {
        console.error('Error loading comparison chart:', err);
        setError('Error al cargar el gráfico de comparación');
      } finally {
        setLoading(false);
      }
    }
  };

  return (
    <Accordion onChange={handleExpand}>
      <AccordionSummary expandIcon={<ExpandMore />}>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', width: '100%', pr: 2 }}>
          <Typography>{label}</Typography>
          <Typography color="primary" fontWeight="bold">
            {value !== null && value !== undefined ? formatValue(value) : 'N/A'}
          </Typography>
        </Box>
      </AccordionSummary>
      <AccordionDetails>
        {loading ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', py: 4 }}>
            <CircularProgress />
          </Box>
        ) : error ? (
          <Typography color="error">{error}</Typography>
        ) : chartImage ? (
          <Box sx={{ textAlign: 'center' }}>
            <img
              src={chartImage}
              alt={`Comparación de ${label}`}
              style={{ maxWidth: '100%', height: 'auto', cursor: onImageClick ? 'pointer' : 'default' }}
              onClick={() => onImageClick && onImageClick(chartImage)}
            />
          </Box>
        ) : (
          <Typography color="text.secondary">Expande para ver la comparación</Typography>
        )}
      </AccordionDetails>
    </Accordion>
  );
};
