import { useState } from 'react';
import {
  Box,
  Paper,
  TextField,
  Button,
  Typography,
  Alert,
} from '@mui/material';
import { Send } from '@mui/icons-material';
import { apiService } from '../../services/api';
import type { ReseñaCreate } from '../../types';

interface ReviewFormProps {
  varianteId: number;
  onSuccess: () => void;
}

export const ReviewForm = ({ varianteId, onSuccess }: ReviewFormProps) => {
  const [formData, setFormData] = useState<ReseñaCreate>({
    variante_id: varianteId,
    titulo: '',
    contenido: '',
  });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      await apiService.createReseña(formData);
      setFormData({
        variante_id: varianteId,
        titulo: '',
        contenido: '',
      });
      onSuccess();
    } catch (err: any) {
      // Handle validation errors from FastAPI
      if (err.response?.data?.detail) {
        const detail = err.response.data.detail;
        if (Array.isArray(detail)) {
          // FastAPI validation errors are arrays of error objects
          const messages = detail.map((e: any) => e.msg || JSON.stringify(e)).join(', ');
          setError(messages);
        } else if (typeof detail === 'string') {
          setError(detail);
        } else {
          setError('Error al crear la reseña. Verifica los datos ingresados.');
        }
      } else {
        setError('Error al crear la reseña');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <Paper sx={{ p: 3 }}>
      <Typography variant="h6" gutterBottom>
        Escribe una Reseña
      </Typography>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      <form onSubmit={handleSubmit}>
        <TextField
          label="Título"
          fullWidth
          required
          margin="normal"
          value={formData.titulo}
          onChange={(e) => setFormData({ ...formData, titulo: e.target.value })}
          inputProps={{ maxLength: 100 }}
        />

        <TextField
          label="Contenido"
          fullWidth
          required
          multiline
          rows={4}
          margin="normal"
          value={formData.contenido}
          onChange={(e) => setFormData({ ...formData, contenido: e.target.value })}
          inputProps={{ maxLength: 1000 }}
        />

        <Box sx={{ mt: 2 }}>
          <Button
            type="submit"
            variant="contained"
            startIcon={<Send />}
            disabled={loading}
          >
            {loading ? 'Enviando...' : 'Publicar Reseña'}
          </Button>
        </Box>
      </form>
    </Paper>
  );
};
