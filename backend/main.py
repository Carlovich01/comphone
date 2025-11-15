"""
Goatphone API - Main Application
FastAPI backend for phone comparison platform
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import matplotlib

from config.database import connect_db, disconnect_db
from config.settings import settings

# Configure matplotlib backend for server-side generation
matplotlib.use(settings.MATPLOTLIB_BACKEND)

# Import routers
from routers import (
    auth,
    celulares,
    variantes,
    precios,
    favoritos,
    reseñas,
    puntajes,
    comparacion,
    graficos
)

# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="API for phone comparison, price tracking, and user reviews",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.CORS_ALLOW_ALL_ORIGINS else settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Startup event
@app.on_event("startup")
async def startup():
    """Connect to database on application startup"""
    await connect_db()
    print(f"[STARTUP] {settings.APP_NAME} v{settings.APP_VERSION} started")


# Shutdown event
@app.on_event("shutdown")
async def shutdown():
    """Disconnect from database on application shutdown"""
    await disconnect_db()
    print(f"[SHUTDOWN] {settings.APP_NAME} shutting down")


# Root endpoint
@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs",
        "redoc": "/redoc"
    }


# Health check
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}


# Include routers
app.include_router(auth.router)
app.include_router(celulares.router)
app.include_router(variantes.router)
app.include_router(precios.router)
app.include_router(favoritos.router)
app.include_router(reseñas.router)
app.include_router(puntajes.router)
app.include_router(comparacion.router)
app.include_router(graficos.router)

# Scraper management router (optional - to be implemented)
# app.include_router(scrapers.router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG
    )
