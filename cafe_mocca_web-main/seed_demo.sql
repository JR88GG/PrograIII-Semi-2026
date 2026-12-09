-- =====================================================================
--  Café Mocca — Datos de demostración
--
--  Ejecutar DESPUÉS de cafe_mocca_schema.sql:
--    psql -U postgres -h localhost -d cafe_mocca -v ON_ERROR_STOP=1 -f seed_demo.sql
--
--  Es idempotente: se puede ejecutar varias veces sin duplicar filas.
--  No crea usuarios: el administrador se crea registrándose y luego
--  promoviéndose con UPDATE (ver README.md).
-- =====================================================================

BEGIN;

-- ---------------------------------------------------------------------
-- 1. Categorías
-- ---------------------------------------------------------------------
INSERT INTO categorias (nombre) VALUES
  ('Bistro'),
  ('Cafés'),
  ('Crepas y Postres'),
  ('Pastelería'),
  ('Bebidas Frías')
ON CONFLICT (nombre) DO NOTHING;

-- ---------------------------------------------------------------------
-- 2. Productos del menú
--    El pastel es el único producto personalizable de la demo.
-- ---------------------------------------------------------------------
INSERT INTO productos (
  categoria_id, nombre, descripcion, precio_base, imagen_url,
  es_personalizable, disponibilidad, horas_anticipacion, alergenos, activo
)
SELECT
  c.id,
  v.nombre,
  v.descripcion,
  v.precio_base,
  v.imagen_url,
  v.es_personalizable,
  v.disponibilidad,
  v.horas_anticipacion,
  v.alergenos,
  true
FROM (VALUES
  ('Cafés', 'Cappuccino Clásico Arte Latte',
   'Espresso de altura con espuma cremosa de leche y arte latte.',
   3.00, 'img/productos/cappuccino-corazon.webp', false, 'inmediata', 0, 'Lácteos'),

  ('Cafés', 'Café Mocca Latte Especial',
   'Espresso doble de tueste medio con leche texturizada y arte latte.',
   3.25, 'img/productos/latte-especial.webp', false, 'inmediata', 0, 'Lácteos'),

  ('Bistro', 'Club Sándwich Bistro con Papas Gajo',
   'Triple pan tostado con pollo, jamón, queso, vegetales frescos y papas gajo.',
   7.50, 'img/productos/club-sandwich.webp', false, 'inmediata', 0, 'Gluten, Lácteos, Huevo'),

  ('Bistro', 'Hamburguesa Gourmet Café Mocca',
   'Torta de res a la parrilla, queso fundido y vegetales en pan brioche con papas fritas.',
   8.50, 'img/productos/hamburguesa-bistro.webp', false, 'inmediata', 0, 'Gluten, Lácteos, Sésamo'),

  ('Bistro', 'Baguette de Huevo, Tocino y Aguacate',
   'Pan artesanal con huevo revuelto, tocino ahumado, aguacate y papas a la francesa.',
   6.75, 'img/productos/baguette-desayuno-tocino.webp', false, 'inmediata', 0, 'Gluten, Lácteos, Huevo'),

  ('Bistro', 'Panini Artesanal de Pollo con Papas Gajo',
   'Pan ciabatta tostado a la plancha con pollo, vegetales frescos y papas gajo.',
   7.25, 'img/productos/panini-pollo-gajo.webp', false, 'inmediata', 0, 'Gluten, Lácteos'),

  ('Bistro', 'Desayuno Típico Salvadoreño',
   'Huevos al gusto, plátanos fritos, frijoles molidos, queso fresco, crema y pan artesanal.',
   5.95, 'img/productos/desayuno-tipico-mocca.webp', false, 'inmediata', 0, 'Gluten, Lácteos, Huevo'),

  ('Bistro', 'Quiche Artesanal Bistro',
   'Especialidad horneada de la casa servida en cuatro porciones calientes.',
   5.50, 'img/productos/quiche-artesanal.webp', false, 'inmediata', 0, 'Gluten, Lácteos, Huevo'),

  ('Crepas y Postres', 'Crepa Dulce de Fresa, Banano y Nutella',
   'Crepa artesanal rellena de crema de avellanas, fresa fresca y banano.',
   4.75, 'img/productos/crepa-fresa-nutella.webp', false, 'inmediata', 0, 'Gluten, Lácteos, Huevo, Frutos secos'),

  ('Crepas y Postres', 'Rollo de Crepa Horneada con Chocolate',
   'Crepa dulce enrollada y horneada con canela y virutas de chocolate semiamargo.',
   4.50, 'img/productos/crepa-rollo-chocolate.webp', false, 'inmediata', 0, 'Gluten, Lácteos, Huevo'),

  ('Pastelería', 'Tartaleta Artesanal de Frutas Frescas',
   'Base crujiente de masa sablée con crema pastelera de vainilla y frutas frescas.',
   3.50, 'img/productos/tartaleta-frutas.webp', false, 'inmediata', 0, 'Gluten, Lácteos, Huevo'),

  ('Pastelería', 'Pastel de Arándanos por Encargo',
   'Pastel personalizable para eventos: tamaño, relleno, extras y dedicatoria.',
   12.00, 'img/productos/pasteleria-encargo-frutas.webp', true, 'bajo_pedido', 24, 'Gluten, Lácteos, Huevo'),

  ('Bebidas Frías', 'Frappé Mocha Oreo',
   'Bebida fría batida con espresso, chocolate, crema chantilly y galleta Oreo.',
   4.25, 'img/productos/frappe-oreo.webp', false, 'inmediata', 0, 'Gluten, Lácteos, Soya'),

  ('Bebidas Frías', 'Smoothie Tropical de Fresa',
   'Bebida frappeada elaborada con fresa natural seleccionada.',
   3.75, 'img/productos/smoothie-fresa.webp', false, 'inmediata', 0, 'Ninguno'),

  ('Bebidas Frías', 'Frozen de Limón y Hierbabuena',
   'Limonada frappé refrescante aromatizada con hojas de hierbabuena fresca.',
   3.50, 'img/productos/smoothie-limon-hierbabuena.webp', false, 'inmediata', 0, 'Ninguno')
) AS v(categoria, nombre, descripcion, precio_base, imagen_url,
       es_personalizable, disponibilidad, horas_anticipacion, alergenos)
