"""Lectura de parámetros del negocio almacenados en la tabla `configuracion`."""

from decimal import Decimal, InvalidOperation

from sqlalchemy.orm import Session

from app import models

CLAVE_COSTO_ENVIO = "costo_envio_domicilio"
COSTO_ENVIO_POR_DEFECTO = Decimal("2.50")


def obtener_costo_envio(db: Session) -> Decimal:
    """Devuelve el costo de envío a domicilio vigente.

    La tabla guarda `valor` como varchar; se convierte a Decimal.
    Si la fila falta o está corrupta, se usa un valor seguro.
    """
    fila = (
        db.query(models.Configuracion)
        .filter(models.Configuracion.clave == CLAVE_COSTO_ENVIO)
        .first()
    )
    if fila is None:
        return COSTO_ENVIO_POR_DEFECTO
    try:
        return Decimal(fila.valor)
    except (InvalidOperation, ValueError):
        return COSTO_ENVIO_POR_DEFECTO