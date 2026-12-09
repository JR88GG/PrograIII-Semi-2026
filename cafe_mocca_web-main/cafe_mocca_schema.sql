 -- =====================================================================
--  Café Mocca — Pastelería y Bistro · Usulután, El Salvador
--  Esquema de base de datos v2 · PostgreSQL 12 o superior
--
--  CÓMO USARLO
--    1) Crea la base (una sola vez, conectado a la base "postgres"):
--         CREATE DATABASE cafe_mocca WITH ENCODING 'UTF8';
--    2) Conéctate a cafe_mocca y ejecuta ESTE archivo completo, sobre una
--       base vacía. Con psql:
--         psql -U postgres -d cafe_mocca -v ON_ERROR_STOP=1 -f cafe_mocca_schema.sql
--       Todo va dentro de una transacción: si algo falla, no queda nada a medias.
--    3) (Opcional) Crea antes el rol de la aplicación para que la sección 9
--       le otorgue permisos. Ver GUIA_DESARROLLO.md.
--
--  Este archivo es la FUENTE DE VERDAD del esquema. models.py solo lo mapea.
-- =====================================================================

-- ---------------------------------------------------------------------
-- REINICIO TOTAL (solo desarrollo; BORRA TODO).
-- Descomenta estas dos líneas, ejecútalas, y vuelve a comentarlas.
-- ---------------------------------------------------------------------
-- DROP SCHEMA public CASCADE;
-- CREATE SCHEMA public;

BEGIN;

-- ---------------------------------------------------------------------
-- 0. Funciones auxiliares
-- ---------------------------------------------------------------------

-- Mantiene la columna actualizado_en sin depender de la API.
CREATE FUNCTION fn_set_actualizado_en() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  NEW.actualizado_en := now();
  RETURN NEW;
END;
$$;

-- El kárdex solo se inserta: una corrección es un movimiento nuevo.
CREATE FUNCTION fn_movimientos_solo_insertar() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION
    'movimientos_inventario es de solo inserción: registra un movimiento nuevo para corregir'
    USING ERRCODE = 'integrity_constraint_violation';
END;
$$;

-- ---------------------------------------------------------------------
-- 1. Datos de la empresa y configuración (tablas de apoyo)
-- ---------------------------------------------------------------------

-- Siempre una sola fila: hace explícita la empresa beneficiaria.
CREATE TABLE empresa (
  id               smallint      PRIMARY KEY DEFAULT 1,
  nombre_comercial varchar(100)  NOT NULL,
  eslogan          varchar(100),
  ciudad           varchar(80),
  pais             varchar(60),
  telefono         varchar(20),
  correo           varchar(150),
  direccion        varchar(255),
  logo_url         varchar(255),
  moneda           char(3)       NOT NULL DEFAULT 'USD',
  CONSTRAINT ck_empresa_una_sola_fila CHECK (id = 1)
);

-- dia_semana: 1 = lunes ... 7 = domingo
CREATE TABLE horarios_atencion (
  id         smallint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  dia_semana smallint NOT NULL,
  abre       time,
  cierra     time,
  cerrado    boolean  NOT NULL DEFAULT false,
  CONSTRAINT uq_horarios_dia   UNIQUE (dia_semana),
  CONSTRAINT ck_horarios_dia   CHECK (dia_semana BETWEEN 1 AND 7),
  CONSTRAINT ck_horarios_rango CHECK (cerrado OR (abre IS NOT NULL AND cierra IS NOT NULL AND abre < cierra))
);

CREATE TABLE metodos_pago (
  id                   smallint    GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  nombre               varchar(50) NOT NULL,
  activo               boolean     NOT NULL DEFAULT true,
  requiere_comprobante boolean     NOT NULL DEFAULT false,
  CONSTRAINT uq_metodos_pago_nombre UNIQUE (nombre)
);

-- Valores que las pantallas muestran y que no deben vivir en el código.
CREATE TABLE configuracion (
  clave       varchar(60)  PRIMARY KEY,
  valor       varchar(255) NOT NULL,
  descripcion varchar(255)
);

