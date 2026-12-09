// js/carrito.js
// Capa de datos del carrito: única fuente de verdad para todas las páginas.
const Carrito = (() => {
  const CLAVE = "mocca_carrito";
  const CLAVES_ANTIGUAS = ["mocca_cart", "mocca_cart_v2"];

  function limpiarClavesAntiguas() {
    CLAVES_ANTIGUAS.forEach((clave) => localStorage.removeItem(clave));
  }

  function normalizar(item) {
    return {
      producto_id: Number(item.producto_id),
      nombre: String(item.nombre || "").trim(),
      precio_unitario: Number(item.precio_unitario) || 0,
      imagen_url: typeof item.imagen_url === "string" ? item.imagen_url : "",
      cantidad: Math.max(1, Number.parseInt(item.cantidad, 10) || 1),
      personalizacion:
        item.personalizacion && typeof item.personalizacion === "object"
          ? item.personalizacion
          : null
    };
  }

  function leer() {
    limpiarClavesAntiguas();
    try {
      const crudo = localStorage.getItem(CLAVE);
      if (!crudo) return [];
      const datos = JSON.parse(crudo);
      if (!Array.isArray(datos)) return [];
      return datos
        .filter((item) => item && Number.isFinite(Number(item.producto_id)))
        .map(normalizar);
    } catch {
      return [];
    }
  }

  function guardar(items) {
    localStorage.setItem(CLAVE, JSON.stringify(items.map(normalizar)));
    actualizarContador();
    return items;
  }

  function agregar(producto, cantidad = 1) {
    const items = leer();
    const entrada = normalizar({
      producto_id: producto.producto_id ?? producto.id,
      nombre: producto.nombre,
      precio_unitario: producto.precio_unitario ?? producto.precio_base,
      imagen_url: producto.imagen_url,
      cantidad,
      personalizacion: producto.personalizacion || null
    });

    if (!entrada.personalizacion) {
      const existente = items.find(
        (item) => item.producto_id === entrada.producto_id && !item.personalizacion
      );
      if (existente) {
        existente.cantidad += entrada.cantidad;
        guardar(items);
        return existente;
      }
    }

    items.push(entrada);
    guardar(items);
    return entrada;
  }

  function cambiarCantidad(indice, delta) {
    const items = leer();
    if (!items[indice]) return items;
    items[indice].cantidad += delta;
    if (items[indice].cantidad <= 0) items.splice(indice, 1);
    return guardar(items);
  }

  function eliminar(indice) {
    const items = leer();
    items.splice(indice, 1);
    return guardar(items);
  }

  function vaciar() {
    return guardar([]);
  }

  function totalItems() {
    return leer().reduce((total, item) => total + item.cantidad, 0);
  }

  function subtotal() {
    return leer().reduce(
      (total, item) => total + item.precio_unitario * item.cantidad,
      0
    );
  }

  function totalLinea(item) {
    return (Number(item.precio_unitario) || 0) * (Number(item.cantidad) || 0);
  }
   const CLAVE_DUENO = "mocca_carrito_dueno";

  function limpiarSiCambiaDueno(usuarioId) {
    const duenoAnterior = localStorage.getItem(CLAVE_DUENO);
    if (duenoAnterior && duenoAnterior !== String(usuarioId)) {
      guardar([]);
    }
    localStorage.setItem(CLAVE_DUENO, String(usuarioId));
  }

  function cerrarSesion() {
    guardar([]);
    localStorage.removeItem(CLAVE_DUENO);
  }

  function resolverRuta(rutaRelativa) {
    if (!rutaRelativa) return "../img/productos/barista-latte-art.webp";
    if (rutaRelativa.startsWith("http") || rutaRelativa.startsWith("../")) {
      return rutaRelativa;
    }
    return `../${rutaRelativa}`;
  }

  function actualizarContador() {
    const badge = document.getElementById("nav-cart-count");
    if (!badge) return;
    badge.textContent = String(totalItems());
  }

  return {
    CLAVE, leer, guardar, agregar, cambiarCantidad, eliminar, vaciar,
    totalItems, subtotal, totalLinea, resolverRuta, actualizarContador,
    limpiarSiCambiaDueno, cerrarSesion
  };
})();