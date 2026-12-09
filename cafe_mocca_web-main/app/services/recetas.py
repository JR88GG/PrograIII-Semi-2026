"""Lógica de negocio de las recetas (ficha técnica de cada producto).

Reglas:
- Un producto puede tener varias recetas históricas, pero solo una activa.
- La unidad de la línea debe ser del mismo tipo que la unidad del insumo
  (peso con peso, volumen con volumen, conteo con conteo).
- El costo unitario se calcula con `app.services.costos`, que convierte
  unidades usando `factor_a_base` y usa el costo promedio del insumo.
"""

from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app import models, schemas
from app.services import costos as costos_service


def _receta_activa(db: Session, producto_id: int) -> models.Receta | None:
    return (
        db.query(models.Receta)
        .options(
            selectinload(models.Receta.insumos).selectinload(
                models.RecetaInsumo.insumo
            ),
            selectinload(models.Receta.insumos).selectinload(
                models.RecetaInsumo.unidad
            ),
        )
        .filter(
            models.Receta.producto_id == producto_id,
            models.Receta.activa.is_(True),
        )
        .order_by(models.Receta.id)
        .first()
    )


def _producto_o_404(db: Session, producto_id: int) -> models.Producto:
    producto = db.get(models.Producto, producto_id)
    if producto is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Producto no encontrado",
        )
    return producto


def _serializar(db: Session, receta: models.Receta) -> dict:
    producto = receta.producto or db.get(models.Producto, receta.producto_id)
    costo_unitario = costos_service.costo_desde_receta(db, receta.producto_id)
    costo_total = None
    if costo_unitario is not None:
        costo_total = (costo_unitario * receta.rinde_cantidad).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    lineas = [
        {
            "insumo_id": linea.insumo_id,
            "cantidad": linea.cantidad,
            "unidad_medida_id": linea.unidad_medida_id,
            "insumo": linea.insumo,
            "unidad": linea.unidad,
        }
        for linea in receta.insumos
    ]

    return {
        "id": receta.id,
        "producto_id": receta.producto_id,
        "producto_nombre": producto.nombre if producto else "",
        "nombre": receta.nombre,
        "rinde_cantidad": receta.rinde_cantidad,
        "activa": receta.activa,
        "creado_en": receta.creado_en,
        "precio_base": producto.precio_base if producto else Decimal("0"),
        "insumos": lineas,
        "costo_unitario": costo_unitario,
        "costo_total": costo_total,
    }


def obtener_receta(db: Session, producto_id: int) -> dict:
    receta = _receta_activa(db, producto_id)
    if receta is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ese producto todavía no tiene receta",
        )
    return _serializar(db, receta)


def guardar_cabecera(
    db: Session, producto_id: int, datos: schemas.RecetaCabeceraUpdate
) -> dict:
    _producto_o_404(db, producto_id)
    receta = _receta_activa(db, producto_id)

    try:
        if receta is None:
            receta = models.Receta(
                producto_id=producto_id,
                nombre=datos.nombre,
                rinde_cantidad=datos.rinde_cantidad,
                activa=True,
            )
            db.add(receta)
        else:
            receta.nombre = datos.nombre
            receta.rinde_cantidad = datos.rinde_cantidad
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No se pudo guardar la cabecera de la receta",
        )
    except Exception:
        db.rollback()
        raise

    return obtener_receta(db, producto_id)


def agregar_insumo(
    db: Session, producto_id: int, datos: schemas.RecetaInsumoCreate
) -> dict:
    _producto_o_404(db, producto_id)

    insumo = db.get(models.Insumo, datos.insumo_id)
    if insumo is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Insumo no encontrado",
        )
    if not insumo.activo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El insumo está inactivo",
        )

    unidad = db.get(models.UnidadMedida, datos.unidad_medida_id)
    if unidad is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La unidad de medida no existe",
        )
    unidad_insumo = insumo.unidad
    if unidad_insumo is None or unidad.tipo != unidad_insumo.tipo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La unidad de la receta debe ser del mismo tipo que la del insumo",
        )

    receta = _receta_activa(db, producto_id)
    try:
        if receta is None:
            receta = models.Receta(
                producto_id=producto_id,
                nombre="Receta base",
                rinde_cantidad=Decimal("1"),
                activa=True,
            )
            db.add(receta)
            db.flush()

        linea = db.get(models.RecetaInsumo, (receta.id, insumo.id))
        if linea is None:
            db.add(
                models.RecetaInsumo(
                    receta_id=receta.id,
                    insumo_id=insumo.id,
                    cantidad=datos.cantidad,
                    unidad_medida_id=unidad.id,
                )
            )
        else:
            linea.cantidad = datos.cantidad
            linea.unidad_medida_id = unidad.id

        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No se pudo guardar el insumo en la receta",
        )
    except Exception:
        db.rollback()
        raise

    return obtener_receta(db, producto_id)


def quitar_insumo(db: Session, producto_id: int, insumo_id: int) -> dict:
    receta = _receta_activa(db, producto_id)
    if receta is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ese producto todavía no tiene receta",
        )

    linea = db.get(models.RecetaInsumo, (receta.id, insumo_id))
    if linea is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ese insumo no está en la receta",
        )

    try:
        db.delete(linea)
        db.commit()
    except Exception:
        db.rollback()
        raise

    return obtener_receta(db, producto_id)


def eliminar_receta(db: Session, producto_id: int) -> None:
    receta = _receta_activa(db, producto_id)
    if receta is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ese producto todavía no tiene receta",
        )

    try:
        db.delete(receta)
        db.commit()
    except Exception:
        db.rollback()
        raise