-- ---------------------------------------------------------------------
-- 2. Unidades de medida
-- ---------------------------------------------------------------------
-- Base: g (peso), ml (volumen), unidad (conteo), todas con factor 1.
CREATE TABLE unidades_medida (
  id            smallint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  codigo        varchar(10)   NOT NULL,
  nombre        varchar(40)   NOT NULL,
  tipo          varchar(10)   NOT NULL,
  factor_a_base numeric(14,6) NOT NULL,
  CONSTRAINT uq_unidades_codigo UNIQUE (codigo),
  CONSTRAINT ck_unidades_tipo   CHECK (tipo IN ('peso', 'volumen', 'conteo')),
  CONSTRAINT ck_unidades_factor CHECK (factor_a_base > 0)
);

-- ---------------------------------------------------------------------
-- 3. Usuarios y catálogo
-- ---------------------------------------------------------------------
CREATE TABLE usuarios (
  id            integer      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  nombre        varchar(100) NOT NULL,
  email         varchar(150) NOT NULL,
  password_hash varchar(255) NOT NULL,
  rol           varchar(10)  NOT NULL DEFAULT 'cliente',
  telefono      varchar(20),
  creado_en     timestamptz  NOT NULL DEFAULT now(),
  CONSTRAINT uq_usuarios_email            UNIQUE (email),
  CONSTRAINT ck_usuarios_nombre           CHECK (length(btrim(nombre)) > 0),
  CONSTRAINT ck_usuarios_email_minusculas CHECK (email = lower(email)),
  CONSTRAINT ck_usuarios_rol              CHECK (rol IN ('cliente', 'admin'))
);

CREATE TABLE categorias (
  id     integer      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  nombre varchar(100) NOT NULL,
  CONSTRAINT uq_categorias_nombre UNIQUE (nombre),
  CONSTRAINT ck_categorias_nombre CHECK (length(btrim(nombre)) > 0)
);

CREATE TABLE productos (
  id                 integer       GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  categoria_id       integer       NOT NULL,
  nombre             varchar(150)  NOT NULL,
  descripcion        text,
  precio_base        numeric(10,2) NOT NULL,
  imagen_url         varchar(255),
  es_personalizable  boolean       NOT NULL DEFAULT false,
  disponibilidad     varchar(12)   NOT NULL DEFAULT 'inmediata',
  horas_anticipacion smallint      NOT NULL DEFAULT 0,
  alergenos          varchar(255),
  activo             boolean       NOT NULL DEFAULT true,
  creado_en          timestamptz   NOT NULL DEFAULT now(),
  CONSTRAINT fk_productos_categoria FOREIGN KEY (categoria_id)
    REFERENCES categorias (id) ON DELETE RESTRICT,
  CONSTRAINT uq_productos_categoria_nombre UNIQUE (categoria_id, nombre),
  CONSTRAINT ck_productos_nombre         CHECK (length(btrim(nombre)) > 0),
  CONSTRAINT ck_productos_precio         CHECK (precio_base >= 0),
  CONSTRAINT ck_productos_disponibilidad CHECK (disponibilidad IN ('inmediata', 'bajo_pedido')),
  CONSTRAINT ck_productos_horas          CHECK (horas_anticipacion >= 0),
  CONSTRAINT ck_productos_bajo_pedido    CHECK (disponibilidad = 'inmediata' OR horas_anticipacion > 0)
);

-- Stock de producto terminado (croissants, donas...). Relación 1 a 0..1 con
-- productos: la PK ES la FK, así la BD garantiza por estructura que un
-- producto tiene como máximo una fila de inventario.
CREATE TABLE inventario_producto (
  producto_id         integer     PRIMARY KEY,
  cantidad_disponible integer     NOT NULL DEFAULT 0,
  stock_minimo        integer     NOT NULL DEFAULT 0,
  actualizado_en      timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT fk_inventario_producto FOREIGN KEY (producto_id)
    REFERENCES productos (id) ON DELETE CASCADE,
  CONSTRAINT ck_inventario_cantidad CHECK (cantidad_disponible >= 0),
  CONSTRAINT ck_inventario_minimo   CHECK (stock_minimo >= 0)
);

