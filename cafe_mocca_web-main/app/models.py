"""
Modelos de base de datos (SQLAlchemy), uno por cada tabla del diseño
normalizado que está en roadmap_concepto_panaderia_ia.md.

Estas clases describen las tablas, pero no las crean: el esquema real se
define en `cafe_mocca_schema.sql` y la aplicación **no** ejecuta
`Base.metadata.create_all()`.
"""

import enum
from datetime import datetime, timezone

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    Computed,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    Time,
)
from sqlalchemy.orm import relationship

from app.database import Base


class RolUsuario(str, enum.Enum):
    cliente = "cliente"
    admin = "admin"
class EstadoPedido(str, enum.Enum):
    recibido = "recibido"
    en_preparacion = "en_preparacion"
    listo = "listo"
    entregado = "entregado"
    cancelado = "cancelado"


class TipoEntrega(str, enum.Enum):
    recoger = "recoger"
    domicilio = "domicilio"


class TipoOpcionPersonalizacion(str, enum.Enum):
    tamano = "tamano"
    relleno = "relleno"
    sabor = "sabor"
    extra = "extra"


class Empresa(Base):
    __tablename__ = "empresa"

    id = Column(SmallInteger, primary_key=True, default=1)
    nombre_comercial = Column(String(100), nullable=False)
    eslogan = Column(String(100), nullable=True)
    ciudad = Column(String(80), nullable=True)
    pais = Column(String(60), nullable=True)
    telefono = Column(String(20), nullable=True)
    correo = Column(String(150), nullable=True)
    direccion = Column(String(255), nullable=True)
    logo_url = Column(String(255), nullable=True)
    moneda = Column(String(3), nullable=False, default="USD")


class HorarioAtencion(Base):
    __tablename__ = "horarios_atencion"

    id = Column(SmallInteger, primary_key=True)
    dia_semana = Column(SmallInteger, nullable=False, unique=True)
    abre = Column(Time, nullable=True)
    cierra = Column(Time, nullable=True)
    cerrado = Column(Boolean, nullable=False, default=False)


class MetodoPago(Base):
    __tablename__ = "metodos_pago"

    id = Column(SmallInteger, primary_key=True)
    nombre = Column(String(50), nullable=False, unique=True)
    activo = Column(Boolean, nullable=False, default=True)
    requiere_comprobante = Column(Boolean, nullable=False, default=False)


class UnidadMedida(Base):
    __tablename__ = "unidades_medida"

    id = Column(SmallInteger, primary_key=True)
    codigo = Column(String(10), nullable=False, unique=True)
    nombre = Column(String(40), nullable=False)
    tipo = Column(String(10), nullable=False)
    factor_a_base = Column(Numeric(14, 6), nullable=False)
class Configuracion(Base):
    __tablename__ = "configuracion"

    clave = Column(String(60), primary_key=True)
    valor = Column(String(255), nullable=False)
    descripcion = Column(String(255), nullable=True)
class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    rol = Column(Enum(RolUsuario, native_enum=False), default=RolUsuario.cliente, nullable=False)
    creado_en = Column(DateTime, default=datetime.utcnow)

    pedidos = relationship("Pedido", back_populates="usuario")


class Categoria(Base):
    __tablename__ = "categorias"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), unique=True, nullable=False)

    productos = relationship("Producto", back_populates="categoria")


class Producto(Base):
    __tablename__ = "productos"

    id = Column(Integer, primary_key=True, index=True)
    categoria_id = Column(Integer, ForeignKey("categorias.id"), nullable=False, index=True)
    nombre = Column(String(150), nullable=False)
    descripcion = Column(Text, nullable=True)
    precio_base = Column(Numeric(10, 2), nullable=False)
    imagen_url = Column(String(255), nullable=True)
    es_personalizable = Column(Boolean, nullable=False, default=False)
    disponibilidad = Column(String(12), nullable=False, default="inmediata")
    horas_anticipacion = Column(SmallInteger, nullable=False, default=0)
    alergenos = Column(String(255), nullable=True)
    activo = Column(Boolean, nullable=False, default=True)
    creado_en = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    categoria = relationship("Categoria", back_populates="productos")
    inventario = relationship("InventarioProducto", back_populates="producto", uselist=False)
    detalles_pedido = relationship("DetallePedido", back_populates="producto")
    historial_ventas = relationship("HistorialVenta", back_populates="producto")
    sugerencias_ia = relationship("SugerenciaIA", back_populates="producto")
    recetas = relationship("Receta", back_populates="producto")

