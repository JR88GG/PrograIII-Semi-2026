"""Motor de sugerencias de producción y precio (guía 5.10).

No usa ML ni servicios externos: es un motor de decisiones basado en el
historial de ventas, el stock y el costo de referencia del producto.

Reglas:
- Solo se consideran pedidos no cancelados.
- Los días se agrupan en la zona horaria America/El_Salvador.
- El dinero se calcula con Decimal.
"""

import re
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP
from urllib.parse import quote

from sqlalchemy import func
from sqlalchemy.orm import Session

from app import models
from app.services import costos as costos_service

try:
    from zoneinfo import ZoneInfo

    ZONA_SV = ZoneInfo("America/El_Salvador")
except Exception:
    # Windows puede no tener la base tzdata instalada. El Salvador usa UTC-6
    # todo el año, así que el desplazamiento fijo es equivalente.
    ZONA_SV = timezone(timedelta(hours=-6), "America/El_Salvador")

DIAS_MIN_HISTORIAL = 14
DIAS_PROMEDIO = 14
DIAS_VENTANA_DEMANDA = 28
DIAS_MEJOR_DIA = 30

FACTOR_PRODUCCION = Decimal("1.10")
UMBRAL_ALTO = Decimal("1.20")
UMBRAL_BAJO = Decimal("0.80")
AJUSTE = Decimal("0.05")
TOPE = Decimal("0.10")
MARGEN_POR_DEFECTO = Decimal("30")

ESTADOS_VALIDOS = ("pendiente", "aceptada", "descartada")
DIAS_SEMANA = (
    "lunes",
    "martes",
    "miércoles",
    "jueves",
    "viernes",
    "sábado",
    "domingo",
)


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


def _dos(valor: Decimal) -> Decimal:
    return valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _cuatro(valor: Decimal) -> Decimal:
    return valor.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def _dia_local():
    """Expresión SQL: fecha (date) del pedido en hora de El Salvador."""
    return func.date(func.timezone("America/El_Salvador", models.Pedido.fecha))


def _inicio_utc(dia: date) -> datetime:
    return datetime.combine(dia, time.min, tzinfo=ZONA_SV).astimezone(timezone.utc)


def historial_diario(
    db: Session, producto_id: int, fecha_ref: date, dias: int = DIAS_PROMEDIO
) -> dict:
    """Ventas por día local en una ventana densa (días sin venta = 0)."""
    inicio = fecha_ref - timedelta(days=dias - 1)
    fin = fecha_ref + timedelta(days=1)
    dia_local = _dia_local()

    filas = (
        db.query(dia_local.label("dia"), func.sum(models.DetallePedido.cantidad))
        .select_from(models.DetallePedido)
        .join(models.Pedido, models.Pedido.id == models.DetallePedido.pedido_id)
        .filter(
            models.DetallePedido.producto_id == producto_id,
            models.Pedido.estado != models.EstadoPedido.cancelado,
            models.Pedido.fecha >= _inicio_utc(inicio),
            models.Pedido.fecha < _inicio_utc(fin),
        )
        .group_by(dia_local)
        .all()
    )

    ventas = {inicio + timedelta(days=k): 0 for k in range(dias)}
    for dia, total in filas:
        if dia in ventas:
            ventas[dia] = int(total or 0)
    return ventas


def primera_venta(db: Session, producto_id: int) -> date | None:
    return (
        db.query(func.min(_dia_local()))
        .select_from(models.DetallePedido)
        .join(models.Pedido, models.Pedido.id == models.DetallePedido.pedido_id)
        .filter(
            models.DetallePedido.producto_id == producto_id,
            models.Pedido.estado != models.EstadoPedido.cancelado,
        )
        .scalar()
    )


def stock_disponible(db: Session, producto_id: int) -> int:
    inventario = db.get(models.InventarioProducto, producto_id)
    return int(inventario.cantidad_disponible) if inventario else 0


