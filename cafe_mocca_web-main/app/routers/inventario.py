"""
Inventario de producto terminado (tabla inventario_producto).

Catálogo es público; el stock es información operativa: todo este módulo
exige JWT de admin. La lógica vive en app/services/inventario.py.
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.dependencies import get_current_admin
from app.services import inventario as inventario_service

router = APIRouter(prefix="/inventario", tags=["Inventario"])


@router.get("/", response_model=list[schemas.InventarioProductoOut])
def listar_inventario(
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    return inventario_service.listar_inventario(db)


@router.post(
    "/{producto_id}",
    response_model=schemas.InventarioProductoOut,
    status_code=status.HTTP_201_CREATED,
)
def crear_inventario(
    producto_id: int,
    datos: schemas.InventarioProductoCreate,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    return inventario_service.crear_fila_inventario(
        db,
        producto_id=producto_id,
        cantidad_disponible=datos.cantidad_disponible,
        stock_minimo=datos.stock_minimo,
    )


@router.put("/{producto_id}", response_model=schemas.InventarioProductoOut)
def actualizar_inventario(
    producto_id: int,
    datos: schemas.InventarioProductoUpdate,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    return inventario_service.actualizar_fila(db, producto_id=producto_id, datos=datos)