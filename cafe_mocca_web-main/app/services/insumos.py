"""
Lógica de negocio de insumos (materia prima).

Reglas:
- stock_actual solo cambia junto con un movimiento (kárdex).
- Ninguna salida puede dejar stock negativo.
- entrada_compra exige costo_unitario y recalcula el costo promedio ponderado.
- merma y ajustes exigen notas (también lo impone la BD).
"""

from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app import models, schemas

TIPOS_SALIDA = {"salida_consumo", "merma", "ajuste_negativo"}
CUATRO_DECIMALES = Decimal("0.0001")
TRES_DECIMALES = Decimal("0.001")


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


def _consulta_insumos(db: Session):
    return db.query(models.Insumo).options(joinedload(models.Insumo.unidad))


def listar_insumos(db: Session):
    return _consulta_insumos(db).order_by(models.Insumo.nombre).all()


def crear_insumo(db: Session, datos: schemas.InsumoCreate):
    unidad = db.get(models.UnidadMedida, datos.unidad_medida_id)
    if unidad is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unidad de medida inválida",
        )

    insumo = models.Insumo(
        nombre=datos.nombre.strip(),
        tipo=datos.tipo,
        unidad_medida_id=unidad.id,
        stock_actual=Decimal("0"),
        stock_minimo=datos.stock_minimo,
        costo_promedio=Decimal("0"),
        activo=True,
    )
    db.add(insumo)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe un insumo con ese nombre",
        )
    except Exception:
        db.rollback()
        raise

    return _consulta_insumos(db).filter(models.Insumo.id == insumo.id).first()


def _consulta_movimientos(db: Session):
    return db.query(models.MovimientoInventario).options(
        joinedload(models.MovimientoInventario.insumo).joinedload(
            models.Insumo.unidad
        )
    )


def listar_movimientos(
    db: Session, insumo_id: int | None = None, limite: int = 100
):
    consulta = _consulta_movimientos(db)
    if insumo_id is not None:
        consulta = consulta.filter(
            models.MovimientoInventario.insumo_id == insumo_id
        )
    return (
        consulta.order_by(
            models.MovimientoInventario.fecha.desc(),
            models.MovimientoInventario.id.desc(),
        )
        .limit(limite)
        .all()
    )


def registrar_movimiento(
    db: Session,
    insumo_id: int,
    datos: schemas.MovimientoInventarioCreate,
    usuario: models.Usuario,
):
    try:
        insumo = (
            db.query(models.Insumo)
            .filter(models.Insumo.id == insumo_id)
            .with_for_update()
            .first()
        )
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

        cantidad = datos.cantidad.quantize(
            TRES_DECIMALES, rounding=ROUND_HALF_UP
        )

        if datos.tipo in TIPOS_SALIDA and insumo.stock_actual < cantidad:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Stock insuficiente: disponible {insumo.stock_actual}",
            )

        if datos.tipo in TIPOS_SALIDA:
            insumo.stock_actual = insumo.stock_actual - cantidad
        else:
            stock_previo = insumo.stock_actual
            insumo.stock_actual = stock_previo + cantidad

            if datos.tipo == "entrada_compra" and datos.costo_unitario is not None:
                valor_previo = stock_previo * insumo.costo_promedio
                valor_nuevo = cantidad * datos.costo_unitario
                if insumo.stock_actual > 0:
                    insumo.costo_promedio = (
                        (valor_previo + valor_nuevo) / insumo.stock_actual
                    ).quantize(CUATRO_DECIMALES, rounding=ROUND_HALF_UP)

        insumo.actualizado_en = _ahora()

        movimiento = models.MovimientoInventario(
            insumo_id=insumo.id,
            tipo=datos.tipo,
            cantidad=cantidad,
            costo_unitario=(
                datos.costo_unitario if datos.tipo == "entrada_compra" else None
            ),
            usuario_id=usuario.id,
            fecha=_ahora(),
            notas=(datos.notas or "").strip() or None,
        )
        db.add(movimiento)
        db.commit()

    except HTTPException:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No se pudo registrar el movimiento: datos inválidos",
        )
    except Exception:
        db.rollback()
        raise

    return _consulta_movimientos(db).filter(
        models.MovimientoInventario.id == movimiento.id
    ).first()