def costo_referencia(db: Session, producto_id: int) -> Decimal | None:
    return costos_service.costo_unitario_producto(db, producto_id)


def margen_minimo_pct(db: Session) -> Decimal:
    fila = (
        db.query(models.Configuracion)
        .filter(models.Configuracion.clave == "margen_minimo_pct")
        .first()
    )
    if fila is None:
        return MARGEN_POR_DEFECTO
    try:
        return Decimal(fila.valor)
    except (ValueError, ArithmeticError):
        return MARGEN_POR_DEFECTO


def calcular_demanda(ventas_por_dia: dict, fecha_ref: date):
    """Devuelve (demanda_esperada, promedio_14, indice) como Decimal."""
    total_14 = sum(
        ventas_por_dia.get(fecha_ref - timedelta(days=k), 0)
        for k in range(DIAS_PROMEDIO)
    )
    promedio_general = Decimal(total_14) / Decimal(DIAS_PROMEDIO)

    ocurrencias = []
    for k in range(1, 5):
        dia = fecha_ref - timedelta(days=7 * k)
        if dia in ventas_por_dia:
            ocurrencias.append(ventas_por_dia[dia])

    if len(ocurrencias) == 4:
        demanda_esperada = Decimal(sum(ocurrencias)) / Decimal(4)
    else:
        demanda_esperada = promedio_general

    if promedio_general > 0:
        indice = demanda_esperada / promedio_general
    else:
        indice = Decimal("1")

    return _cuatro(demanda_esperada), _cuatro(promedio_general), _cuatro(indice)


def calcular_cantidad(demanda_esperada: Decimal, stock: int) -> int:
    objetivo = demanda_esperada * FACTOR_PRODUCCION - Decimal(stock)
    if objetivo <= 0:
        return 0
    return int(objetivo.to_integral_value(rounding=ROUND_CEILING))


def calcular_precio(
    precio_base: Decimal,
    indice: Decimal,
    costo_ref: Decimal | None,
    margen_pct: Decimal,
) -> Decimal | None:
    if costo_ref is None:
        return None

    base = Decimal(precio_base)
    precio = base
    if indice >= UMBRAL_ALTO:
        precio = base * (Decimal("1") + AJUSTE)
    elif indice <= UMBRAL_BAJO:
        precio = base * (Decimal("1") - AJUSTE)

    minimo = base * (Decimal("1") - TOPE)
    maximo = base * (Decimal("1") + TOPE)
    precio = min(max(precio, minimo), maximo)

    piso = costo_ref * (Decimal("1") + margen_pct / Decimal("100"))
    if piso > maximo:
        return None
    if precio < piso:
        precio = piso
    return _dos(precio)


def _consulta_vista(db: Session):
    return (
        db.query(
            models.SugerenciaIA,
            models.Producto.nombre,
            models.Producto.precio_base,
            models.Producto.categoria_id,
            models.Categoria.nombre,
            models.InventarioProducto.cantidad_disponible,
        )
        .join(models.Producto, models.Producto.id == models.SugerenciaIA.producto_id)
        .join(models.Categoria, models.Categoria.id == models.Producto.categoria_id)
        .outerjoin(
            models.InventarioProducto,
            models.InventarioProducto.producto_id == models.Producto.id,
        )
    )


def _a_dict(fila) -> dict:
    sugerencia, nombre, precio_base, categoria_id, categoria, stock = fila
    return {
        "id": sugerencia.id,
        "producto_id": sugerencia.producto_id,
        "producto_nombre": nombre,
        "categoria_id": categoria_id,
        "categoria_nombre": categoria,
        "fecha_calculo": sugerencia.fecha_calculo,
        "precio_base": precio_base,
        "precio_sugerido": sugerencia.precio_sugerido,
        "cantidad_sugerida": sugerencia.cantidad_sugerida,
        "costo_unitario_ref": sugerencia.costo_unitario_ref,
        "estado": sugerencia.estado,
        "stock_disponible": int(stock) if stock is not None else 0,
    }


