import {
  Box,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  FormControlLabel,
  Checkbox,
  Button,
  Paper,
  Typography,
  Slider,
} from "@mui/material";
import { FilterList, Clear } from "@mui/icons-material";
import { useState, useEffect } from "react";
import type { SearchFilters } from "../../types";

interface PhoneFiltersProps {
  onFilterChange: (filters: SearchFilters) => void;
  initialFilters?: SearchFilters;
}

const MARCAS = [
  "Samsung",
  "Apple",
  "Xiaomi",
  "Motorola",
  "Nokia",
  "Realme",
  "OnePlus",
  "Google",
  "Huawei",
];

const SISTEMAS_OPERATIVOS = ["Android", "iOS", "HarmonyOS"];

export const PhoneFilters = ({
  onFilterChange,
  initialFilters = {},
}: PhoneFiltersProps) => {
  const [filters, setFilters] = useState<SearchFilters>(initialFilters);

  // Sincronizar el estado interno cuando cambian los initialFilters
  useEffect(() => {
    setFilters(initialFilters);
  }, [JSON.stringify(initialFilters)]);

  const handleChange = (field: keyof SearchFilters, value: any) => {
    const newFilters = { ...filters, [field]: value };
    setFilters(newFilters);
  };

  const handleApply = () => {
    onFilterChange(filters);
  };

  const handleClear = () => {
    const emptyFilters: SearchFilters = {};
    setFilters(emptyFilters);
    onFilterChange(emptyFilters);
  };

  return (
    <Paper sx={{ p: 3 }}>
      <Box sx={{ display: "flex", alignItems: "center", mb: 3 }}>
        <FilterList sx={{ mr: 1 }} />
        <Typography variant="h6">Filtros</Typography>
      </Box>

      <Box sx={{ display: "flex", flexDirection: "column", gap: 2.5 }}>
        {/* Búsqueda */}
        <TextField
          size="small"
          label="Buscar"
          placeholder="Buscar teléfonos..."
          value={filters.busqueda || ""}
          onChange={(e) =>
            handleChange("busqueda", e.target.value || undefined)
          }
          fullWidth
        />

        {/* Marca */}
        <FormControl fullWidth size="small">
          <InputLabel>Marca</InputLabel>
          <Select
            value={filters.marca || ""}
            label="Marca"
            onChange={(e) => handleChange("marca", e.target.value || undefined)}
          >
            <MenuItem value="">Todas</MenuItem>
            {MARCAS.map((marca) => (
              <MenuItem key={marca} value={marca}>
                {marca}
              </MenuItem>
            ))}
          </Select>
        </FormControl>

        {/* Sistema Operativo */}
        <FormControl fullWidth size="small">
          <InputLabel>Sistema Operativo</InputLabel>
          <Select
            value={filters.sistema_operativo || ""}
            label="Sistema Operativo"
            onChange={(e) =>
              handleChange("sistema_operativo", e.target.value || undefined)
            }
          >
            <MenuItem value="">Todos</MenuItem>
            {SISTEMAS_OPERATIVOS.map((so) => (
              <MenuItem key={so} value={so}>
                {so}
              </MenuItem>
            ))}
          </Select>
        </FormControl>

        {/* Precio */}
        <Box>
          <Typography gutterBottom variant="body2" color="text.secondary">
            Rango de Precio (ARS)
          </Typography>
          <Box sx={{ display: "flex", gap: 1 }}>
            <TextField
              type="number"
              size="small"
              label="Mínimo"
              value={filters.precio_min || ""}
              onChange={(e) =>
                handleChange(
                  "precio_min",
                  e.target.value ? Number(e.target.value) : undefined
                )
              }
              fullWidth
            />
            <TextField
              type="number"
              size="small"
              label="Máximo"
              value={filters.precio_max || ""}
              onChange={(e) =>
                handleChange(
                  "precio_max",
                  e.target.value ? Number(e.target.value) : undefined
                )
              }
              fullWidth
            />
          </Box>
        </Box>

        {/* RAM */}
        <Box>
          <Typography gutterBottom variant="body2" color="text.secondary">
            RAM Mínima (GB)
          </Typography>
          <Slider
            value={filters.ram_min || 0}
            onChange={(_, value) =>
              handleChange("ram_min", (value as number) || undefined)
            }
            min={0}
            max={24}
            step={2}
            marks={[
              { value: 0, label: "0" },
              { value: 4, label: "4" },
              { value: 8, label: "8" },
              { value: 12, label: "12" },
              { value: 16, label: "16" },
              { value: 24, label: "24+" },
            ]}
            valueLabelDisplay="auto"
          />
        </Box>

        {/* Almacenamiento */}
        <Box>
          <Typography gutterBottom variant="body2" color="text.secondary">
            Almacenamiento Mínimo (GB)
          </Typography>
          <Slider
            value={filters.almacenamiento_min || 0}
            onChange={(_, value) =>
              handleChange("almacenamiento_min", (value as number) || undefined)
            }
            min={0}
            max={1024}
            step={32}
            marks={[
              { value: 0, label: "0" },
              { value: 128, label: "128" },
              { value: 256, label: "256" },
              { value: 512, label: "512" },
              { value: 1024, label: "1TB" },
            ]}
            valueLabelDisplay="auto"
          />
        </Box>

        {/* Pantalla */}
        <TextField
          type="number"
          size="small"
          label="Pantalla Mínima (pulgadas)"
          value={filters.pantalla_min || ""}
          onChange={(e) =>
            handleChange(
              "pantalla_min",
              e.target.value ? Number(e.target.value) : undefined
            )
          }
          inputProps={{ step: 0.1, min: 0, max: 8 }}
          fullWidth
        />

        {/* Batería */}
        <TextField
          type="number"
          size="small"
          label="Batería Mínima (mAh)"
          value={filters.bateria_min || ""}
          onChange={(e) =>
            handleChange(
              "bateria_min",
              e.target.value ? Number(e.target.value) : undefined
            )
          }
          inputProps={{ step: 100, min: 0 }}
          fullWidth
        />

        {/* 5G */}
        <FormControlLabel
          control={
            <Checkbox
              checked={filters.tiene_5g || false}
              onChange={(e) =>
                handleChange("tiene_5g", e.target.checked || undefined)
              }
            />
          }
          label="Solo 5G"
        />

        {/* Botones */}
        <Box sx={{ display: "flex", gap: 1, mt: 1 }}>
          <Button
            variant="contained"
            fullWidth
            startIcon={<FilterList />}
            onClick={handleApply}
          >
            Aplicar Filtros
          </Button>
          <Button
            variant="outlined"
            fullWidth
            startIcon={<Clear />}
            onClick={handleClear}
          >
            Limpiar
          </Button>
        </Box>
      </Box>
    </Paper>
  );
};
