"""
Esquemas Pydantic: definen qué forma deben tener los datos que ENTRAN
(...Create) y qué forma tienen los datos que SALEN (...Out) de la API.

Solo están resueltos Usuario/Auth y Categoría — son el patrón para que
armes los del resto de tablas (Producto, Inventario, Pedido, etc).
Fíjate que UsuarioOut nunca incluye password_hash: es intencional, así
la contraseña (ni siquiera su hash) nunca sale en una respuesta de la API.
"""

from datetime import datetime
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


# ---------- Usuario / Autenticación ----------

class UsuarioCreate(BaseModel):
    nombre: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)


class UsuarioOut(BaseModel):
    id: int
    nombre: str
    email: EmailStr
    rol: str
    creado_en: datetime

    class Config:
        from_attributes = True  # permite construir esto desde un objeto SQLAlchemy


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Categoría ----------

class CategoriaCreate(BaseModel):
    nombre: str = Field(min_length=2, max_length=100)


class CategoriaOut(BaseModel):
    id: int
    nombre: str

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Producto ----------
class ProductoCreate(BaseModel):
    nombre: str = Field(min_length=2, max_length=150)
    categoria_id: int = Field(gt=0)
    descripcion: str | None = Field(default=None, max_length=500)
    precio_base: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    imagen_url: str | None = Field(default=None, max_length=255)
    es_personalizable: bool = False
    disponibilidad: Literal["inmediata", "bajo_pedido"] = "inmediata"
    horas_anticipacion: int = Field(default=0, ge=0, le=720)
    alergenos: str | None = Field(default=None, max_length=255)

    @model_validator(mode="after")
    def validar_anticipacion(self):
        if self.disponibilidad == "bajo_pedido" and self.horas_anticipacion <= 0:
            raise ValueError("bajo_pedido requiere horas_anticipacion mayor a 0")
        return self



class ProductoOut(BaseModel):
    id: int
    categoria_id: int
    nombre: str
    descripcion: str | None = None
    precio_base: Decimal
    imagen_url: str | None = None
    es_personalizable: bool
    disponibilidad: str
    horas_anticipacion: int
    alergenos: str | None = None

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

# ---------- Inventario de producto terminado ----------

class InventarioProductoCreate(BaseModel):
    cantidad_disponible: int = Field(default=0, ge=0)
    stock_minimo: int = Field(default=0, ge=0)


class InventarioProductoUpdate(BaseModel):
    cantidad_disponible: int | None = Field(default=None, ge=0)
    stock_minimo: int | None = Field(default=None, ge=0)


class ProductoBasicoOut(BaseModel):
    id: int
    nombre: str
    disponibilidad: str

    class Config:
        from_attributes = True


class InventarioProductoOut(BaseModel):
    producto: ProductoBasicoOut
    producto_id: int
    cantidad_disponible: int
    stock_minimo: int
    actualizado_en: datetime

    class Config:
        from_attributes = True

# ---------- Catálogos de apoyo ----------

class EmpresaOut(BaseModel):
    nombre_comercial: str
    eslogan: str | None = None
    ciudad: str | None = None
    pais: str | None = None
    telefono: str | None = None
    correo: str | None = None
    direccion: str | None = None
    logo_url: str | None = None
    moneda: str

    class Config:
        from_attributes = True


class HorarioOut(BaseModel):
    dias: str
    horario: str


class MetodoPagoOut(BaseModel):
    id: int
    nombre: str
    requiere_comprobante: bool

    class Config:
        from_attributes = True


class UnidadMedidaOut(BaseModel):
    id: int
    codigo: str
    nombre: str
    tipo: str
    factor_a_base: Decimal

    class Config:
        from_attributes = True

class CostoEnvioOut(BaseModel):
    costo_envio_domicilio: Decimal

# ---------- Pedidos ----------

class PersonalizacionOpcionCreate(BaseModel):
    opcion_id: int = Field(gt=0)


class PersonalizacionCreate(BaseModel):
    dedicatoria: str | None = Field(default=None, max_length=255)
    notas: str | None = Field(default=None, max_length=1000)
    fecha_entrega_deseada: datetime | None = None
    opciones: list[PersonalizacionOpcionCreate] = Field(default_factory=list)


class DetallePedidoCreate(BaseModel):
    producto_id: int = Field(gt=0)
    cantidad: int = Field(gt=0, le=50)
    personalizacion: PersonalizacionCreate | None = None


class PedidoCreate(BaseModel):
    tipo_entrega: Literal["recoger", "domicilio"]
    direccion_entrega: str | None = Field(default=None, max_length=255)
    metodo_pago_id: int = Field(gt=0)
    contacto_nombre: str = Field(min_length=2, max_length=100)
    contacto_telefono: str = Field(
        min_length=6,
        max_length=20,
        pattern=r"^[0-9+()\-\s]+$",
    )
    notas: str | None = Field(default=None, max_length=255)
    fecha_entrega_programada: datetime | None = None
    detalles: list[DetallePedidoCreate] = Field(min_length=1)

    @model_validator(mode="after")
    def validar_direccion(self):
        if self.tipo_entrega == "domicilio" and not (self.direccion_entrega or "").strip():
            raise ValueError("La entrega a domicilio requiere direccion_entrega")
        return self
class PedidoEstadoUpdate(BaseModel):
    estado: Literal[
        "recibido", "en_preparacion", "listo", "entregado", "cancelado"
    ]

class OpcionPersonalizacionOut(BaseModel):
    id: int
    tipo_opcion: str
    nombre: str
    recargo: Decimal

    class Config:
        from_attributes = True


