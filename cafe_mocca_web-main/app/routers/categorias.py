"""
Endpoints de categorías.

Lectura pública; crear, editar y eliminar exigen rol admin. La lógica y las
transacciones viven en `app/services/categorias.py`.
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.dependencies import get_current_admin
from app.services import categorias as categorias_service

router = APIRouter(prefix="/categorias", tags=["Categorías"])


@router.get("/", response_model=list[schemas.CategoriaOut])
def listar_categorias(db: Session = Depends(get_db)):
    return categorias_service.listar_categorias(db)


@router.post(
    "/",
    response_model=schemas.CategoriaOut,
    status_code=status.HTTP_201_CREATED,
)
def crear_categoria(
    datos: schemas.CategoriaCreate,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    return categorias_service.crear_categoria(db, datos)


@router.put("/{categoria_id}", response_model=schemas.CategoriaOut)
def actualizar_categoria(
    categoria_id: int,
    datos: schemas.CategoriaCreate,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    return categorias_service.actualizar_categoria(db, categoria_id, datos)


@router.delete("/{categoria_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_categoria(
    categoria_id: int,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    categorias_service.eliminar_categoria(db, categoria_id)