def generar_sugerencias(db: Session, fecha_ref: date | None = None) -> dict:
    """Recalcula la tanda de sugerencias pendientes para productos activos."""
    if fecha_ref is None:
        fecha_ref = _ahora().astimezone(ZONA_SV).date()

    creadas = 0
    omitidas_sin_historial = 0
    omitidas_sin_datos = 0
    momento = _ahora()

    try:
        db.query(models.SugerenciaIA).filter(
            models.SugerenciaIA.estado == "pendiente"
        ).delete(synchronize_session=False)

        productos = (
            db.query(models.Producto)
            .filter(models.Producto.activo.is_(True))
            .order_by(models.Producto.id)
            .all()
        )
        margen = margen_minimo_pct(db)

        for producto in productos:
            primera = primera_venta(db, producto.id)
            if primera is None or (fecha_ref - primera).days < DIAS_MIN_HISTORIAL:
                omitidas_sin_historial += 1
                continue

            ventas = historial_diario(
                db, producto.id, fecha_ref, dias=DIAS_VENTANA_DEMANDA
            )
            esperada, _promedio, indice = calcular_demanda(ventas, fecha_ref)
            cantidad = calcular_cantidad(
                esperada, stock_disponible(db, producto.id)
            )
            costo = costo_referencia(db, producto.id)
            precio = calcular_precio(producto.precio_base, indice, costo, margen)

            cantidad_final = cantidad if cantidad > 0 else None
            if precio is None and cantidad_final is None:
                omitidas_sin_datos += 1
                continue

            db.add(
                models.SugerenciaIA(
                    producto_id=producto.id,
                    fecha_calculo=momento,
                    precio_sugerido=precio,
                    cantidad_sugerida=cantidad_final,
                    costo_unitario_ref=costo,
                    estado="pendiente",
                )
            )
            creadas += 1

        db.commit()
    except Exception:
        db.rollback()
        raise

    return {
        "fecha_calculo": momento,
        "creadas": creadas,
        "omitidas_sin_historial": omitidas_sin_historial,
        "omitidas_sin_datos": omitidas_sin_datos,
    }


def listar_sugerencias(
    db: Session,
    estado: str = "pendiente",
    producto_id: int | None = None,
    categoria_id: int | None = None,
    limite: int = 50,
) -> list[dict]:
    consulta = _consulta_vista(db)
    if estado != "todas":
        consulta = consulta.filter(models.SugerenciaIA.estado == estado)
    if producto_id is not None:
        consulta = consulta.filter(models.SugerenciaIA.producto_id == producto_id)
    if categoria_id is not None:
        consulta = consulta.filter(models.Producto.categoria_id == categoria_id)
    consulta = consulta.order_by(
        models.SugerenciaIA.fecha_calculo.desc(),
        models.SugerenciaIA.id.desc(),
    ).limit(limite)

    fecha_ref = _ahora().astimezone(ZONA_SV).date()
    return [
        _enriquecer_demanda(db, _a_dict(fila), fecha_ref)
        for fila in consulta.all()
    ]


def _enriquecer_demanda(db: Session, item: dict, fecha_ref: date) -> dict:
    """Agrega el 'por qué' de la sugerencia para mostrarlo en la UI."""
    ventas = historial_diario(
        db, item["producto_id"], fecha_ref, dias=DIAS_VENTANA_DEMANDA
    )
    esperada, _promedio, indice = calcular_demanda(ventas, fecha_ref)
    item["demanda_esperada"] = esperada
    item["indice_demanda"] = indice
    return item


