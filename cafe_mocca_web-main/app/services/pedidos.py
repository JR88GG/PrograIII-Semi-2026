"""
Lógica de negocio de pedidos.

Reglas:
- Los precios salen de productos.precio_base, nunca del cliente.
- Los recargos salen de opciones_personalizacion (no del navegador).
- El envío sale de la tabla configuracion.
- El stock se bloquea con SELECT ... FOR UPDATE antes de descontar.
- Todo se confirma en una sola transacción.
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload
from app import models, schemas
from app.services import configuracion as configuracion_service
from app.services import costos as costos_service

TRANSICIONES_ESTADO = {
    models.EstadoPedido.recibido: {
        models.EstadoPedido.en_preparacion,
        models.EstadoPedido.cancelado,
    },
    models.EstadoPedido.en_preparacion: {
        models.EstadoPedido.listo,
        models.EstadoPedido.cancelado,
    },
    models.EstadoPedido.listo: {
        models.EstadoPedido.entregado,
        models.EstadoPedido.cancelado,
    },
    models.EstadoPedido.entregado: set(),
    models.EstadoPedido.cancelado: set(),
}

def _ahora() -> datetime:
    return datetime.now(timezone.utc)


def _como_utc(fecha: datetime) -> datetime: 
    return fecha if fecha.tzinfo else fecha.replace(tzinfo=timezone.utc)


def _consulta_con_relaciones(db: Session):
    return db.query(models.Pedido).options(
        joinedload(models.Pedido.metodo_pago),
        joinedload(models.Pedido.detalles).joinedload(models.DetallePedido.producto),
        joinedload(models.Pedido.detalles)
        .joinedload(models.DetallePedido.personalizacion)
        .joinedload(models.Personalizacion.opciones)
        .joinedload(models.PersonalizacionOpcion.opcion),
    )


def obtener_pedido(db: Session, pedido_id: int):
    return (
        _consulta_con_relaciones(db)
        .filter(models.Pedido.id == pedido_id)
        .first()
    )


def listar_pedidos_usuario(db: Session, usuario_id: int):
    return (
        _consulta_con_relaciones(db)
        .filter(models.Pedido.usuario_id == usuario_id)
        .order_by(models.Pedido.fecha.desc())
        .all()
    )


def crear_pedido(
    db: Session, datos: schemas.PedidoCreate, usuario: models.Usuario
):
    try:
        metodo = (
            db.query(models.MetodoPago)
            .filter(models.MetodoPago.id == datos.metodo_pago_id)
            .first()
        )
        if not metodo or not metodo.activo:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Método de pago inválido o inactivo",
            )

        tipo_entrega = models.TipoEntrega(datos.tipo_entrega)
        direccion = (datos.direccion_entrega or "").strip() or None
        if tipo_entrega == models.TipoEntrega.domicilio and not direccion:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La entrega a domicilio requiere dirección",
            )

        costo_envio = (
            configuracion_service.obtener_costo_envio(db)
            if tipo_entrega == models.TipoEntrega.domicilio
            else Decimal("0.00")
        )

        fecha_programada = (
            _como_utc(datos.fecha_entrega_programada)
            if datos.fecha_entrega_programada
            else None
        )

        preparados = []
        subtotal = Decimal("0.00")

        for item in sorted(datos.detalles, key=lambda d: d.producto_id):
            producto = (
                db.query(models.Producto)
                .filter(models.Producto.id == item.producto_id)
                .first()
            )
            if not producto or not producto.activo:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"El producto {item.producto_id} no está disponible",
                )
            if item.personalizacion is not None and not producto.es_personalizable:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"{producto.nombre} no admite personalización",
                )

            if producto.disponibilidad == "bajo_pedido":
                horas = max(int(producto.horas_anticipacion or 0), 24)
                minimo = _ahora() + timedelta(hours=horas)
                fecha_programada = (
                    minimo if fecha_programada is None else max(fecha_programada, minimo)
                )

            pers_data = item.personalizacion
            if pers_data and pers_data.fecha_entrega_deseada:
                deseada = _como_utc(pers_data.fecha_entrega_deseada)
                fecha_programada = (
                    deseada if fecha_programada is None else max(fecha_programada, deseada)
                )

            inventario = (
                db.query(models.InventarioProducto)
                .filter(models.InventarioProducto.producto_id == producto.id)
                .with_for_update()
                .first()
            )
            if inventario is not None:
                if inventario.cantidad_disponible < item.cantidad:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail=f"Stock insuficiente para {producto.nombre}",
                    )
                inventario.cantidad_disponible -= item.cantidad
                inventario.actualizado_en = _ahora()

            recargo = Decimal("0.00")
            opciones_elegidas = []

            if pers_data and pers_data.opciones:
                ids = list(dict.fromkeys(o.opcion_id for o in pers_data.opciones))
                encontradas = (
                    db.query(models.OpcionPersonalizacion)
                    .filter(models.OpcionPersonalizacion.id.in_(ids))
                    .all()
                )
                por_id = {o.id: o for o in encontradas}
                tipos_exclusivos_usados = set()

                for opcion_id in ids:
                    opcion = por_id.get(opcion_id)
                    if not opcion or not opcion.activa:
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail="Opción de personalización inválida",
                        )
                    if opcion.producto_id is not None and opcion.producto_id != producto.id:
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail="La opción no aplica a este producto",
                        )
                    es_extra = (
                        opcion.tipo_opcion
                        == models.TipoOpcionPersonalizacion.extra
                    )
                    if not es_extra:
                        if opcion.tipo_opcion in tipos_exclusivos_usados:
                            raise HTTPException(
                                status_code=status.HTTP_400_BAD_REQUEST,
                                detail=(
                                    "Solo se permite una opción de tipo "
                                    f"'{opcion.tipo_opcion.value}' por línea"
                                ),
                            )
                        tipos_exclusivos_usados.add(opcion.tipo_opcion)
                    recargo += opcion.recargo
                    opciones_elegidas.append((opcion, opcion.recargo))

            subtotal += (producto.precio_base + recargo) * item.cantidad
            preparados.append((item, producto, recargo, opciones_elegidas, pers_data))

        momento = _ahora()
        if fecha_programada is not None and fecha_programada <= momento:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="fecha_entrega_programada debe ser futura",
            )

        pedido = models.Pedido(
            usuario_id=usuario.id,
            fecha=momento,
            tipo_entrega=tipo_entrega,
            direccion_entrega=direccion,
            metodo_pago_id=metodo.id,
            contacto_nombre=datos.contacto_nombre.strip(),
            contacto_telefono=datos.contacto_telefono.strip(),
            notas=datos.notas,
            fecha_entrega_programada=fecha_programada,
            subtotal=subtotal,
            costo_envio=costo_envio,
            total=subtotal + costo_envio,
        )
        db.add(pedido)
        db.flush()

        for item, producto, recargo, opciones_elegidas, pers_data in preparados:
            costo_unitario = costos_service.costo_unitario_producto(db, producto.id)
            detalle = models.DetallePedido(
                pedido_id=pedido.id,
                producto_id=producto.id,
                cantidad=item.cantidad,
                precio_aplicado=producto.precio_base,
                recargo_personalizacion=recargo,
                costo_unitario_estimado=costo_unitario,
            )
            db.add(detalle)
            db.flush()

            if pers_data is not None:
                db.add(
                    models.Personalizacion(
                        detalle_pedido_id=detalle.id,
                        dedicatoria=pers_data.dedicatoria,
                        notas=pers_data.notas,
                    )
                )
                for opcion, recargo_aplicado in opciones_elegidas:
                    db.add(
                        models.PersonalizacionOpcion(
                            detalle_pedido_id=detalle.id,
                            opcion_id=opcion.id,
                            recargo_aplicado=recargo_aplicado,
                        )
                    )

        db.commit()

    except HTTPException:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No se pudo registrar el pedido: datos inválidos",
        )
    except Exception:
        db.rollback()
        raise

    return obtener_pedido(db, pedido.id)

def listar_pedidos(db: Session, estado: str | None = None):
    consulta = _consulta_con_relaciones(db)
    if estado:
        try:
            consulta = consulta.filter(
                models.Pedido.estado == models.EstadoPedido(estado)
            )
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Estado de pedido inválido",
            )
    return consulta.order_by(models.Pedido.fecha.desc()).all()


def actualizar_estado(db: Session, pedido_id: int, nuevo_estado: str):
    try:
        pedido = (
            db.query(models.Pedido)
            .filter(models.Pedido.id == pedido_id)
            .with_for_update()
            .first()
        )
        if not pedido:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Pedido no encontrado",
            )

        actual = pedido.estado
        nuevo = models.EstadoPedido(nuevo_estado)

        if nuevo == actual:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El pedido ya está en ese estado",
            )

        permitidos = TRANSICIONES_ESTADO.get(actual, set())
        if nuevo not in permitidos:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Transición no permitida: {actual.value} → {nuevo.value}",
            )

        if nuevo == models.EstadoPedido.cancelado:
            detalles = (
                db.query(models.DetallePedido)
                .filter(models.DetallePedido.pedido_id == pedido.id)
                .order_by(models.DetallePedido.producto_id)
                .all()
            )
            for detalle in detalles:
                inventario = (
                    db.query(models.InventarioProducto)
                    .filter(
                        models.InventarioProducto.producto_id == detalle.producto_id
                    )
                    .with_for_update()
                    .first()
                )
                if inventario is not None:
                    inventario.cantidad_disponible += detalle.cantidad
                    inventario.actualizado_en = _ahora()

        pedido.estado = nuevo
        db.commit()

    except HTTPException:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No se pudo actualizar el estado del pedido",
        )
    except Exception:
        db.rollback()
        raise

    return obtener_pedido(db, pedido_id)