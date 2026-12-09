"""Cálculo del costo unitario de un producto.

Prioridad:
1. Receta activa del producto (costo real de los insumos).
2. Promedio del costo histórico registrado en `detalle_pedido`.
3. `None` si no hay información suficiente.
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import func
from sqlalchemy.orm import Session

from app import models

CUATRO_DECIMALES = Decimal("0.0001")
DIAS_HISTORIAL_COSTO = 90


def _redondear(valor: Decimal) -> Decimal:
    return valor.quantize(CUATRO_DECIMALES, rounding=ROUND_HALF_UP)


def costo_desde_receta(db: Session, producto_id: int) -> Decimal | None:
    """Costo unitario a partir de la receta activa, o `None` si no aplica."""
    receta = (
        db.query(models.Receta)
        .filter(
            models.Receta.producto_id == producto_id,
            models.Receta.activa.is_(True),
        )
        .first()
    )
    if receta is None or receta.rinde_cantidad is None or receta.rinde_cantidad <= 0:
        return None
    if not receta.insumos:
        return None

    total = Decimal("0")
    for linea in receta.insumos:
        insumo = linea.insumo
        unidad_receta = linea.unidad
        unidad_insumo = insumo.unidad if insumo is not None else None
        if insumo is None or unidad_receta is None or unidad_insumo is None:
            return None
        if unidad_receta.tipo != unidad_insumo.tipo:
            return None
        if not unidad_receta.factor_a_base or not unidad_insumo.factor_a_base:
            return None

        cantidad_convertida = (
            linea.cantidad
            * unidad_receta.factor_a_base
            / unidad_insumo.factor_a_base
        )
        total += cantidad_convertida * insumo.costo_promedio

    return _redondear(total / receta.rinde_cantidad)


def costo_desde_historial(db: Session, producto_id: int) -> Decimal | None:
    """Promedio de costos registrados en pedidos no cancelados (90 días)."""
    corte = datetime.now(timezone.utc) - timedelta(days=DIAS_HISTORIAL_COSTO)
    promedio = (
        db.query(func.avg(models.DetallePedido.costo_unitario_estimado))
        .join(models.Pedido, models.Pedido.id == models.DetallePedido.pedido_id)
        .filter(
            models.DetallePedido.producto_id == producto_id,
            models.DetallePedido.costo_unitario_estimado.isnot(None),
            models.Pedido.estado != models.EstadoPedido.cancelado,
            models.Pedido.fecha >= corte,
        )
        .scalar()
    )
    if promedio is None:
        return None
    return _redondear(Decimal(promedio))


def costo_unitario_producto(db: Session, producto_id: int) -> Decimal | None:
    """Costo unitario con prioridad receta -> historial -> `None`."""
    costo = costo_desde_receta(db, producto_id)
    if costo is not None:
        return costo
    return costo_desde_historial(db, producto_id)