def cambiar_estado(db: Session, sugerencia_id: int, nuevo_estado: str) -> dict:
    from fastapi import HTTPException, status

    if nuevo_estado not in ("aceptada", "descartada"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Estado inválido: solo se permite aceptada o descartada",
        )

    sugerencia = db.get(models.SugerenciaIA, sugerencia_id)
    if sugerencia is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="La sugerencia no existe",
        )
    if sugerencia.estado != "pendiente":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La sugerencia ya fue aceptada o descartada",
        )

    try:
        sugerencia.estado = nuevo_estado
        db.commit()
    except Exception:
        db.rollback()
        raise

    fila = _consulta_vista(db).filter(
        models.SugerenciaIA.id == sugerencia_id
    ).first()
    if fila is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="La sugerencia no existe",
        )
    return _enriquecer_demanda(
        db, _a_dict(fila), _ahora().astimezone(ZONA_SV).date()
    )


def _mejor_dia(db: Session, producto_id: int, fecha_ref: date) -> str | None:
    ventas = historial_diario(db, producto_id, fecha_ref, dias=DIAS_MEJOR_DIA)
    acumulado: dict[int, int] = {}
    conteo: dict[int, int] = {}
    for dia, cantidad in ventas.items():
        indice = dia.weekday()
        acumulado[indice] = acumulado.get(indice, 0) + cantidad
        conteo[indice] = conteo.get(indice, 0) + 1
    if not acumulado:
        return None
    mejor = max(
        acumulado,
        key=lambda indice: (Decimal(acumulado[indice]) / Decimal(conteo[indice]), indice),
    )
    return DIAS_SEMANA[mejor]


def _hashtag(texto: str) -> str:
    limpio = re.sub(r"[^0-9A-Za-zÁÉÍÓÚÜÑáéíóúüñ]", "", texto)
    return f"#{limpio}" if limpio else "#CafeMocca"


def contenido_sugerencia(db: Session, sugerencia_id: int) -> dict:
    from fastapi import HTTPException, status

    fila = _consulta_vista(db).filter(
        models.SugerenciaIA.id == sugerencia_id
    ).first()
    if fila is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="La sugerencia no existe",
        )

    sugerencia, nombre, precio_base, categoria_id, categoria, stock = fila
    producto = sugerencia.producto
    empresa = db.query(models.Empresa).first()
    fecha_ref = _ahora().astimezone(ZONA_SV).date()

    precio_texto = (
        f"${sugerencia.precio_sugerido:.2f}"
        if sugerencia.precio_sugerido is not None
        else None
    )
    cantidad_texto = (
        f"{sugerencia.cantidad_sugerida} unidades"
        if sugerencia.cantidad_sugerida is not None
        else None
    )

    titulo = f"{nombre} recién preparado"
    partes = []
    if cantidad_texto:
        partes.append(f"Hoy preparamos {cantidad_texto} de {nombre}.")
    else:
        partes.append(f"Hoy tenemos {nombre} recién preparado en Café Mocca.")
    if precio_texto:
        partes.append(f"Precio especial: {precio_texto}.")
    partes.append("Ven a disfrutarlo o pídelo a domicilio.")
    copy = " ".join(partes)

    hashtags = ["#CafeMocca", "#ElSalvador", _hashtag(categoria)]
    telefono = (empresa.telefono if empresa else None) or ""
    digitos = re.sub(r"\D", "", telefono)
    if len(digitos) == 8:
        digitos = f"503{digitos}"

    whatsapp_url = None
    if digitos:
        texto = quote(
            f"Hola, quiero pedir {nombre}. {copy}",
            safe="",
        )
        whatsapp_url = f"https://wa.me/{digitos}?text={texto}"

    return {
        "sugerencia_id": sugerencia.id,
        "producto_id": sugerencia.producto_id,
        "titulo": titulo,
        "copy": copy,
        "hashtags": hashtags,
        "cta": "Pide por WhatsApp" if whatsapp_url else "Visítanos en Café Mocca",
        "imagen_url": producto.imagen_url if producto else None,
        "whatsapp_url": whatsapp_url,
        "mejor_dia": _mejor_dia(db, sugerencia.producto_id, fecha_ref),
        "precio_texto": precio_texto,
        "cantidad_texto": cantidad_texto,
    }