-- ---------------------------------------------------------------------
-- 4. Insumos, recetas y movimientos (inventario de materia prima y costos)
-- ---------------------------------------------------------------------
CREATE TABLE insumos (
  id               integer       GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  nombre           varchar(120)  NOT NULL,
  tipo             varchar(15)   NOT NULL DEFAULT 'ingrediente',
  unidad_medida_id smallint      NOT NULL,
  stock_actual     numeric(12,3) NOT NULL DEFAULT 0,
  stock_minimo     numeric(12,3) NOT NULL DEFAULT 0,
  costo_promedio   numeric(12,4) NOT NULL DEFAULT 0,
  activo           boolean       NOT NULL DEFAULT true,
  actualizado_en   timestamptz   NOT NULL DEFAULT now(),
  CONSTRAINT uq_insumos_nombre UNIQUE (nombre),
  CONSTRAINT fk_insumos_unidad FOREIGN KEY (unidad_medida_id)
    REFERENCES unidades_medida (id) ON DELETE RESTRICT,
  CONSTRAINT ck_insumos_nombre CHECK (length(btrim(nombre)) > 0),
  CONSTRAINT ck_insumos_tipo   CHECK (tipo IN ('ingrediente', 'empaque', 'otro')),
  CONSTRAINT ck_insumos_stock  CHECK (stock_actual >= 0),
  CONSTRAINT ck_insumos_minimo CHECK (stock_minimo >= 0),
  CONSTRAINT ck_insumos_costo  CHECK (costo_promedio >= 0)
);

CREATE TABLE recetas (
  id             integer       GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  producto_id    integer       NOT NULL,
  nombre         varchar(100)  NOT NULL DEFAULT 'Receta base',
  rinde_cantidad numeric(10,2) NOT NULL,
  activa         boolean       NOT NULL DEFAULT true,
  creado_en      timestamptz   NOT NULL DEFAULT now(),
  CONSTRAINT fk_recetas_producto FOREIGN KEY (producto_id)
    REFERENCES productos (id) ON DELETE RESTRICT,
  CONSTRAINT ck_recetas_rinde CHECK (rinde_cantidad > 0)
);

-- Regla de negocio (la valida la API): el tipo de la unidad de la receta
-- debe coincidir con el tipo de la unidad del insumo (no se convierte g a l).
CREATE TABLE receta_insumos (
  receta_id        integer       NOT NULL,
  insumo_id        integer       NOT NULL,
  cantidad         numeric(12,4) NOT NULL,
  unidad_medida_id smallint      NOT NULL,
  CONSTRAINT pk_receta_insumos PRIMARY KEY (receta_id, insumo_id),
  CONSTRAINT fk_receta_insumos_receta FOREIGN KEY (receta_id)
    REFERENCES recetas (id) ON DELETE CASCADE,
  CONSTRAINT fk_receta_insumos_insumo FOREIGN KEY (insumo_id)
    REFERENCES insumos (id) ON DELETE RESTRICT,
  CONSTRAINT fk_receta_insumos_unidad FOREIGN KEY (unidad_medida_id)
    REFERENCES unidades_medida (id) ON DELETE RESTRICT,
  CONSTRAINT ck_receta_insumos_cantidad CHECK (cantidad > 0)
);

-- ---------------------------------------------------------------------
-- 5. Opciones de personalización
-- ---------------------------------------------------------------------
-- producto_id NULL = la opción aplica a todo producto personalizable.
CREATE TABLE opciones_personalizacion (
  id          integer       GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  producto_id integer,
  tipo_opcion varchar(15)   NOT NULL,
  nombre      varchar(100)  NOT NULL,
  recargo     numeric(10,2) NOT NULL DEFAULT 0,
  activa      boolean       NOT NULL DEFAULT true,
  CONSTRAINT fk_opciones_producto FOREIGN KEY (producto_id)
    REFERENCES productos (id) ON DELETE CASCADE,
  CONSTRAINT ck_opciones_tipo    CHECK (tipo_opcion IN ('tamano', 'relleno', 'sabor', 'extra')),
  CONSTRAINT ck_opciones_nombre  CHECK (length(btrim(nombre)) > 0),
  CONSTRAINT ck_opciones_recargo CHECK (recargo >= 0)
);

