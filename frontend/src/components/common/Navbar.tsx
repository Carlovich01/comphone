import { useState } from "react";
import {
  AppBar,
  Toolbar,
  Button,
  IconButton,
  Menu,
  MenuItem,
  Box,
  Container,
  Fab,
} from "@mui/material";
import { AccountCircle, Favorite, Compare, Login } from "@mui/icons-material";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../../contexts/AuthContext";
import Logo from "../../assets/Logo_GOATPHONE.png";
import Tipografia from "../../assets/tipografia.png";

export const Navbar = () => {
  const navigate = useNavigate();
  const { user, logout, isAuthenticated } = useAuth();
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);

  const handleMenu = (event: React.MouseEvent<HTMLElement>) => {
    setAnchorEl(event.currentTarget);
  };

  const handleClose = () => {
    setAnchorEl(null);
  };

  const handleLogout = () => {
    logout();
    handleClose();
    navigate("/");
  };

  return (
    <>
      <AppBar position="sticky">
        <Container maxWidth="xl">
          <Toolbar disableGutters sx={{ minHeight: { xs: 56, sm: 64 } }}>
            <Box
              sx={{
                display: "flex",
                alignItems: "center",
                gap: { xs: 0.5, sm: 1 },
                cursor: "pointer",
              }}
              onClick={() => navigate("/")}
            >
              <Box
                component="img"
                src={Logo}
                alt="GOATPHONE Logo"
                sx={{
                  padding: { xs: 0.3, sm: 0.5 },
                  height: { xs: 50, sm: 70, md: 90 },
                  width: "auto",
                }}
              />
              <Box
                component="img"
                src={Tipografia}
                alt="GOATPHONE"
                sx={{
                  height: { xs: 30, sm: 40, md: 50 },
                  width: "auto",
                }}
              />
            </Box>

            <Box sx={{ flexGrow: 1 }} />

            <Box sx={{ display: "flex", gap: 1, alignItems: "center" }}>
              {isAuthenticated ? (
                <>
                  <IconButton
                    color="inherit"
                    onClick={() => navigate("/profile")}
                    title="Favoritos"
                  >
                    <Favorite />
                  </IconButton>
                  <IconButton
                    size="large"
                    onClick={handleMenu}
                    color="inherit"
                    title="Perfil"
                  >
                    <AccountCircle />
                  </IconButton>
                  <Menu
                    anchorEl={anchorEl}
                    open={Boolean(anchorEl)}
                    onClose={handleClose}
                    anchorOrigin={{
                      vertical: "bottom",
                      horizontal: "right",
                    }}
                    transformOrigin={{
                      vertical: "top",
                      horizontal: "right",
                    }}
                  >
                    <MenuItem disabled>
                      {user?.nombre_completo || `@${user?.nombre_usuario}`}
                    </MenuItem>
                    <MenuItem
                      onClick={() => {
                        navigate("/profile");
                        handleClose();
                      }}
                    >
                      Mi Perfil
                    </MenuItem>
                    <MenuItem onClick={handleLogout}>Cerrar Sesión</MenuItem>
                  </Menu>
                </>
              ) : (
                <>
                  {/* Versión móvil - Solo icono */}
                  <IconButton
                    color="inherit"
                    onClick={() => navigate("/login")}
                    title="Iniciar Sesión"
                    sx={{ display: { xs: "flex", sm: "none" } }}
                  >
                    <Login />
                  </IconButton>

                  {/* Versión desktop - Botón con texto */}
                  <Button
                    color="inherit"
                    onClick={() => navigate("/login")}
                    sx={{ display: { xs: "none", sm: "flex" } }}
                  >
                    Iniciar Sesión
                  </Button>
                </>
              )}
            </Box>
          </Toolbar>
        </Container>
      </AppBar>

      {/* Botón flotante de comparar - Solo icono en móviles */}
      <Fab
        color="primary"
        aria-label="comparar"
        sx={{
          position: "fixed",
          bottom: 16,
          right: 16,
          display: { xs: "flex", sm: "none" },
        }}
        onClick={() => navigate("/compare")}
      >
        <Compare />
      </Fab>

      {/* Botón flotante de comparar - Con texto en desktop */}
      <Fab
        color="primary"
        aria-label="comparar"
        variant="extended"
        sx={{
          position: "fixed",
          bottom: 16,
          right: 16,
          display: { xs: "none", sm: "flex" },
        }}
        onClick={() => navigate("/compare")}
      >
        <Compare sx={{ mr: 1 }} />
        Comparar
      </Fab>
    </>
  );
};
