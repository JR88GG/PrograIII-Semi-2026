"""
Lógica de negocio del inventario de producto terminado.

Aquí viven las reglas y la gestión de transacciones. Los routers solo
traducen HTTP; estos servicios se pueden probar sin levantar la API.
"""

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app import models, schemas


def listar_inventario(db: Session):
    return (
        db.query(models.InventarioProducto)
        .options(joinedload(models.InventarioProducto.producto))
        .order_by(models.InventarioProducto.producto_id)
        .all()
    )


def crear_fila_inventario(
    db: Session,
    producto_id: int,
    cantidad_disponible: int,
    stock_minimo: int,
) -> models.InventarioProducto:
    producto = (
        db.query(models.Producto)
        .filter(models.Producto.id == producto_id)
        .first()
    )
    if not producto:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Producto no encontrado")
    if not producto.activo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede crear inventario de un producto inactivo",
        )
    if producto.disponibilidad != "inmediata":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Solo los productos de disponibilidad 'inmediata' llevan inventario",
        )

    fila = models.InventarioProducto(
        producto_id=producto_id,
        cantidad_disponible=cantidad_disponible,
        stock_minimo=stock_minimo,
    )
    db.add(fila)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ese producto ya tiene una fila de inventario",
        )
    except Exception:
        db.rollback()
        raise
    db.refresh(fila)
    return fila


def actualizar_fila(
    db: Session,
    producto_id: int,
    datos: schemas.InventarioProductoUpdate,
) -> models.InventarioProducto:
    fila = (
        db.query(models.InventarioProducto)
        .filter(models.InventarioProducto.producto_id == producto_id)
        .with_for_update()
        .first()
    )
    if not fila:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ese producto no tiene fila de inventario",
        )

    cambios = datos.model_dump(exclude_unset=True, exclude_none=True)
    for campo, valor in cambios.items():
        setattr(fila, campo, valor)

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(fila)
    return fila