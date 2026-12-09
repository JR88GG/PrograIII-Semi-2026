"""
Endpoints del catálogo de productos.

El router solo traduce HTTP (dependencias, códigos de respuesta y schemas).
Las reglas de negocio viven en `app/services/productos.py`, de modo que se
puedan probar sin levantar la API.

Seguridad: leer el catálogo es público; crear, editar y eliminar exige un
JWT válido de rol admin (`get_current_admin`).
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.dependencies import get_current_admin
from app.services import productos as productos_service

router = APIRouter(prefix="/productos", tags=["Productos"])


@router.get("/", response_model=list[schemas.ProductoOut])
def listar_productos(
    buscar: str | None = None,
    categoria_id: int | None = None,
    db: Session = Depends(get_db),
):
    return productos_service.listar_productos(
        db, buscar=buscar, categoria_id=categoria_id
    )


@router.get("/{producto_id}", response_model=schemas.ProductoOut)
def obtener_producto(producto_id: int, db: Session = Depends(get_db)):
    return productos_service.obtener_producto(db, producto_id)


@router.get(
    "/{producto_id}/opciones",
    response_model=list[schemas.OpcionPersonalizacionOut],
)
def listar_opciones_producto(producto_id: int, db: Session = Depends(get_db)):
    return productos_service.listar_opciones_producto(db, producto_id)


@router.post(
    "/",
    response_model=schemas.ProductoOut,
    status_code=status.HTTP_201_CREATED,
)
def crear_producto(
    datos: schemas.ProductoCreate,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    return productos_service.crear_producto(db, datos)


@router.put("/{producto_id}", response_model=schemas.ProductoOut)
def actualizar_producto(
    producto_id: int,
    datos: schemas.ProductoCreate,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    return productos_service.actualizar_producto(db, producto_id, datos)


@router.delete("/{producto_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_producto(
    producto_id: int,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    productos_service.eliminar_producto(db, producto_id)