-- Un UNIQUE normal no detecta duplicados cuando producto_id es NULL (los
-- NULL se consideran distintos), por eso son dos índices únicos parciales.
CREATE UNIQUE INDEX ux_opciones_globales
  ON opciones_personalizacion (tipo_opcion, nombre) WHERE producto_id IS NULL;
CREATE UNIQUE INDEX ux_opciones_por_producto
  ON opciones_personalizacion (producto_id, tipo_opcion, nombre) WHERE producto_id IS NOT NULL;

-- ---------------------------------------------------------------------
-- 6. Pedidos
-- ---------------------------------------------------------------------
CREATE TABLE pedidos (
  id                       integer       GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  usuario_id               integer       NOT NULL,
  fecha                    timestamptz   NOT NULL DEFAULT now(),
  estado                   varchar(15)   NOT NULL DEFAULT 'recibido',
  tipo_entrega             varchar(10)   NOT NULL,
  direccion_entrega        varchar(255),
  fecha_entrega_programada timestamptz,
  metodo_pago_id           smallint      NOT NULL,
  contacto_nombre          varchar(100)  NOT NULL,
  contacto_telefono        varchar(20)   NOT NULL,
  subtotal                 numeric(10,2) NOT NULL,
  costo_envio              numeric(10,2) NOT NULL DEFAULT 0,
  total                    numeric(10,2) NOT NULL,
  notas                    varchar(255),
  CONSTRAINT fk_pedidos_usuario FOREIGN KEY (usuario_id)
    REFERENCES usuarios (id) ON DELETE RESTRICT,
  CONSTRAINT fk_pedidos_metodo_pago FOREIGN KEY (metodo_pago_id)
    REFERENCES metodos_pago (id) ON DELETE RESTRICT,
  CONSTRAINT ck_pedidos_estado CHECK (estado IN ('recibido', 'en_preparacion', 'listo', 'entregado', 'cancelado')),
  CONSTRAINT ck_pedidos_tipo_entrega CHECK (tipo_entrega IN ('recoger', 'domicilio')),
  CONSTRAINT ck_pedidos_contacto_nombre CHECK (length(btrim(contacto_nombre)) > 0),
  CONSTRAINT ck_pedidos_subtotal CHECK (subtotal >= 0),
  CONSTRAINT ck_pedidos_envio CHECK (costo_envio >= 0),
  CONSTRAINT ck_pedidos_total CHECK (total = subtotal + costo_envio),
  CONSTRAINT ck_pedidos_domicilio_direccion CHECK (tipo_entrega <> 'domicilio' OR direccion_entrega IS NOT NULL),
  CONSTRAINT ck_pedidos_retiro_sin_envio CHECK (tipo_entrega = 'domicilio' OR costo_envio = 0),
  CONSTRAINT ck_pedidos_entrega_futura CHECK (fecha_entrega_programada IS NULL OR fecha_entrega_programada > fecha)
);

