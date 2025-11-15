import {
  Box,
  Paper,
  Typography,
  Avatar,
  Stack,
  IconButton,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  TextField,
} from "@mui/material";
import { Edit, Delete } from "@mui/icons-material";
import { format } from "date-fns";
import { es } from "date-fns/locale";
import { useState } from "react";
import type { Reseña, ReseñaUpdate } from "../../types";
import { apiService } from "../../services/api";
import { RatingStars } from "../common/RatingStars";

interface ReviewListProps {
  reviews: Reseña[];
  currentUserId?: number;
  onReviewUpdated?: () => void;
}

export const ReviewList = ({
  reviews,
  currentUserId,
  onReviewUpdated,
}: ReviewListProps) => {
  const [editDialogOpen, setEditDialogOpen] = useState(false);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [selectedReview, setSelectedReview] = useState<Reseña | null>(null);
  const [editTitle, setEditTitle] = useState("");
  const [editContent, setEditContent] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  if (reviews.length === 0) {
    return (
      <Paper sx={{ p: 3, textAlign: "center" }}>
        <Typography color="text.secondary">
          No hay reseñas todavía. ¡Sé el primero en escribir una!
        </Typography>
      </Paper>
    );
  }

  const formatDate = (dateString: string) => {
    try {
      return format(new Date(dateString), "dd/MM/yyyy", { locale: es });
    } catch {
      return dateString;
    }
  };

  const handleEditClick = (review: Reseña) => {
    setSelectedReview(review);
    setEditTitle(review.titulo);
    setEditContent(review.contenido);
    setEditDialogOpen(true);
  };

  const handleDeleteClick = (review: Reseña) => {
    setSelectedReview(review);
    setDeleteDialogOpen(true);
  };

  const handleEditSubmit = async () => {
    if (!selectedReview) return;

    setIsSubmitting(true);
    try {
      const updateData: ReseñaUpdate = {
        titulo: editTitle,
        contenido: editContent,
      };
      await apiService.updateReseña(selectedReview.id, updateData);
      setEditDialogOpen(false);
      if (onReviewUpdated) {
        onReviewUpdated();
      }
    } catch (error) {
      console.error("Error updating review:", error);
      alert("Error al actualizar la reseña");
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDeleteConfirm = async () => {
    if (!selectedReview) return;

    setIsSubmitting(true);
    try {
      await apiService.deleteReseña(selectedReview.id);
      setDeleteDialogOpen(false);
      if (onReviewUpdated) {
        onReviewUpdated();
      }
    } catch (error) {
      console.error("Error deleting review:", error);
      alert("Error al eliminar la reseña");
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleEditCancel = () => {
    setEditDialogOpen(false);
    setSelectedReview(null);
    setEditTitle("");
    setEditContent("");
  };

  const handleDeleteCancel = () => {
    setDeleteDialogOpen(false);
    setSelectedReview(null);
  };

  return (
    <>
      <Stack spacing={2}>
        {reviews.map((review) => {
          const isOwnReview =
            currentUserId && review.usuario_id === currentUserId;

          return (
            <Paper key={review.id} sx={{ p: 3 }}>
              <Box
                sx={{
                  display: "flex",
                  alignItems: "center",
                  mb: 2,
                  justifyContent: "space-between",
                }}
              >
                <Box
                  sx={{ display: "flex", alignItems: "center", flexGrow: 1 }}
                >
                  <Avatar sx={{ mr: 2 }}>
                    {review.nombre_usuario?.[0]?.toUpperCase() || "U"}
                  </Avatar>
                  <Box sx={{ flexGrow: 1 }}>
                    <Box
                      sx={{
                        display: "flex",
                        alignItems: "center",
                        gap: 1,
                        flexWrap: "wrap",
                      }}
                    >
                      <Typography variant="subtitle1" fontWeight={600}>
                        {review.nombre_usuario || "Usuario"}
                      </Typography>
                      {review.puntaje_usuario && (
                        <Box sx={{ display: "flex", alignItems: "center" }}>
                          <RatingStars
                            value={review.puntaje_usuario}
                            readOnly={true}
                            showCount={false}
                            size="small"
                          />
                        </Box>
                      )}
                    </Box>
                    <Typography variant="caption" color="text.secondary">
                      {formatDate(review.created_at)}
                    </Typography>
                  </Box>
                </Box>

                {isOwnReview && (
                  <Box sx={{ flexShrink: 0 }}>
                    <IconButton
                      size="small"
                      onClick={() => handleEditClick(review)}
                      sx={{ mr: 1 }}
                      title="Editar reseña"
                    >
                      <Edit fontSize="small" />
                    </IconButton>
                    <IconButton
                      size="small"
                      onClick={() => handleDeleteClick(review)}
                      color="error"
                      title="Eliminar reseña"
                    >
                      <Delete fontSize="small" />
                    </IconButton>
                  </Box>
                )}
              </Box>

              <Typography variant="h6" gutterBottom>
                {review.titulo}
              </Typography>

              <Typography variant="body1" color="text.secondary">
                {review.contenido}
              </Typography>

              {review.updated_at && review.updated_at !== review.created_at && (
                <Typography
                  variant="caption"
                  color="text.secondary"
                  sx={{ mt: 1, display: "block" }}
                >
                  Editado el {formatDate(review.updated_at)}
                </Typography>
              )}
            </Paper>
          );
        })}
      </Stack>

      {/* Edit Dialog */}
      <Dialog
        open={editDialogOpen}
        onClose={handleEditCancel}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>Editar Reseña</DialogTitle>
        <DialogContent>
          <TextField
            autoFocus
            margin="dense"
            label="Título"
            fullWidth
            value={editTitle}
            onChange={(e) => setEditTitle(e.target.value)}
            sx={{ mb: 2 }}
          />
          <TextField
            margin="dense"
            label="Contenido"
            fullWidth
            multiline
            rows={6}
            value={editContent}
            onChange={(e) => setEditContent(e.target.value)}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={handleEditCancel} disabled={isSubmitting}>
            Cancelar
          </Button>
          <Button
            onClick={handleEditSubmit}
            variant="contained"
            disabled={isSubmitting || !editTitle.trim() || !editContent.trim()}
          >
            {isSubmitting ? "Guardando..." : "Guardar"}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Delete Confirmation Dialog */}
      <Dialog open={deleteDialogOpen} onClose={handleDeleteCancel}>
        <DialogTitle>Eliminar Reseña</DialogTitle>
        <DialogContent>
          <Typography>
            ¿Estás seguro de que deseas eliminar esta reseña? Esta acción no se
            puede deshacer.
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={handleDeleteCancel} disabled={isSubmitting}>
            Cancelar
          </Button>
          <Button
            onClick={handleDeleteConfirm}
            variant="contained"
            color="error"
            disabled={isSubmitting}
          >
            {isSubmitting ? "Eliminando..." : "Eliminar"}
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
};
