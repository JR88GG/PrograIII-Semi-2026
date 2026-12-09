"""
Punto de entrada de la API.

Corre con:  uvicorn app.main:app --reload
Documentación interactiva en:  http://127.0.0.1:8000/docs
"""

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy.exc import SQLAlchemyError

from app.config import settings
from app.database import Base, engine
from app.routers import (
    Producto,
    auth,
    categorias,
    catalogos,
    insumos,
    inventario,
    pedidos,
    recetas,
    sugerencias,
)
from app.routers.auth import limiter

# Crea las tablas en la base de datos si no existen todavía.
# (Para un proyecto en producción se usaría Alembic para migraciones,
# pero para este avance esto es suficiente).

app = FastAPI(title=" Café Mocca API", version="0.1.0")

logger = logging.getLogger("cafe_mocca")


@app.exception_handler(SQLAlchemyError)
async def manejar_error_base_datos(request: Request, exc: SQLAlchemyError):
    """Registra el detalle técnico y devuelve un 500 sin filtrar información."""
    logger.error(
        "Error de base de datos en %s %s",
        request.method,
        request.url.path,
        exc_info=exc,
    )
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Ocurrió un error interno. Intenta de nuevo más tarde."
        },
    )

# --- Seguridad: límite de peticiones (usado por /auth/login) ---
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# --- Seguridad: solo el/los dominios del frontend pueden llamar a esta API ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(categorias.router)
app.include_router(Producto.router)
app.include_router(inventario.router)
app.include_router(catalogos.router)
app.include_router(pedidos.router)  
app.include_router(insumos.router)
app.include_router(recetas.router)
app.include_router(sugerencias.router)

@app.get("/", tags=["Estado"])
def estado():
    return {"mensaje": "API de la panadería funcionando"}