CREATE TABLE detalle_pedido (
  id                      integer       GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  pedido_id               integer       NOT NULL,
  producto_id             integer       NOT NULL,
  cantidad                integer       NOT NULL,
  precio_aplicado         numeric(10,2) NOT NULL,
  recargo_personalizacion numeric(10,2) NOT NULL DEFAULT 0,
  costo_unitario_estimado numeric(12,4),
  subtotal_linea          numeric(12,2) GENERATED ALWAYS AS (cantidad * (precio_aplicado + recargo_personalizacion)) STORED,
  CONSTRAINT fk_detalle_pedido FOREIGN KEY (pedido_id)
    REFERENCES pedidos (id) ON DELETE CASCADE,
  CONSTRAINT fk_detalle_producto FOREIGN KEY (producto_id)
    REFERENCES productos (id) ON DELETE RESTRICT,
  CONSTRAINT ck_detalle_cantidad CHECK (cantidad > 0),
  CONSTRAINT ck_detalle_precio   CHECK (precio_aplicado >= 0),
  CONSTRAINT ck_detalle_recargo  CHECK (recargo_personalizacion >= 0),
  CONSTRAINT ck_detalle_costo    CHECK (costo_unitario_estimado IS NULL OR costo_unitario_estimado >= 0)
);

-- Relación 1 a 0..1 con detalle_pedido (PK compartida, ver inventario_producto).
CREATE TABLE personalizacion (
  detalle_pedido_id integer PRIMARY KEY,
  dedicatoria       varchar(255),
  notas             text,
  CONSTRAINT fk_personalizacion_detalle FOREIGN KEY (detalle_pedido_id)
    REFERENCES detalle_pedido (id) ON DELETE CASCADE
);

-- Opciones elegidas por el cliente, con el recargo "congelado" al comprar.
-- Regla (la valida la API): una sola opción por tipo_opcion en cada línea.
CREATE TABLE personalizacion_opciones (
  detalle_pedido_id integer       NOT NULL,
  opcion_id         integer       NOT NULL,
  recargo_aplicado  numeric(10,2) NOT NULL,
  CONSTRAINT pk_personalizacion_opciones PRIMARY KEY (detalle_pedido_id, opcion_id),
  CONSTRAINT fk_pers_opciones_personalizacion FOREIGN KEY (detalle_pedido_id)
    REFERENCES personalizacion (detalle_pedido_id) ON DELETE CASCADE,
  CONSTRAINT fk_pers_opciones_opcion FOREIGN KEY (opcion_id)
    REFERENCES opciones_personalizacion (id) ON DELETE RESTRICT,
  CONSTRAINT ck_pers_opciones_recargo CHECK (recargo_aplicado >= 0)
);

-- ---------------------------------------------------------------------
-- 7. Kárdex de insumos (solo inserción)
-- ---------------------------------------------------------------------
-- cantidad es siempre positiva y va en la unidad del insumo; el signo lo da
-- el tipo. pedido_id solo aplica a salida_consumo. Para producción por
-- lotes se puede registrar salida_consumo sin pedido.
CREATE TABLE movimientos_inventario (
  id             bigint        GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  insumo_id      integer       NOT NULL,
  tipo           varchar(20)   NOT NULL,
  cantidad       numeric(12,3) NOT NULL,
  costo_unitario numeric(12,4),
  pedido_id      integer,
  usuario_id     integer       NOT NULL,
  fecha          timestamptz   NOT NULL DEFAULT now(),
  notas          varchar(255),
  CONSTRAINT fk_mov_insumo FOREIGN KEY (insumo_id)
    REFERENCES insumos (id) ON DELETE RESTRICT,
  CONSTRAINT fk_mov_pedido FOREIGN KEY (pedido_id)
    REFERENCES pedidos (id) ON DELETE RESTRICT,
  CONSTRAINT fk_mov_usuario FOREIGN KEY (usuario_id)
    REFERENCES usuarios (id) ON DELETE RESTRICT,
  CONSTRAINT ck_mov_tipo CHECK (tipo IN ('entrada_compra', 'salida_consumo', 'merma', 'ajuste_positivo', 'ajuste_negativo')),
  CONSTRAINT ck_mov_cantidad CHECK (cantidad > 0),
  CONSTRAINT ck_mov_costo CHECK (costo_unitario IS NULL OR costo_unitario >= 0),
  CONSTRAINT ck_mov_compra_con_costo CHECK (tipo <> 'entrada_compra' OR costo_unitario IS NOT NULL),
  CONSTRAINT ck_mov_pedido_solo_consumo CHECK (pedido_id IS NULL OR tipo = 'salida_consumo'),
  CONSTRAINT ck_mov_nota_obligatoria CHECK (
    tipo IN ('entrada_compra', 'salida_consumo')
    OR (notas IS NOT NULL AND length(btrim(notas)) > 0)
  )
);

