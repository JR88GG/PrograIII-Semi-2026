"""
Lógica de negocio de categorías.

Una categoría agrupa productos. Por eso:
- No se permiten dos categorías con el mismo nombre.
- No se puede eliminar una categoría que todavía tenga productos
  (la FK de la BD lo impide; aquí se traduce a un 409 claro).
"""

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models, schemas


def listar_categorias(db: Session):
    return db.query(models.Categoria).all()


def crear_categoria(db: Session, datos: schemas.CategoriaCreate):
    ya_existe = (
        db.query(models.Categoria)
        .filter(models.Categoria.nombre == datos.nombre)
        .first()
    )
    if ya_existe:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Esa categoría ya existe",
        )

    nueva = models.Categoria(nombre=datos.nombre)
    db.add(nueva)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se pudo crear la categoría: nombre duplicado",
        )
    except Exception:
        db.rollback()
        raise
    db.refresh(nueva)
    return nueva


def actualizar_categoria(
    db: Session, categoria_id: int, datos: schemas.CategoriaCreate
):
    categoria = (
        db.query(models.Categoria)
        .filter(models.Categoria.id == categoria_id)
        .first()
    )
    if not categoria:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Categoría no encontrada",
        )

    categoria.nombre = datos.nombre
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ya existe una categoría con ese nombre",
        )
    except Exception:
        db.rollback()
        raise
    db.refresh(categoria)
    return categoria


def eliminar_categoria(db: Session, categoria_id: int):
    categoria = (
        db.query(models.Categoria)
        .filter(models.Categoria.id == categoria_id)
        .first()
    )
    if not categoria:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Categoría no encontrada",
        )

    db.delete(categoria)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No se puede eliminar: la categoría tiene productos asociados",
        )
    except Exception:
        db.rollback()
        raise
