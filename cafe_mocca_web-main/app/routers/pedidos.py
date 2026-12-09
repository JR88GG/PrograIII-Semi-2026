"""Endpoints de pedidos."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.dependencies import get_current_admin, get_current_user

from app import models, schemas
from app.database import get_db
from app.services import pedidos as pedidos_service

router = APIRouter(prefix="/pedidos", tags=["Pedidos"])


@router.post("/", response_model=schemas.PedidoOut, status_code=status.HTTP_201_CREATED)
def crear_pedido(
    datos: schemas.PedidoCreate,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_current_user),
):
    return pedidos_service.crear_pedido(db, datos, usuario)


@router.get("/mios", response_model=list[schemas.PedidoOut])
def listar_mis_pedidos(
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_current_user),
):
    return pedidos_service.listar_pedidos_usuario(db, usuario.id)


@router.get("/{pedido_id}", response_model=schemas.PedidoOut)
def ver_pedido(
    pedido_id: int,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_current_user),
):
    pedido = pedidos_service.obtener_pedido(db, pedido_id)
    if not pedido:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Pedido no encontrado"
        )

    es_admin = usuario.rol == models.RolUsuario.admin
    if not es_admin and pedido.usuario_id != usuario.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permiso para ver este pedido",
        )
    return pedido
    
@router.get("", response_model=list[schemas.PedidoOut])
def listar_pedidos(
    estado: str | None = None,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    return pedidos_service.listar_pedidos(db, estado=estado)


@router.patch("/{pedido_id}/estado", response_model=schemas.PedidoOut)
def cambiar_estado(
    pedido_id: int,
    datos: schemas.PedidoEstadoUpdate,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(get_current_admin),
):
    return pedidos_service.actualizar_estado(db, pedido_id, datos.estado)