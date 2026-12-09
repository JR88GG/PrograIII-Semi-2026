// js/adapters.js
function mapaDeCategorias(categorias) {
    const mapa = {};
    (categorias || []).forEach((c) => {
        mapa[c.id] = c.nombre;
    });
    return mapa;
}

function adaptarProducto(producto, mapaCategorias) {
    const disponibilidad = producto.disponibilidad || 'inmediata';
    return {
        id: producto.id,
        nombre: producto.nombre,
        categoria: producto.categoria || mapaCategorias[producto.categoria_id] || 'General',
        categoria_id: producto.categoria_id,
        descripcion: producto.descripcion || '',
        precio_base: Number.parseFloat(producto.precio_base) || 0,
        imagen_url: producto.imagen_url || 'img/productos/latte-especial.webp',
        activo: producto.activo !== false,
        es_personalizable: !!producto.es_personalizable,
        disponible_hoy: disponibilidad === 'inmediata',
        disponibilidad: disponibilidad,
        horas_anticipacion: producto.horas_anticipacion || 0,
        alergenos: producto.alergenos || ''
    };
}
const ESTADOS_PEDIDO = {
    recibido: "Recibido",
    en_preparacion: "En preparación",
    listo: "Listo",
    entregado: "Entregado",
    cancelado: "Cancelado"
};

function adaptarPedido(pedido) {
    const detalles = Array.isArray(pedido.detalles) ? pedido.detalles : [];

    const resumenDetalles = detalles
        .map((d) => {
            const nombre = d.producto?.nombre || d.producto_nombre || d.nombre || "Producto";
            return `${nombre} (x${d.cantidad})`;
        })
        .join(" + ");

    const metodoPago =
        typeof pedido.metodo_pago === "string"
            ? pedido.metodo_pago
            : pedido.metodo_pago?.nombre ||
              pedido.metodo_pago_nombre ||
              (pedido.metodo_pago_id ? `Método #${pedido.metodo_pago_id}` : "—");

    let entrega = pedido.tipo_entrega_etiqueta || pedido.tipo_entrega || "—";
    if (pedido.tipo_entrega === "domicilio") {
        entrega = pedido.direccion_entrega
            ? `Domicilio (${pedido.direccion_entrega})`
            : "Domicilio";
    } else if (pedido.tipo_entrega === "recoger") {
        entrega = "Retiro en local";
    }

    return {
        id: pedido.id,
        codigo: pedido.codigo || `#MOC-${String(pedido.id).padStart(4, "0")}`,
        fecha: pedido.fecha,
        cliente_nombre: pedido.cliente_nombre || pedido.contacto_nombre || "Cliente",
        cliente_telefono: pedido.cliente_telefono || pedido.contacto_telefono || "",
        detalle_resumen: pedido.detalle_resumen || resumenDetalles || "Sin detalle",
        tipo_entrega: entrega,
        metodo_pago: metodoPago,
        total: Number.parseFloat(pedido.total) || 0,
        estado: ESTADOS_PEDIDO[pedido.estado] || pedido.estado || "Recibido",
        estado_codigo: pedido.estado || "recibido",
        notas: pedido.notas || "",
        detalles
    };
}