"""Insumos y su kárdex de movimientos. Todo el módulo es solo para admin."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.dependencies import get_current_admin
from app.services import insumos as insumos_service

router = APIRouter(prefix="/insumos", tags=["Insumos"])


@router.get("", response_model=list[schemas.InsumoOut])
def listar_insumos(
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    return insumos_service.listar_insumos(db)


@router.post(
    "", response_model=schemas.InsumoOut, status_code=status.HTTP_201_CREATED
)
def crear_insumo(
    datos: schemas.InsumoCreate,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    return insumos_service.crear_insumo(db, datos)


@router.get(
    "/movimientos", response_model=list[schemas.MovimientoInventarioOut]
)
def listar_movimientos(
    limite: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    return insumos_service.listar_movimientos(db, limite=limite)


@router.get(
    "/{insumo_id}/movimientos",
    response_model=list[schemas.MovimientoInventarioOut],
)
def listar_movimientos_insumo(
    insumo_id: int,
    limite: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    return insumos_service.listar_movimientos(
        db, insumo_id=insumo_id, limite=limite
    )


@router.post(
    "/{insumo_id}/movimientos",
    response_model=schemas.MovimientoInventarioOut,
    status_code=status.HTTP_201_CREATED,
)
def registrar_movimiento(
    insumo_id: int,
    datos: schemas.MovimientoInventarioCreate,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    return insumos_service.registrar_movimiento(db, insumo_id, datos, admin)