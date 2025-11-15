import { useState } from "react";
import {
  Container,
  Paper,
  TextField,
  Button,
  Typography,
  Box,
  Alert,
  Link,
} from "@mui/material";
import { Login as LoginIcon } from "@mui/icons-material";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../contexts/AuthContext";
import type { LoginCredentials } from "../types";

export const LoginPage = () => {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [credentials, setCredentials] = useState<LoginCredentials>({
    username: "",
    password: "",
  });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleChange = (field: keyof LoginCredentials, value: string) => {
    setCredentials({ ...credentials, [field]: value });
    setError("");
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);

    try {
      await login(credentials);
      navigate("/");
    } catch (err: any) {
      // Handle validation errors from FastAPI
      if (err.response?.data?.detail) {
        const detail = err.response.data.detail;
        if (Array.isArray(detail)) {
          // FastAPI validation errors are arrays of error objects
          const messages = detail
            .map((e: any) => e.msg || JSON.stringify(e))
            .join(", ");
          setError(messages);
        } else if (typeof detail === "string") {
          setError(detail);
        } else {
          setError("Error al iniciar sesión. Verifica tus credenciales.");
        }
      } else {
        setError("Error al iniciar sesión. Verifica tus credenciales.");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <Container maxWidth="sm" sx={{ mt: 8 }}>
      <Paper sx={{ p: 4 }}>
        <Box sx={{ display: "flex", alignItems: "center", mb: 3 }}>
          <LoginIcon sx={{ fontSize: 40, mr: 2, color: "primary.main" }} />
          <Typography variant="h4" component="h1">
            Iniciar Sesión
          </Typography>
        </Box>

        {error && (
          <Alert severity="error" sx={{ mb: 3 }}>
            {error}
          </Alert>
        )}

        <form onSubmit={handleSubmit}>
          <TextField
            label="Nombre de usuario o Email"
            type="text"
            fullWidth
            required
            margin="normal"
            value={credentials.username}
            onChange={(e) => handleChange("username", e.target.value)}
            autoComplete="username"
          />

          <TextField
            label="Contraseña"
            type="password"
            fullWidth
            required
            margin="normal"
            value={credentials.password}
            onChange={(e) => handleChange("password", e.target.value)}
            autoComplete="current-password"
          />

          <Button
            type="submit"
            variant="contained"
            fullWidth
            size="large"
            disabled={loading}
            sx={{ mt: 3, mb: 2 }}
          >
            {loading ? "Iniciando sesión..." : "Iniciar Sesión"}
          </Button>

          <Box sx={{ textAlign: "center" }}>
            <Typography variant="body2">
              ¿No tienes cuenta?{" "}
              <Link
                component="button"
                type="button"
                variant="body2"
                onClick={() => navigate("/register")}
                sx={{ cursor: "pointer" }}
              >
                Regístrate aquí
              </Link>
            </Typography>
          </Box>
        </form>
      </Paper>
    </Container>
  );
};
