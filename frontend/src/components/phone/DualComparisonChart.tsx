import { useState } from "react";
import {
  Accordion,
  AccordionSummary,
  AccordionDetails,
  Box,
  CircularProgress,
  Typography,
} from "@mui/material";
import {
  ExpandMore,
  CheckCircle,
  DragHandle,
  Cancel,
} from "@mui/icons-material";
import { apiService } from "../../services/api";

interface DualComparisonChartProps {
  varianteId1: number;
  varianteId2: number;
  field: string;
  label: string;
  value1: string | number | null | undefined;
  value2: string | number | null | undefined;
  formatValue?: (value: any) => string;
  onImageClick?: (imageUrl: string) => void;
  better?: 1 | 2 | null;
}

export const DualComparisonChart = ({
  varianteId1,
  varianteId2,
  field,
  label,
  value1,
  value2,
  formatValue = (v) => String(v),
  onImageClick,
  better,
}: DualComparisonChartProps) => {
  const [chartImage, setChartImage] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleExpand = async (
    _event: React.SyntheticEvent,
    isExpanded: boolean
  ) => {
    if (isExpanded && !chartImage && !loading) {
      setLoading(true);
      setError("");

      try {
        // Get the comparison chart for this specific field with both variants
        const response = await apiService.getGraficoComparacionCampo(
          varianteId1,
          field,
          varianteId2
        );
        setChartImage(response.image);
      } catch (err: any) {
        console.error("Error loading comparison chart:", err);
        setError("Error al cargar el gráfico de comparación");
      } finally {
        setLoading(false);
      }
    }
  };

  const displayValue1 =
    value1 !== null && value1 !== undefined ? formatValue(value1) : "N/A";
  const displayValue2 =
    value2 !== null && value2 !== undefined ? formatValue(value2) : "N/A";

  // Determine if it's a tie (both have values and better is null)
  const isTie =
    better === null &&
    value1 !== null &&
    value1 !== undefined &&
    value2 !== null &&
    value2 !== undefined &&
    displayValue1 !== "N/A" &&
    displayValue2 !== "N/A";

  // Check if there's a loser (both values exist but one is better)
  const hasComparison =
    value1 !== null &&
    value1 !== undefined &&
    value2 !== null &&
    value2 !== undefined &&
    displayValue1 !== "N/A" &&
    displayValue2 !== "N/A";

  return (
    <Accordion onChange={handleExpand}>
      <AccordionSummary expandIcon={<ExpandMore />}>
        <Box sx={{ display: "flex", width: "100%", gap: 2 }}>
          <Box
            sx={{
              flex: "0 0 38%",
              display: "flex",
              alignItems: "center",
              gap: 0.5,
            }}
          >
            <Typography color="primary" fontWeight="bold">
              {displayValue1}
            </Typography>
            {better === 1 && <CheckCircle color="success" fontSize="small" />}
            {better === 2 && hasComparison && (
              <Cancel color="error" fontSize="small" />
            )}
            {isTie && <DragHandle color="info" fontSize="small" />}
          </Box>
          <Box
            sx={{
              flex: "0 0 20%",
              display: "flex",
              justifyContent: "center",
              alignItems: "center",
            }}
          >
            <Typography align="center" sx={{ fontWeight: 600 }}>
              {label}
            </Typography>
          </Box>
          <Box
            sx={{
              flex: "0 0 38%",
              display: "flex",
              alignItems: "center",
              justifyContent: "flex-end",
              gap: 0.5,
              pr: 1,
            }}
          >
            {isTie && <DragHandle color="info" fontSize="small" />}
            {better === 1 && hasComparison && (
              <Cancel color="error" fontSize="small" />
            )}
            {better === 2 && <CheckCircle color="success" fontSize="small" />}
            <Typography color="primary" fontWeight="bold">
              {displayValue2}
            </Typography>
          </Box>
        </Box>
      </AccordionSummary>
      <AccordionDetails>
        {loading ? (
          <Box sx={{ display: "flex", justifyContent: "center", py: 4 }}>
            <CircularProgress />
          </Box>
        ) : error ? (
          <Typography color="error">{error}</Typography>
        ) : chartImage ? (
          <Box sx={{ width: "100%" }}>
            <img
              src={chartImage}
              alt={`Comparación de ${label}`}
              style={{
                width: "100%",
                height: "auto",
                cursor: onImageClick ? "pointer" : "default",
              }}
              onClick={() => onImageClick && onImageClick(chartImage)}
            />
          </Box>
        ) : (
          <Typography color="text.secondary">
            Expande para ver la comparación con otros celulares
          </Typography>
        )}
      </AccordionDetails>
    </Accordion>
  );
};