CREATE TRIGGER trg_movimientos_solo_insertar
  BEFORE UPDATE OR DELETE ON movimientos_inventario
  FOR EACH ROW EXECUTE FUNCTION fn_movimientos_solo_insertar();

-- ---------------------------------------------------------------------
-- 8. Datos para la IA
-- ---------------------------------------------------------------------
-- Un registro por producto por día (la IA trabaja con series diarias).
CREATE TABLE historial_ventas (
  id               integer       GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  producto_id      integer       NOT NULL,
  fecha            date          NOT NULL,
  cantidad_vendida integer       NOT NULL,
  precio_promedio  numeric(10,2) NOT NULL,
  CONSTRAINT fk_historial_producto FOREIGN KEY (producto_id)
    REFERENCES productos (id) ON DELETE RESTRICT,
  CONSTRAINT ux_historial_producto_fecha UNIQUE (producto_id, fecha),
  CONSTRAINT ck_historial_cantidad CHECK (cantidad_vendida >= 0),
  CONSTRAINT ck_historial_precio   CHECK (precio_promedio >= 0)
);

CREATE TABLE sugerencias_ia (
  id                integer       GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  producto_id       integer       NOT NULL,
  fecha_calculo     timestamptz   NOT NULL DEFAULT now(),
  precio_sugerido   numeric(10,2),
  cantidad_sugerida integer,
  costo_unitario_ref numeric(12,4),
  estado            varchar(10)   NOT NULL DEFAULT 'pendiente',
  CONSTRAINT fk_sugerencias_producto FOREIGN KEY (producto_id)
    REFERENCES productos (id) ON DELETE CASCADE,
  CONSTRAINT ck_sugerencias_estado CHECK (estado IN ('pendiente', 'aceptada', 'descartada')),
  CONSTRAINT ck_sugerencias_precio CHECK (precio_sugerido IS NULL OR precio_sugerido >= 0),
  CONSTRAINT ck_sugerencias_cantidad CHECK (cantidad_sugerida IS NULL OR cantidad_sugerida >= 0),
  CONSTRAINT ck_sugerencias_costo CHECK (costo_unitario_ref IS NULL OR costo_unitario_ref >= 0),
  CONSTRAINT ck_sugerencias_algo CHECK (precio_sugerido IS NOT NULL OR cantidad_sugerida IS NOT NULL),
  CONSTRAINT ck_sugerencias_sobre_costo CHECK (
    precio_sugerido IS NULL OR costo_unitario_ref IS NULL OR precio_sugerido >= costo_unitario_ref
  )
);

-- ---------------------------------------------------------------------
-- 9. Índices de consulta
-- PostgreSQL indexa solos las PK y los UNIQUE, pero NO las claves foráneas.
-- ---------------------------------------------------------------------
CREATE INDEX ix_productos_categoria_activos  ON productos (categoria_id) WHERE activo;
CREATE INDEX ix_pedidos_usuario_fecha        ON pedidos (usuario_id, fecha DESC);
CREATE INDEX ix_pedidos_estado_fecha         ON pedidos (estado, fecha DESC);
CREATE INDEX ix_pedidos_fecha                ON pedidos (fecha DESC);
CREATE INDEX ix_detalle_pedido_pedido        ON detalle_pedido (pedido_id);
CREATE INDEX ix_detalle_pedido_producto      ON detalle_pedido (producto_id);
CREATE UNIQUE INDEX ux_recetas_activa        ON recetas (producto_id) WHERE activa;
CREATE INDEX ix_receta_insumos_insumo        ON receta_insumos (insumo_id);
CREATE INDEX ix_movimientos_insumo_fecha     ON movimientos_inventario (insumo_id, fecha DESC);
CREATE INDEX ix_movimientos_pedido           ON movimientos_inventario (pedido_id) WHERE pedido_id IS NOT NULL;
CREATE INDEX ix_movimientos_fecha            ON movimientos_inventario (fecha DESC);
CREATE INDEX ix_insumos_tipo_activos         ON insumos (tipo) WHERE activo;
CREATE INDEX ix_insumos_stock_bajo           ON insumos (id) WHERE stock_actual <= stock_minimo;
CREATE INDEX ix_sugerencias_producto_fecha   ON sugerencias_ia (producto_id, fecha_calculo DESC);
CREATE INDEX ix_opciones_producto_tipo       ON opciones_personalizacion (producto_id, tipo_opcion) WHERE activa;
CREATE INDEX ix_personalizacion_opciones_opcion ON personalizacion_opciones (opcion_id);
-- (El índice de historial_ventas es la restricción ux_historial_producto_fecha.)

