import { Box, Container, Typography } from "@mui/material";

export const Footer = () => {
  return (
    <Box
      component="footer"
      sx={{
        py: 3,
        px: 2,
        backgroundColor: "#ffffff",
      }}
    >
      <Container maxWidth="lg">
        <Typography variant="body2" color="text.secondary" align="center">
          Desarrollado por <strong>Progoat</strong> para Programación 2
        </Typography>
      </Container>
    </Box>
  );
};
