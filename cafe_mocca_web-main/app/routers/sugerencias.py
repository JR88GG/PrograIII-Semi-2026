"""Sugerencias de producción y precio para el administrador (IA v1)."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.dependencies import get_current_admin
from app.services import sugerencias as sugerencias_service

router = APIRouter(prefix="/sugerencias", tags=["Sugerencias IA"])


@router.get("", response_model=list[schemas.SugerenciaIAOut])
def listar_sugerencias(
    estado: str = Query(
        default="pendiente",
        pattern="^(pendiente|aceptada|descartada|todas)$",
    ),
    producto_id: int | None = Query(default=None, gt=0),
    categoria_id: int | None = Query(default=None, gt=0),
    limite: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    return sugerencias_service.listar_sugerencias(
        db,
        estado=estado,
        producto_id=producto_id,
        categoria_id=categoria_id,
        limite=limite,
    )


@router.post("/generar", response_model=schemas.GenerarSugerenciasOut)
def generar_sugerencias(
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    return sugerencias_service.generar_sugerencias(db)


@router.patch("/{sugerencia_id}", response_model=schemas.SugerenciaIAOut)
def cambiar_estado(
    sugerencia_id: int,
    datos: schemas.SugerenciaIAUpdate,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    return sugerencias_service.cambiar_estado(db, sugerencia_id, datos.estado)


@router.get(
    "/{sugerencia_id}/contenido", response_model=schemas.ContenidoOut
)
def obtener_contenido(
    sugerencia_id: int,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    return sugerencias_service.contenido_sugerencia(db, sugerencia_id)
