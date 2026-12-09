"""
Lógica de negocio del catálogo de productos.

Reglas:
- La lectura del catálogo es pública y solo devuelve productos activos.
- Crear y editar validan que la categoría exista y que no se repita el
  nombre dentro de la misma categoría (la BD tiene el respaldo final).
- Eliminar es un borrado lógico: se marca `activo = False` para conservar
  el historial de pedidos que referencia el producto.
"""

from fastapi import HTTPException, status
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models, schemas


def listar_productos(
    db: Session,
    buscar: str | None = None,
    categoria_id: int | None = None,
):
    consulta = db.query(models.Producto).filter(models.Producto.activo.is_(True))

    if buscar:
        patron = f"%{buscar.strip()}%"
        consulta = consulta.filter(
            models.Producto.nombre.ilike(patron)
            | models.Producto.descripcion.ilike(patron)
        )
    if categoria_id is not None:
        consulta = consulta.filter(models.Producto.categoria_id == categoria_id)

    return consulta.order_by(models.Producto.nombre).all()


def obtener_producto(db: Session, producto_id: int):
    producto = (
        db.query(models.Producto)
        .filter(models.Producto.id == producto_id)
        .first()
    )
    if not producto:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Producto no encontrado",
        )
    return producto


def listar_opciones_producto(db: Session, producto_id: int):
    existe = (
        db.query(models.Producto.id)
        .filter(models.Producto.id == producto_id)
        .first()
    )
    if not existe:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Producto no encontrado",
        )

    return (
        db.query(models.OpcionPersonalizacion)
        .filter(
            models.OpcionPersonalizacion.activa.is_(True),
            or_(
                models.OpcionPersonalizacion.producto_id.is_(None),
                models.OpcionPersonalizacion.producto_id == producto_id,
            ),
        )
        .order_by(
            models.OpcionPersonalizacion.tipo_opcion,
            models.OpcionPersonalizacion.recargo,
        )
        .all()
    )


def _verificar_categoria(db: Session, categoria_id: int):
    categoria = (
        db.query(models.Categoria)
        .filter(models.Categoria.id == categoria_id)
        .first()
    )
    if not categoria:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La categoría indicada no existe",
        )
    return categoria


def crear_producto(db: Session, datos: schemas.ProductoCreate):
    _verificar_categoria(db, datos.categoria_id)

    ya_existe = (
        db.query(models.Producto)
        .filter(
            models.Producto.categoria_id == datos.categoria_id,
            models.Producto.nombre == datos.nombre,
        )
        .first()
    )
    if ya_existe:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ya existe un producto con ese nombre en esa categoría",
        )

    nueva = models.Producto(
        categoria_id=datos.categoria_id,
        nombre=datos.nombre,
        descripcion=datos.descripcion,
        precio_base=datos.precio_base,
        imagen_url=datos.imagen_url,
        es_personalizable=datos.es_personalizable,
        disponibilidad=datos.disponibilidad,
        horas_anticipacion=datos.horas_anticipacion,
        alergenos=datos.alergenos,
    )
    db.add(nueva)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se pudo crear el producto: datos inválidos o duplicados",
        )
    except Exception:
        db.rollback()
        raise
    db.refresh(nueva)
    return nueva


def actualizar_producto(
    db: Session, producto_id: int, datos: schemas.ProductoCreate
):
    producto = (
        db.query(models.Producto)
        .filter(models.Producto.id == producto_id)
        .first()
    )
    if not producto:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Producto no encontrado",
        )

    if datos.categoria_id != producto.categoria_id:
        _verificar_categoria(db, datos.categoria_id)

    producto.categoria_id = datos.categoria_id
    producto.nombre = datos.nombre
    producto.descripcion = datos.descripcion
    producto.precio_base = datos.precio_base
    producto.imagen_url = datos.imagen_url
    producto.es_personalizable = datos.es_personalizable
    producto.disponibilidad = datos.disponibilidad
    producto.horas_anticipacion = datos.horas_anticipacion
    producto.alergenos = datos.alergenos

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se pudo actualizar: el nombre ya existe en esa categoría",
        )
    except Exception:
        db.rollback()
        raise
    db.refresh(producto)
    return producto


def eliminar_producto(db: Session, producto_id: int):
    producto = (
        db.query(models.Producto)
        .filter(models.Producto.id == producto_id)
        .first()
    )
    if not producto:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Producto no encontrado",
        )

    producto.activo = False
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
