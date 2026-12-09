-- =====================================================================
--  Café Mocca — Historial sintético para el motor de sugerencias (demo)
--
--  Requisitos:
--    - Haber aplicado cafe_mocca_schema.sql y seed_demo.sql.
--    - Existir al menos un usuario con rol 'cliente'.
--
--  Ejecutar con:
--    psql -U postgres -h localhost -d cafe_mocca -v ON_ERROR_STOP=1 -f seed_historial.sql
--
--  Características:
--    - 45 días de historial, 2–5 pedidos por día, 1–3 productos por pedido.
--    - 90 % entregados y 10 % cancelados (la IA excluye los cancelados).
--    - 50 % domicilio (costo de envío desde configuracion) y 50 % retiro.
--    - Costo histórico por línea: precio_aplicado * 0.40 (no hay recetas).
--    - Reproducible con setseed(0.4242).
--    - Solo inserta datos de demostración; no toca el esquema ni el stock.
-- =====================================================================

BEGIN;

SELECT setseed(0.4242);

-- Limpieza de ejecuciones anteriores del seed.
DELETE FROM pedidos WHERE notas = 'SEED_HISTORIAL';
DELETE FROM sugerencias_ia;

DO $$
DECLARE
    v_cliente_id  integer;
    v_metodo_id   smallint;
    v_envio       numeric(10,2);
    v_hoy         date;
    v_dia         date;
    v_offs        integer;
    v_pedidos_dia integer;
    v_i           integer;
    v_j           integer;
    v_hora        time;
    v_fecha       timestamptz;
    v_tipo        varchar(10);
    v_direccion   varchar(255);
    v_entrega     timestamptz;
    v_estado      varchar(15);
    v_pedido_id   integer;
    v_productos   integer[];
    v_cantidades  integer[];
    v_lineas      integer;
    v_precio      numeric(10,2);
    v_cantidad    integer;
    v_subtotal    numeric(10,2);
    v_envio_linea numeric(10,2);
    v_contacto    varchar(100);
    v_telefono    varchar(20);
BEGIN
    SELECT id INTO v_cliente_id
    FROM usuarios
    WHERE rol = 'cliente'
    ORDER BY id
    LIMIT 1;
    IF v_cliente_id IS NULL THEN
        RAISE EXCEPTION 'seed_historial: no hay un usuario con rol cliente';
    END IF;

    SELECT id INTO v_metodo_id
    FROM metodos_pago
    WHERE activo
    ORDER BY id
    LIMIT 1;
    IF v_metodo_id IS NULL THEN
        RAISE EXCEPTION 'seed_historial: no hay métodos de pago activos';
    END IF;

    SELECT valor::numeric INTO v_envio
    FROM configuracion
    WHERE clave = 'costo_envio_domicilio';
    v_envio := COALESCE(v_envio, 2.50);

    v_hoy := (now() AT TIME ZONE 'America/El_Salvador')::date;

    FOR v_offs IN 1..45 LOOP
        v_dia := v_hoy - v_offs;
        v_pedidos_dia := 2 + floor(random() * 4)::int;

        FOR v_i IN 1..v_pedidos_dia LOOP
            v_hora := time '08:00' + (floor(random() * 660) * interval '1 minute');
            v_fecha := (v_dia::timestamp + v_hora) AT TIME ZONE 'America/El_Salvador';

            IF random() < 0.5 THEN
                v_tipo := 'domicilio';
                v_direccion := 'Colonia Demo ' || (1 + floor(random() * 50))::int || ', Usulután';
                v_entrega := v_fecha + interval '2 hours';
                v_envio_linea := v_envio;
            ELSE
                v_tipo := 'recoger';
                v_direccion := NULL;
                v_entrega := NULL;
                v_envio_linea := 0;
            END IF;

            IF random() < 0.10 THEN
                v_estado := 'cancelado';
            ELSE
                v_estado := 'entregado';
            END IF;

            v_lineas := 1 + floor(random() * 3)::int;
            v_productos := '{}';
            v_cantidades := '{}';

            SELECT array_agg(id) INTO v_productos
            FROM (
                SELECT id
                FROM productos
                WHERE activo
                ORDER BY random()
                LIMIT v_lineas
            ) AS elegidos;

            v_lineas := COALESCE(array_length(v_productos, 1), 0);
            v_subtotal := 0;

            FOR v_j IN 1..v_lineas LOOP
                SELECT precio_base INTO v_precio
                FROM productos
                WHERE id = v_productos[v_j];

                v_cantidad := 1 + floor(random() * 3)::int;
                v_cantidades := array_append(v_cantidades, v_cantidad);
                v_subtotal := v_subtotal + v_precio * v_cantidad;
            END LOOP;

            IF v_lineas = 0 THEN
                CONTINUE;
            END IF;

            v_contacto := 'Cliente Demo ' || (1 + floor(random() * 40))::int;
            v_telefono := '7000-' || lpad((1 + floor(random() * 9999))::int::text, 4, '0');

            INSERT INTO pedidos (
                usuario_id, fecha, estado, tipo_entrega, direccion_entrega,
                fecha_entrega_programada, metodo_pago_id, contacto_nombre,
                contacto_telefono, subtotal, costo_envio, total, notas
            ) VALUES (
                v_cliente_id, v_fecha, v_estado, v_tipo, v_direccion,
                v_entrega, v_metodo_id, v_contacto,
                v_telefono, v_subtotal, v_envio_linea,
                v_subtotal + v_envio_linea, 'SEED_HISTORIAL'
            )
            RETURNING id INTO v_pedido_id;

            FOR v_j IN 1..v_lineas LOOP
                SELECT precio_base INTO v_precio
                FROM productos
                WHERE id = v_productos[v_j];

                INSERT INTO detalle_pedido (
                    pedido_id, producto_id, cantidad, precio_aplicado,
                    recargo_personalizacion, costo_unitario_estimado
                ) VALUES (
                    v_pedido_id, v_productos[v_j], v_cantidades[v_j], v_precio,
                    0, round(v_precio * 0.40, 4)
                );
            END LOOP;
        END LOOP;
    END LOOP;
END $$;

COMMIT;

-- ---------------------------------------------------------------------
-- Verificación sugerida
--
--   select count(*) from pedidos where notas = 'SEED_HISTORIAL';
--
--   select producto_id,
--          count(distinct (fecha at time zone 'America/El_Salvador')::date) as dias
--   from pedidos p
--   join detalle_pedido d on d.pedido_id = p.id
--   where p.estado <> 'cancelado'
--   group by 1
--   order by 2 desc;
-- ---------------------------------------------------------------------