class PersonalizacionOpcionOut(BaseModel):
    opcion_id: int
    recargo_aplicado: Decimal
    opcion: OpcionPersonalizacionOut | None = None

    class Config:
        from_attributes = True


class PersonalizacionOut(BaseModel):
    dedicatoria: str | None = None
    notas: str | None = None
    opciones: list[PersonalizacionOpcionOut] = Field(default_factory=list)

    class Config:
        from_attributes = True


class DetallePedidoOut(BaseModel):
    id: int
    producto_id: int
    cantidad: int
    precio_aplicado: Decimal
    recargo_personalizacion: Decimal
    subtotal_linea: Decimal
    producto: ProductoBasicoOut | None = None
    personalizacion: PersonalizacionOut | None = None

    class Config:
        from_attributes = True


class PedidoOut(BaseModel):
    id: int
    fecha: datetime
    estado: str
    tipo_entrega: str
    direccion_entrega: str | None = None
    fecha_entrega_programada: datetime | None = None
    metodo_pago_id: int
    metodo_pago: MetodoPagoOut | None = None
    contacto_nombre: str
    contacto_telefono: str
    subtotal: Decimal
    costo_envio: Decimal
    total: Decimal
    notas: str | None = None
    detalles: list[DetallePedidoOut] = Field(default_factory=list)

    class Config:
        from_attributes = True

# ---------- Insumos y kárdex ----------

class InsumoCreate(BaseModel):
    nombre: str = Field(min_length=2, max_length=120)
    tipo: Literal["ingrediente", "empaque", "otro"] = "ingrediente"
    unidad_medida_id: int = Field(gt=0)
    stock_minimo: Decimal = Field(
        default=Decimal("0"), ge=0, max_digits=12, decimal_places=3
    )


class InsumoBasicoOut(BaseModel):
    id: int
    nombre: str
    unidad: UnidadMedidaOut | None = None

    class Config:
        from_attributes = True


class InsumoOut(InsumoBasicoOut):
    tipo: str
    unidad_medida_id: int
    stock_actual: Decimal
    stock_minimo: Decimal
    costo_promedio: Decimal
    activo: bool
    estado: str
    actualizado_en: datetime


class MovimientoInventarioCreate(BaseModel):
    tipo: Literal[
        "entrada_compra",
        "salida_consumo",
        "merma",
        "ajuste_positivo",
        "ajuste_negativo",
    ]
    cantidad: Decimal = Field(gt=0, max_digits=12, decimal_places=3)
    costo_unitario: Decimal | None = Field(
        default=None, ge=0, max_digits=12, decimal_places=4
    )
    notas: str | None = Field(default=None, max_length=255)

    @model_validator(mode="after")
    def validar_reglas(self):
        if self.tipo == "entrada_compra" and self.costo_unitario is None:
            raise ValueError("entrada_compra requiere costo_unitario")
        if self.tipo in ("merma", "ajuste_positivo", "ajuste_negativo"):
            if not (self.notas or "").strip():
                raise ValueError(f"{self.tipo} requiere notas")
        return self


class MovimientoInventarioOut(BaseModel):
    id: int
    insumo_id: int
    tipo: str
    cantidad: Decimal
    costo_unitario: Decimal | None = None
    fecha: datetime
    notas: str | None = None
    insumo: InsumoBasicoOut | None = None

    class Config:
        from_attributes = True


# ---------- Recetas ----------

class RecetaInsumoCreate(BaseModel):
    insumo_id: int = Field(gt=0)
    cantidad: Decimal = Field(gt=0, max_digits=12, decimal_places=4)
    unidad_medida_id: int = Field(gt=0)


class RecetaCabeceraUpdate(BaseModel):
    nombre: str = Field(default="Receta base", min_length=2, max_length=100)
    rinde_cantidad: Decimal = Field(
        default=Decimal("1"), gt=0, max_digits=10, decimal_places=2
    )


class RecetaInsumoOut(BaseModel):
    insumo_id: int
    cantidad: Decimal
    unidad_medida_id: int
    insumo: InsumoOut | None = None
    unidad: UnidadMedidaOut | None = None


class RecetaOut(BaseModel):
    id: int
    producto_id: int
    producto_nombre: str
    nombre: str
    rinde_cantidad: Decimal
    activa: bool
    creado_en: datetime
    precio_base: Decimal
    insumos: list[RecetaInsumoOut] = Field(default_factory=list)
    costo_unitario: Decimal | None = None
    costo_total: Decimal | None = None


# ---------- Sugerencias IA ----------

class SugerenciaIAOut(BaseModel):
    id: int
    producto_id: int
    producto_nombre: str
    categoria_id: int
    categoria_nombre: str
    fecha_calculo: datetime
    precio_base: Decimal
    precio_sugerido: Decimal | None = None
    cantidad_sugerida: int | None = None
    costo_unitario_ref: Decimal | None = None
    estado: str
    stock_disponible: int
    demanda_esperada: Decimal | None = None
    indice_demanda: Decimal | None = None


class SugerenciaIAUpdate(BaseModel):
    estado: Literal["aceptada", "descartada"]


class GenerarSugerenciasOut(BaseModel):
    fecha_calculo: datetime
    creadas: int
    omitidas_sin_historial: int
    omitidas_sin_datos: int


class ContenidoOut(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    sugerencia_id: int
    producto_id: int
    titulo: str
    texto: str = Field(alias="copy")
    hashtags: list[str]
    cta: str
    imagen_url: str | None = None
    whatsapp_url: str | None = None
    mejor_dia: str | None = None
    precio_texto: str | None = None
    cantidad_texto: str | None = None