-- ---------------------------------------------------------------------
-- 10. Triggers de actualizado_en
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_insumos_actualizado
  BEFORE UPDATE ON insumos
  FOR EACH ROW EXECUTE FUNCTION fn_set_actualizado_en();
CREATE TRIGGER trg_inventario_producto_actualizado
  BEFORE UPDATE ON inventario_producto
  FOR EACH ROW EXECUTE FUNCTION fn_set_actualizado_en();

-- ---------------------------------------------------------------------
-- 11. Comentarios (diccionario de datos dentro de la propia BD)
-- ---------------------------------------------------------------------
COMMENT ON TABLE empresa                  IS 'Empresa beneficiaria (siempre 1 fila): Café Mocca — Pastelería y Bistro';
COMMENT ON TABLE horarios_atencion        IS 'Horario de atención por día (1 = lunes ... 7 = domingo)';
COMMENT ON TABLE metodos_pago             IS 'Métodos de pago aceptados por el negocio';
COMMENT ON TABLE configuracion            IS 'Parámetros que muestran las pantallas (costo de envío, anticipación, margen)';
COMMENT ON TABLE unidades_medida          IS 'Unidades y su factor de conversión a la unidad base de su tipo (g, ml, unidad)';
COMMENT ON TABLE usuarios                 IS 'Clientes y administradores. El correo se guarda siempre en minúsculas';
COMMENT ON TABLE categorias               IS 'Categorías del menú';
COMMENT ON TABLE productos                IS 'Productos a la venta';
COMMENT ON TABLE inventario_producto      IS 'Stock de producto terminado. PK compartida con productos (relación 1 a 0..1)';
COMMENT ON TABLE insumos                  IS 'Materia prima y empaques (harina, leche, café...)';
COMMENT ON TABLE recetas                  IS 'Receta de un producto; solo una activa por producto';
COMMENT ON TABLE receta_insumos           IS 'Insumos y cantidades que consume una receta';
COMMENT ON TABLE opciones_personalizacion IS 'Opciones elegibles al personalizar (tamaño, relleno...) con su recargo';
COMMENT ON TABLE pedidos                  IS 'Pedidos de clientes. total = subtotal + costo_envio (protegido por CHECK)';
COMMENT ON TABLE detalle_pedido           IS 'Líneas de un pedido con precios congelados al momento de la compra';
COMMENT ON TABLE personalizacion          IS 'Personalización de una línea de pedido. PK compartida con detalle_pedido (1 a 0..1)';
COMMENT ON TABLE personalizacion_opciones IS 'Opciones elegidas en una personalización, con el recargo congelado';
COMMENT ON TABLE movimientos_inventario   IS 'Kárdex de insumos. Solo inserción: una corrección es un movimiento nuevo';
COMMENT ON TABLE historial_ventas         IS 'Ventas diarias por producto (una fila por producto por día); alimenta a la IA';
COMMENT ON TABLE sugerencias_ia           IS 'Sugerencias de precio y cantidad calculadas por la IA';

