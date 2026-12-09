"""
Catálogos públicos que consume el frontend: empresa, horarios, métodos de
pago y unidades. Solo lectura; no tocan el esquema.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.services import configuracion as configuracion_service
from app import models, schemas
from app.database import get_db

router = APIRouter(tags=["Catálogos"])

NOMBRES_DIA = {1: "Lun", 2: "Mar", 3: "Mié", 4: "Jue", 5: "Vie", 6: "Sáb", 7: "Dom"}


def _hora(valor):
    return valor.strftime("%I:%M %p").lstrip("0").replace("AM", "a.m.").replace("PM", "p.m.")


@router.get("/empresa", response_model=schemas.EmpresaOut)
def obtener_empresa(db: Session = Depends(get_db)):
    empresa = db.query(models.Empresa).first()
    if not empresa:
        raise HTTPException(status_code=404, detail="No hay datos de la empresa")
    return empresa


@router.get("/horarios", response_model=list[schemas.HorarioOut])
def listar_horarios(db: Session = Depends(get_db)):
    filas = (
        db.query(models.HorarioAtencion)
        .order_by(models.HorarioAtencion.dia_semana)
        .all()
    )
    grupos = []
    for fila in filas:
        if fila.cerrado or not fila.abre or not fila.cierra:
            texto = "Cerrado"
        else:
            texto = f"{_hora(fila.abre)}–{_hora(fila.cierra)}"

        if grupos and grupos[-1]["horario"] == texto:
            grupos[-1]["fin"] = fila.dia_semana
        else:
            grupos.append({"inicio": fila.dia_semana, "fin": fila.dia_semana, "horario": texto})

    resultado = []
    for g in grupos:
        if g["inicio"] == g["fin"]:
            dias = NOMBRES_DIA[g["inicio"]]
        elif g["fin"] == g["inicio"] + 1:
            dias = f"{NOMBRES_DIA[g['inicio']]} y {NOMBRES_DIA[g['fin']]}"
        else:
            dias = f"{NOMBRES_DIA[g['inicio']]} a {NOMBRES_DIA[g['fin']]}"
        resultado.append({"dias": dias, "horario": g["horario"]})
    return resultado


@router.get("/metodos-pago", response_model=list[schemas.MetodoPagoOut])
def listar_metodos_pago(db: Session = Depends(get_db)):
    return (
        db.query(models.MetodoPago)
        .filter(models.MetodoPago.activo.is_(True))
        .order_by(models.MetodoPago.id)
        .all()
    )


@router.get("/unidades", response_model=list[schemas.UnidadMedidaOut])
def listar_unidades(db: Session = Depends(get_db)):
    return db.query(models.UnidadMedida).order_by(models.UnidadMedida.id).all()

@router.get("/configuracion/costo-envio", response_model=schemas.CostoEnvioOut)
def obtener_costo_envio(db: Session = Depends(get_db)):
    return {
        "costo_envio_domicilio": configuracion_service.obtener_costo_envio(db)
    }