JOIN categorias c ON c.nombre = v.categoria
ON CONFLICT ON CONSTRAINT uq_productos_categoria_nombre DO NOTHING;

-- ---------------------------------------------------------------------
-- 2.1 Stock inicial de productos terminados
--     Permite demostrar el descuento al vender y la devolución al cancelar.
-- ---------------------------------------------------------------------
INSERT INTO inventario_producto (producto_id, cantidad_disponible, stock_minimo)
SELECT p.id, v.cantidad, v.minimo
FROM (VALUES
  ('Bistro',     'Club Sándwich Bistro con Papas Gajo', 20, 4),
  ('Cafés',      'Cappuccino Clásico Arte Latte',       30, 5),
  ('Pastelería', 'Pastel de Arándanos por Encargo',      5, 1)
) AS v(categoria, nombre, cantidad, minimo)
JOIN categorias c ON c.nombre = v.categoria
JOIN productos p ON p.categoria_id = c.id AND p.nombre = v.nombre
ON CONFLICT (producto_id) DO NOTHING;

-- ---------------------------------------------------------------------
-- 3. Opciones de personalización globales (producto_id NULL)
--    Regla del backend: tamano y relleno son exclusivos; extra admite varios.
-- ---------------------------------------------------------------------
INSERT INTO opciones_personalizacion (producto_id, tipo_opcion, nombre, recargo, activa)
SELECT NULL, v.tipo, v.nombre, v.recargo, true
FROM (VALUES
  ('tamano',  'Mediano (12 porciones)',                0.00),
  ('tamano',  'Grande (20 porciones)',                 8.00),
  ('tamano',  'Evento Especial (30 porciones)',       15.00),
  ('relleno', 'Dulce de leche tradicional',            0.00),
  ('relleno', 'Nutella con fresas frescas',            3.50),
  ('relleno', 'Crema de pistacho y frutos rojos',      4.50),
  ('extra',   'Corona extra de fresas con chocolate',  3.00),
  ('extra',   'Topper de 4 Macarons franceses',        4.00)
) AS v(tipo, nombre, recargo)
WHERE NOT EXISTS (
  SELECT 1
  FROM opciones_personalizacion o
  WHERE o.producto_id IS NULL
    AND o.tipo_opcion = v.tipo
    AND o.nombre = v.nombre
);

-- ---------------------------------------------------------------------
-- 4. Insumos de ejemplo para probar el kárdex
-- ---------------------------------------------------------------------
INSERT INTO insumos (
  nombre, tipo, unidad_medida_id, stock_actual, stock_minimo, costo_promedio, activo
)
SELECT
  v.nombre, v.tipo, u.id, v.stock, v.minimo, v.costo, true
FROM (VALUES
  ('Harina de trigo',   'ingrediente', 'kg',     25.000,  5.000,  1.2000),
  ('Azúcar',            'ingrediente', 'kg',     18.000,  4.000,  1.1000),
  ('Café en grano',     'ingrediente', 'kg',     10.000,  2.000, 12.0000),
  ('Leche entera',      'ingrediente', 'l',      20.000,  5.000,  1.5000),
  ('Cajas para pastel', 'empaque',     'unidad', 40.000, 10.000,  0.3500)
) AS v(nombre, tipo, unidad, stock, minimo, costo)
JOIN unidades_medida u ON u.codigo = v.unidad
ON CONFLICT (nombre) DO NOTHING;

COMMIT;

-- ---------------------------------------------------------------------
-- Verificación rápida
-- ---------------------------------------------------------------------
SELECT 'categorias' AS tabla, count(*) AS filas FROM categorias
UNION ALL SELECT 'productos', count(*) FROM productos
UNION ALL SELECT 'opciones_personalizacion', count(*) FROM opciones_personalizacion
UNION ALL SELECT 'insumos', count(*) FROM insumos
UNION ALL SELECT 'inventario_producto', count(*) FROM inventario_producto;