COMMENT ON COLUMN insumos.stock_actual         IS 'Solo lo modifican los movimientos; nunca se edita a mano';
COMMENT ON COLUMN insumos.costo_promedio       IS 'USD por unidad de unidad_medida_id (promedio ponderado)';
COMMENT ON COLUMN movimientos_inventario.cantidad IS 'Siempre positiva, en la unidad del insumo; el signo lo da el tipo';
COMMENT ON COLUMN productos.disponibilidad     IS 'inmediata = "Disponible hoy"; bajo_pedido = requiere horas_anticipacion';
COMMENT ON COLUMN pedidos.fecha_entrega_programada IS 'Una fecha por pedido (no por línea)';
COMMENT ON COLUMN detalle_pedido.subtotal_linea IS 'Columna generada: cantidad x (precio_aplicado + recargo_personalizacion)';

-- ---------------------------------------------------------------------
-- 12. Datos de referencia (sin ellos las pantallas quedan vacías)
-- ---------------------------------------------------------------------
INSERT INTO empresa (nombre_comercial, eslogan, ciudad, pais)
VALUES ('Café Mocca', 'Pastelería y Bistro', 'Usulután', 'El Salvador');

-- Horario real compartido por el negocio
INSERT INTO horarios_atencion (dia_semana, abre, cierra) VALUES
  (1, '07:00', '17:30'),
  (2, '07:00', '17:30'),
  (3, '07:00', '17:30'),
  (4, '07:00', '17:30'),
  (5, '07:00', '17:30'),
  (6, '07:30', '16:00'),
  (7, '08:00', '14:00');

-- "Tarjeta" = cobro con POS al entregar o retirar. El sistema nunca guarda datos de tarjeta.
INSERT INTO metodos_pago (nombre, requiere_comprobante) VALUES
  ('Efectivo',      false),
  ('Transferencia', true),
  ('Tarjeta',       false);

INSERT INTO configuracion (clave, valor, descripcion) VALUES
  ('costo_envio_domicilio',            '2.50', 'USD que se cobran por entrega a domicilio'),
  ('horas_anticipacion_personalizado', '24',   'Horas mínimas de anticipación para pedidos personalizados'),
  ('margen_minimo_pct',                '30',   'Margen mínimo sobre el costo para sugerencias de precio (EJEMPLO: confirmar con el negocio)');

INSERT INTO unidades_medida (codigo, nombre, tipo, factor_a_base) VALUES
  ('g',      'Gramo',      'peso',    1),
  ('kg',     'Kilogramo',  'peso',    1000),
  ('lb',     'Libra',      'peso',    453.592),
  ('oz',     'Onza',       'peso',    28.3495),
  ('ml',     'Mililitro',  'volumen', 1),
  ('l',      'Litro',      'volumen', 1000),
  ('unidad', 'Unidad',     'conteo',  1),
  ('docena', 'Docena',     'conteo',  12);

-- ---------------------------------------------------------------------
-- 13. Rol de la aplicación (mínimo privilegio)
-- Si el rol cafe_mocca_app existe, se le otorgan solo los permisos que
-- necesita. Créalo ANTES con tu propia contraseña (ver GUIA_DESARROLLO.md):
--   CREATE ROLE cafe_mocca_app LOGIN PASSWORD 'TU_CLAVE_AQUI';
-- La contraseña nunca se escribe en este archivo.
-- ---------------------------------------------------------------------
REVOKE CREATE ON SCHEMA public FROM PUBLIC;

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cafe_mocca_app') THEN
    GRANT USAGE ON SCHEMA public TO cafe_mocca_app;
    GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO cafe_mocca_app;
    GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO cafe_mocca_app;
    -- El kárdex no se modifica ni se borra: ni siquiera con el rol de la app.
    REVOKE UPDATE, DELETE ON movimientos_inventario FROM cafe_mocca_app;
    RAISE NOTICE 'Permisos otorgados a cafe_mocca_app';
  ELSE
    RAISE NOTICE 'El rol cafe_mocca_app no existe: se omitieron los permisos (ver GUIA_DESARROLLO.md)';
  END IF;
END
$$;

COMMIT;