class InventarioProducto(Base):
    __tablename__ = "inventario_producto"

    producto_id = Column(
        Integer,
        ForeignKey("productos.id", ondelete="CASCADE"),
        primary_key=True,
    )
    cantidad_disponible = Column(Integer, nullable=False, default=0)
    stock_minimo = Column(Integer, nullable=False, default=0)
    actualizado_en = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    producto = relationship("Producto", back_populates="inventario")

class Insumo(Base):
    __tablename__ = "insumos"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(120), unique=True, nullable=False)
    tipo = Column(String(15), nullable=False, default="ingrediente")
    unidad_medida_id = Column(
        SmallInteger,
        ForeignKey("unidades_medida.id", ondelete="RESTRICT"),
        nullable=False,
    )
    stock_actual = Column(Numeric(12, 3), nullable=False, default=0)
    stock_minimo = Column(Numeric(12, 3), nullable=False, default=0)
    costo_promedio = Column(Numeric(12, 4), nullable=False, default=0)
    activo = Column(Boolean, nullable=False, default=True)
    actualizado_en = Column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )

    unidad = relationship("UnidadMedida")
    movimientos = relationship("MovimientoInventario", back_populates="insumo")

    @property
    def estado(self):
        if self.stock_actual <= 0:
            return "Sin stock"
        if self.stock_actual <= self.stock_minimo:
            return "Bajo"
        return "OK"

