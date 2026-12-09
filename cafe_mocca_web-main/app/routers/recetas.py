"""Endpoints de recetas (ficha técnica). Todo el módulo es solo para admin."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.dependencies import get_current_admin
from app.services import recetas as recetas_service

router = APIRouter(prefix="/recetas", tags=["Recetas"])


@router.get("/{producto_id}", response_model=schemas.RecetaOut)
def obtener_receta(
    producto_id: int,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    return recetas_service.obtener_receta(db, producto_id)


@router.put("/{producto_id}", response_model=schemas.RecetaOut)
def guardar_cabecera(
    producto_id: int,
    datos: schemas.RecetaCabeceraUpdate,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    return recetas_service.guardar_cabecera(db, producto_id, datos)


@router.post(
    "/{producto_id}/insumos",
    response_model=schemas.RecetaOut,
    status_code=status.HTTP_201_CREATED,
)
def agregar_insumo(
    producto_id: int,
    datos: schemas.RecetaInsumoCreate,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    return recetas_service.agregar_insumo(db, producto_id, datos)


@router.delete(
    "/{producto_id}/insumos/{insumo_id}", response_model=schemas.RecetaOut
)
def quitar_insumo(
    producto_id: int,
    insumo_id: int,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    return recetas_service.quitar_insumo(db, producto_id, insumo_id)


@router.delete("/{producto_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_receta(
    producto_id: int,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    recetas_service.eliminar_receta(db, producto_id)