class MovimientoInventario(Base):
    __tablename__ = "movimientos_inventario"

    id = Column(BigInteger, primary_key=True, index=True)
    insumo_id = Column(
        Integer,
        ForeignKey("insumos.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    tipo = Column(String(20), nullable=False)
    cantidad = Column(Numeric(12, 3), nullable=False)
    costo_unitario = Column(Numeric(12, 4), nullable=True)
    pedido_id = Column(
        Integer, ForeignKey("pedidos.id", ondelete="RESTRICT"), nullable=True
    )
    usuario_id = Column(
        Integer, ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=False
    )
    fecha = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    notas = Column(String(255), nullable=True)

    insumo = relationship("Insumo", back_populates="movimientos")
    usuario = relationship("Usuario")


class Receta(Base):
    __tablename__ = "recetas"

    id = Column(Integer, primary_key=True, index=True)
    producto_id = Column(
        Integer,
        ForeignKey("productos.id", ondelete="RESTRICT"),
        nullable=False,
    )
    nombre = Column(String(100), nullable=False, default="Receta base")
    rinde_cantidad = Column(Numeric(10, 2), nullable=False)
    activa = Column(Boolean, nullable=False, default=True)
    creado_en = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    producto = relationship("Producto", back_populates="recetas")
    insumos = relationship(
        "RecetaInsumo", back_populates="receta", cascade="all, delete-orphan"
    )


class RecetaInsumo(Base):
    __tablename__ = "receta_insumos"

    receta_id = Column(
        Integer,
        ForeignKey("recetas.id", ondelete="CASCADE"),
        primary_key=True,
    )
    insumo_id = Column(
        Integer,
        ForeignKey("insumos.id", ondelete="RESTRICT"),
        primary_key=True,
    )
    cantidad = Column(Numeric(12, 4), nullable=False)
    unidad_medida_id = Column(
        SmallInteger,
        ForeignKey("unidades_medida.id", ondelete="RESTRICT"),
        nullable=False,
    )

    receta = relationship("Receta", back_populates="insumos")
    insumo = relationship("Insumo")
    unidad = relationship("UnidadMedida")


class Pedido(Base):
    __tablename__ = "pedidos"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=False)
    fecha = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    estado = Column(
        Enum(EstadoPedido, native_enum=False),
        nullable=False,
        default=EstadoPedido.recibido,
    )
    tipo_entrega = Column(Enum(TipoEntrega, native_enum=False), nullable=False)
    direccion_entrega = Column(String(255), nullable=True)
    fecha_entrega_programada = Column(DateTime(timezone=True), nullable=True)
    metodo_pago_id = Column(
        SmallInteger, ForeignKey("metodos_pago.id", ondelete="RESTRICT"), nullable=False
    )
    contacto_nombre = Column(String(100), nullable=False)
    contacto_telefono = Column(String(20), nullable=False)
    subtotal = Column(Numeric(10, 2), nullable=False)
    costo_envio = Column(Numeric(10, 2), nullable=False, default=0)
    total = Column(Numeric(10, 2), nullable=False)
    notas = Column(String(255), nullable=True)

    usuario = relationship("Usuario", back_populates="pedidos")
    metodo_pago = relationship("MetodoPago")
    detalles = relationship(
        "DetallePedido", back_populates="pedido", cascade="all, delete-orphan"
    )


class DetallePedido(Base):
    __tablename__ = "detalle_pedido"

    id = Column(Integer, primary_key=True, index=True)
    pedido_id = Column(Integer, ForeignKey("pedidos.id", ondelete="CASCADE"), nullable=False)
    producto_id = Column(
        Integer, ForeignKey("productos.id", ondelete="RESTRICT"), nullable=False
    )
    cantidad = Column(Integer, nullable=False)
    precio_aplicado = Column(Numeric(10, 2), nullable=False)
    recargo_personalizacion = Column(Numeric(10, 2), nullable=False, default=0)
    costo_unitario_estimado = Column(Numeric(12, 4), nullable=True)
    subtotal_linea = Column(
        Numeric(12, 2),
        Computed(
            "cantidad * (precio_aplicado + recargo_personalizacion)",
            persisted=True,
        ),
    )

    pedido = relationship("Pedido", back_populates="detalles")
    producto = relationship("Producto", back_populates="detalles_pedido")
    personalizacion = relationship(
        "Personalizacion",
        back_populates="detalle_pedido",
        uselist=False,
        cascade="all, delete-orphan",
    )


class Personalizacion(Base):
    __tablename__ = "personalizacion"

    detalle_pedido_id = Column(
        Integer,
        ForeignKey("detalle_pedido.id", ondelete="CASCADE"),
        primary_key=True,
    )
    dedicatoria = Column(String(255), nullable=True)
    notas = Column(Text, nullable=True)

    detalle_pedido = relationship("DetallePedido", back_populates="personalizacion")
    opciones = relationship(
        "PersonalizacionOpcion",
        back_populates="personalizacion",
        cascade="all, delete-orphan",
    )


class OpcionPersonalizacion(Base):
    __tablename__ = "opciones_personalizacion"

    id = Column(Integer, primary_key=True, index=True)
    producto_id = Column(
        Integer, ForeignKey("productos.id", ondelete="CASCADE"), nullable=True
    )
    tipo_opcion = Column(
        Enum(TipoOpcionPersonalizacion, native_enum=False), nullable=False
    )
    nombre = Column(String(100), nullable=False)
    recargo = Column(Numeric(10, 2), nullable=False, default=0)
    activa = Column(Boolean, nullable=False, default=True)

    producto = relationship("Producto")
    personalizaciones = relationship("PersonalizacionOpcion", back_populates="opcion")


class PersonalizacionOpcion(Base):
    __tablename__ = "personalizacion_opciones"

    detalle_pedido_id = Column(
        Integer,
        ForeignKey("personalizacion.detalle_pedido_id", ondelete="CASCADE"),
        primary_key=True,
    )
    opcion_id = Column(
        Integer,
        ForeignKey("opciones_personalizacion.id", ondelete="RESTRICT"),
        primary_key=True,
    )
    recargo_aplicado = Column(Numeric(10, 2), nullable=False)

    personalizacion = relationship("Personalizacion", back_populates="opciones")
    opcion = relationship("OpcionPersonalizacion", back_populates="personalizaciones")


class HistorialVenta(Base):
    __tablename__ = "historial_ventas"

    id = Column(Integer, primary_key=True, index=True)
    producto_id = Column(Integer, ForeignKey("productos.id"), nullable=False)
    fecha = Column(Date, nullable=False)
    cantidad_vendida = Column(Integer, nullable=False)
    precio_promedio = Column(Numeric(10, 2), nullable=False)

    producto = relationship("Producto", back_populates="historial_ventas")


class SugerenciaIA(Base):
    __tablename__ = "sugerencias_ia"

    id = Column(Integer, primary_key=True, index=True)
    producto_id = Column(
        Integer,
        ForeignKey("productos.id", ondelete="CASCADE"),
        nullable=False,
    )
    fecha_calculo = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    precio_sugerido = Column(Numeric(10, 2), nullable=True)
    cantidad_sugerida = Column(Integer, nullable=True)
    costo_unitario_ref = Column(Numeric(12, 4), nullable=True)
    estado = Column(String(15), nullable=False, default="pendiente")

    producto = relationship("Producto", back_populates="sugerencias_ia")
