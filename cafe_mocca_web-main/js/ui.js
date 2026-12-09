const MoccaUI = {

  resolverRuta(rutaRelativa) {
    if (!rutaRelativa) return "";
    if (rutaRelativa.startsWith("http") || rutaRelativa.startsWith("../")) return rutaRelativa;
    return `../${rutaRelativa}`;
  },

  formatearMoneda(monto) {
    const numero = Number.parseFloat(monto);
    if (Number.isNaN(numero)) return "$0.00";
    return new Intl.NumberFormat("es-SV", {
      style: "currency",
      currency: "USD"
    }).format(numero);
  },

  formatearFechaSV(fechaIso) {
    try {
      const fecha = new Date(fechaIso);
      return new Intl.DateTimeFormat("es-SV", {
        timeZone: "America/El_Salvador",
        dateStyle: "short",
        timeStyle: "short"
      }).format(fecha);
    } catch {
      return fechaIso;
    }
  },

  obtenerCarrito() {
    return Carrito.leer();
  },

  guardarCarrito(items) {
    Carrito.guardar(items);
  },

  agregarAlCarrito(producto, cantidad = 1, personalizacion = null, precioCalculado = null) {
    Carrito.agregar({
      producto_id: producto.id,
      nombre: producto.nombre,
      precio_unitario: precioCalculado !== null ? precioCalculado : producto.precio_base,
      imagen_url: producto.imagen_url,
      personalizacion: personalizacion
    }, cantidad);
    this.mostrarAviso(`Se agregó "${producto.nombre}" al carrito.`);
  },

  actualizarBadgeCarrito() {
    if (typeof Carrito === "undefined") return;
    Carrito.actualizarContador();
  },

  mostrarAviso(mensaje) {
    const toastEl = document.getElementById("mocca-toast");
    const toastBody = document.getElementById("mocca-toast-msg");
    if (!toastEl || !toastBody) return;
    toastBody.textContent = mensaje;
    if (window.bootstrap && window.bootstrap.Toast) {
      const toast = window.bootstrap.Toast.getOrCreateInstance(toastEl);
      toast.show();
    }
  },

   async cargarDatos(endpointUrl, mockJsonPath, usarMockSiFalla = false) {
    if (USE_MOCK_DATA) {
      const respuesta = await fetch(this.resolverRuta(mockJsonPath));
      if (!respuesta.ok) throw new Error(`Error HTTP ${respuesta.status}`);
      return await respuesta.json();
    }
    try {
      return await apiFetch(endpointUrl);
    } catch (error) {
      if (usarMockSiFalla && mockJsonPath) {
        const respuesta = await fetch(this.resolverRuta(mockJsonPath));
        if (respuesta.ok) return await respuesta.json();
      }
      throw error;
    }
  },

  async cargarCategorias() {
    try {
      return await this.cargarDatos("/categorias", "data/categorias.json");
    } catch {
      return [];
    }
  },

  async cargarProductos() {
    const [productos, categorias] = await Promise.all([
      this.cargarDatos("/productos", "data/productos.json"),
      this.cargarCategorias()
    ]);
    const mapa = mapaDeCategorias(categorias);
    return productos.map((p) => adaptarProducto(p, mapa));
  },

  async cargarHorariosFooter() {
    const lista = document.getElementById("footer-horarios-lista");
    if (!lista) return;
    try {
      const horarios = await this.cargarDatos("/horarios", "data/horarios.json");
      lista.replaceChildren();
      horarios.forEach((item) => {
        const li = document.createElement("li");
        li.className = "mb-1";
        const strong = document.createElement("strong");
        strong.textContent = `${item.dias}: `;
        const span = document.createElement("span");
        span.textContent = item.horario;
        li.appendChild(strong);
        li.appendChild(span);
        lista.appendChild(li);
      });
    } catch {
      lista.replaceChildren();
      const li = document.createElement("li");
      li.textContent = "Lun a vie 7:00 a.m.–5:30 p.m. · Sáb 7:30 a.m.–4:00 p.m. · Dom 8:00 a.m.–2:00 p.m.";
      lista.appendChild(li);
    }
  },

  crearBadgeEstadoPedido(estado) {
    const badge = document.createElement("span");
    badge.textContent = estado;
    switch (estado) {
      case "Recibido":
        badge.className = "mocca-badge mocca-badge-info";
        break;
      case "En preparación":
        badge.className = "mocca-badge mocca-badge-aviso";
        break;
      case "Listo":
        badge.className = "mocca-badge mocca-badge-ok";
        break;
      case "Entregado":
        badge.className = "mocca-badge mocca-badge-neutro";
        break;
      case "Cancelado":
        badge.className = "mocca-badge mocca-badge-error";
        break;
      default:
        badge.className = "mocca-badge mocca-badge-neutro";
    }
    return badge;
  },

  crearTarjetaProducto(producto) {
    const col = document.createElement("div");
    col.className = "col-12 col-sm-6 col-lg-4";

    const card = document.createElement("article");
    card.className = "mocca-card";

    const imgWrapper = document.createElement("div");
    imgWrapper.className = "mocca-card-img-wrapper";

    const badge = document.createElement("span");
    if (producto.es_personalizable) {
      badge.className = "mocca-badge mocca-badge-cereza mocca-badge-floating";
      badge.textContent = `Bajo pedido (${producto.horas_anticipacion}h)`;
    } else {
      badge.className = "mocca-badge mocca-badge-ok mocca-badge-floating";
      badge.textContent = "Disponible hoy";
    }
    imgWrapper.appendChild(badge);

    const img = document.createElement("img");
    img.className = "mocca-card-img";
    img.src = this.resolverRuta(producto.imagen_url);
    img.alt = `Fotografía de ${producto.nombre}`;
    img.width = 400;
    img.height = 300;
    img.loading = "lazy";
    imgWrapper.appendChild(img);

    const body = document.createElement("div");
    body.className = "mocca-card-body";

    const catTag = document.createElement("span");
    catTag.className = "small texto-suave mb-1";
    catTag.textContent = producto.categoria;

    const title = document.createElement("h3");
    title.className = "h5 mb-2";
    const titleLink = document.createElement("a");
    titleLink.href = `producto.html?id=${encodeURIComponent(producto.id)}`;
    titleLink.className = "text-decoration-none";
    titleLink.textContent = producto.nombre;
    title.appendChild(titleLink);

    const desc = document.createElement("p");
    desc.className = "small texto-suave flex-grow-1 mb-3";
    desc.textContent = producto.descripcion;

    const footerRow = document.createElement("div");
    footerRow.className = "d-flex align-items-center justify-content-between mt-auto pt-2 border-top";

    const price = document.createElement("span");
    price.className = "mocca-price";
    price.textContent = this.formatearMoneda(producto.precio_base);

    const actionBtn = document.createElement("button");
    actionBtn.type = "button";
    actionBtn.className = "btn-mocca-secondary";

    if (producto.es_personalizable) {
      actionBtn.textContent = "Personalizar";
      actionBtn.addEventListener("click", () => {
        window.location.href = `personalizar.html?id=${encodeURIComponent(producto.id)}`;
      });
    } else {
      actionBtn.textContent = "Agregar";
      actionBtn.addEventListener("click", () => {
        this.agregarAlCarrito(producto, 1);
      });
    }

    footerRow.appendChild(price);
    footerRow.appendChild(actionBtn);

    body.appendChild(catTag);
    body.appendChild(title);
    body.appendChild(desc);
    body.appendChild(footerRow);

    card.appendChild(imgWrapper);
    card.appendChild(body);
    col.appendChild(card);

    return col;
  },

  async inicializarHome() {
    const contenedor = document.getElementById("home-destacados-grid");
    const estado = document.getElementById("home-estado");
    if (!contenedor || !estado) return;

    try {
      const productos = await this.cargarProductos();
      const destacados = productos.filter((p) => p.activo && p.imagen_url).slice(0, 4);
      estado.classList.add("d-none");
      contenedor.replaceChildren();

      if (destacados.length === 0) {
        estado.classList.remove("d-none");
        estado.textContent = "No hay platillos destacados disponibles en este momento.";
        return;
      }

      destacados.forEach((prod) => {
        contenedor.appendChild(this.crearTarjetaProducto(prod));
      });
    } catch {
      estado.classList.remove("d-none");
      estado.textContent = "No pudimos cargar las especialidades del Bistro. Intenta recargar la página.";
    }
  },

   async inicializarCatalogo() {
    const grid = document.getElementById("catalogo-grid");
    const estado = document.getElementById("catalogo-estado");
    const buscador = document.getElementById("catalogo-buscar");
    const chipsContainer = document.getElementById("catalogo-chips");
    if (!grid || !estado) return;

    let productosGlobal = [];
    let categoriaActual = "Todos";

    const renderizar = () => {
      const texto = buscador ? buscador.value.trim().toLowerCase() : "";
      const filtrados = productosGlobal.filter((p) => {
        if (!p.activo) return false;
        const coincideCat = categoriaActual === "Todos" || p.categoria === categoriaActual;
        const coincideTexto =
          p.nombre.toLowerCase().includes(texto) ||
          p.descripcion.toLowerCase().includes(texto) ||
          (p.alergenos && p.alergenos.toLowerCase().includes(texto));
        return coincideCat && coincideTexto;
      });

      grid.replaceChildren();
      if (filtrados.length === 0) {
        estado.classList.remove("d-none");
        estado.textContent = "No encontramos productos que coincidan con tu búsqueda.";
        return;
      }

      estado.classList.add("d-none");
      filtrados.forEach((prod) => grid.appendChild(this.crearTarjetaProducto(prod)));
    };

    const crearChip = (texto, valor) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "mocca-chip";
      btn.setAttribute("data-categoria", valor);
      btn.setAttribute("aria-pressed", "false");
      btn.textContent = texto;
      if (valor === categoriaActual) {
        btn.classList.add("active");
        btn.setAttribute("aria-pressed", "true");
      }
      btn.addEventListener("click", () => {
        categoriaActual = valor;
        chipsContainer.querySelectorAll("button[data-categoria]").forEach((b) => {
          const activo = b === btn;
          b.classList.toggle("active", activo);
          b.setAttribute("aria-pressed", String(activo));
        });
        renderizar();
      });
      return btn;
    };

    try {
      const [productos, categorias] = await Promise.all([
        this.cargarProductos(),
        this.cargarCategorias()
      ]);
      productosGlobal = productos;

      if (chipsContainer) {
        chipsContainer.replaceChildren();
        chipsContainer.appendChild(crearChip("Todos", "Todos"));
        categorias.forEach((c) => chipsContainer.appendChild(crearChip(c.nombre, c.nombre)));
      }

      renderizar();
      if (buscador) buscador.addEventListener("input", renderizar);
    } catch {
      estado.classList.remove("d-none");
      estado.textContent = "No pudimos cargar el menú de Café Mocca. Verifica que la API esté en línea y reintenta.";
    }
  },

  async inicializarDetalleProducto() {
    const contenedor = document.getElementById("detalle-producto-contenido");
    const estado = document.getElementById("detalle-estado");
    if (!contenedor || !estado) return;

    const params = new URLSearchParams(window.location.search);
    const idParam = Number.parseInt(params.get("id") || "1", 10);

    try {
      const productos = await this.cargarProductos();
      const producto = productos.find((p) => p.id === idParam) || productos[0];

      if (!producto) {
        estado.textContent = "El producto solicitado no existe.";
        return;
      }

      estado.classList.add("d-none");
      contenedor.classList.remove("d-none");

      const img = document.getElementById("detalle-img");
      img.src = this.resolverRuta(producto.imagen_url);
      img.alt = `Fotografía detallada de ${producto.nombre}`;

      document.getElementById("detalle-categoria").textContent = producto.categoria;
      document.getElementById("detalle-titulo").textContent = producto.nombre;
      document.getElementById("detalle-precio").textContent = this.formatearMoneda(producto.precio_base);
      document.getElementById("detalle-descripcion").textContent = producto.descripcion;
      document.getElementById("detalle-alergenos").textContent = producto.alergenos || "Ninguno reportado";

      const badge = document.getElementById("detalle-badge");
      if (producto.es_personalizable) {
        badge.className = "mocca-badge mocca-badge-cereza";
        badge.textContent = `Bajo pedido (${producto.horas_anticipacion}h de anticipación)`;
      } else {
        badge.className = "mocca-badge mocca-badge-ok";
        badge.textContent = "Disponible hoy en vitrina y bistro";
      }

      const inputCant = document.getElementById("detalle-cantidad");
      const btnMenos = document.getElementById("btn-cant-menos");
      const btnMas = document.getElementById("btn-cant-mas");
      const btnAccion = document.getElementById("detalle-btn-principal");

      btnMenos.addEventListener("click", () => {
        const actual = Number.parseInt(inputCant.value, 10) || 1;
        if (actual > 1) inputCant.value = String(actual - 1);
      });

      btnMas.addEventListener("click", () => {
        const actual = Number.parseInt(inputCant.value, 10) || 1;
        if (actual < 20) inputCant.value = String(actual + 1);
      });

      if (producto.es_personalizable) {
        btnAccion.textContent = "Personalizar este pastel";
        btnAccion.addEventListener("click", () => {
          window.location.href = `personalizar.html?id=${encodeURIComponent(producto.id)}`;
        });
      } else {
        btnAccion.textContent = "Agregar al pedido";
        btnAccion.addEventListener("click", () => {
          const cant = Number.parseInt(inputCant.value, 10) || 1;
          this.agregarAlCarrito(producto, cant);
        });
      }
    } catch {
      estado.classList.remove("d-none");
      estado.textContent = "Error al cargar la información del producto.";
    }
  },

  async inicializarPersonalizar() {
    const form = document.getElementById("form-personalizar");
    if (!form) return;

    const selectTamano = document.getElementById("pers-tamano");
    const selectRelleno = document.getElementById("pers-relleno");
    const contenedorExtras = document.getElementById("pers-extras-container");
    const inputFecha = document.getElementById("pers-fecha");
    const inputDedicatoria = document.getElementById("pers-dedicatoria");
    const inputNotas = document.getElementById("pers-notas");
    const spanBase = document.getElementById("pers-precio-base");
    const spanRecargos = document.getElementById("pers-precio-recargos");
    const spanTotal = document.getElementById("pers-precio-total");
    const spanNombre = document.getElementById("pers-producto-nombre");
    const imgProducto = document.getElementById("pers-producto-img");
    const badgeAnticipacion = document.getElementById("pers-anticipacion");
    const btnEnviar = form.querySelector('button[type="submit"]');

    const mostrarErrorCarga = (mensaje) => {
      const alerta = document.createElement("div");
      alerta.className = "alert alert-danger";
      alerta.setAttribute("role", "alert");
      alerta.textContent = mensaje;
      form.parentElement.insertBefore(alerta, form);
    };

    const manana = new Date(Date.now() + 24 * 60 * 60 * 1000);
    const yyyy = manana.getFullYear();
    const mm = String(manana.getMonth() + 1).padStart(2, "0");
    const dd = String(manana.getDate()).padStart(2, "0");
    const minDateStr = `${yyyy}-${mm}-${dd}`;
    inputFecha.min = minDateStr;
    inputFecha.value = minDateStr;

    const params = new URLSearchParams(window.location.search);
    const idParam = Number.parseInt(params.get("id") || "", 10);

    let producto = null;
    let opcionesPorTipo = { tamano: [], relleno: [], sabor: [], extra: [] };

    btnEnviar.disabled = true;
    try {
      const productos = await this.cargarProductos();
      producto =
        productos.find((p) => p.id === idParam && p.es_personalizable) ||
        productos.find((p) => p.es_personalizable);

      if (!producto) {
        mostrarErrorCarga("No hay productos personalizables disponibles en este momento.");
        return;
      }

      const opciones = await this.cargarDatos(`/productos/${producto.id}/opciones`);
      opcionesPorTipo = opciones.reduce(
        (acc, opcion) => {
          const lista = acc[opcion.tipo_opcion] || (acc[opcion.tipo_opcion] = []);
          lista.push(opcion);
          return acc;
        },
        { tamano: [], relleno: [], sabor: [], extra: [] }
      );
    } catch (error) {
      mostrarErrorCarga(error.message || "No se pudieron cargar las opciones de personalización.");
      return;
    }
    btnEnviar.disabled = false;

    const precioBase = Number.parseFloat(producto.precio_base) || 0;
    const horas = Math.max(Number.parseInt(producto.horas_anticipacion, 10) || 0, 24);

    if (spanNombre) spanNombre.textContent = producto.nombre;
    if (badgeAnticipacion) badgeAnticipacion.textContent = `Anticipación mínima: ${horas} horas`;
    if (imgProducto) {
      imgProducto.src = this.resolverRuta(producto.imagen_url);
      imgProducto.alt = `Vista previa de ${producto.nombre}`;
    }

    const llenarSelect = (select, lista, textoVacio) => {
      select.replaceChildren();
      if (lista.length === 0) {
        const opcion = document.createElement("option");
        opcion.value = "";
        opcion.textContent = textoVacio;
        select.appendChild(opcion);
        select.disabled = true;
        return;
      }
      lista.forEach((item) => {
        const opcion = document.createElement("option");
        opcion.value = String(item.id);
        opcion.dataset.recargo = String(item.recargo);
        opcion.dataset.nombre = item.nombre;
        const recargo = Number.parseFloat(item.recargo) || 0;
        opcion.textContent =
          recargo > 0
            ? `${item.nombre} (+${this.formatearMoneda(recargo)})`
            : `${item.nombre} (incluido)`;
        select.appendChild(opcion);
      });
      select.disabled = false;
    };

    llenarSelect(selectTamano, opcionesPorTipo.tamano, "Sin tamaños disponibles");
    llenarSelect(selectRelleno, opcionesPorTipo.relleno, "Sin rellenos disponibles");

    contenedorExtras.replaceChildren();
    if (opcionesPorTipo.extra.length === 0) {
      const aviso = document.createElement("p");
      aviso.className = "small texto-suave mb-0";
      aviso.textContent = "Este producto no tiene extras disponibles.";
      contenedorExtras.appendChild(aviso);
    }
    opcionesPorTipo.extra.forEach((item) => {
      const col = document.createElement("div");
      col.className = "col-12 col-md-6";

      const card = document.createElement("div");
      card.className = "form-check mocca-option-card";

      const interior = document.createElement("div");
      const input = document.createElement("input");
      input.type = "checkbox";
      input.className = "form-check-input me-2";
      input.id = `pers-extra-${item.id}`;
      input.value = String(item.id);
      input.dataset.recargo = String(item.recargo);
      input.dataset.nombre = item.nombre;

      const label = document.createElement("label");
      label.className = "form-check-label fw-medium";
      label.setAttribute("for", input.id);
      label.textContent = item.nombre;

      interior.append(input, label);

      const badge = document.createElement("span");
      badge.className = "mocca-badge mocca-badge-aviso";
      badge.textContent = `+${this.formatearMoneda(item.recargo)}`;

      card.append(interior, badge);
      col.appendChild(card);
      contenedorExtras.appendChild(col);
    });

    const extrasMarcados = () =>
      Array.from(contenedorExtras.querySelectorAll('input[type="checkbox"]:checked'));

    const recargoDeSelect = (select) => {
      if (select.disabled) return 0;
      const opcion = select.selectedOptions[0];
      return opcion ? Number.parseFloat(opcion.dataset.recargo || "0") || 0 : 0;
    };

    const recalcularTotal = () => {
      const sumaRecargos =
        recargoDeSelect(selectTamano) +
        recargoDeSelect(selectRelleno) +
        extrasMarcados().reduce(
          (total, input) => total + (Number.parseFloat(input.dataset.recargo || "0") || 0),
          0
        );
      spanBase.textContent = this.formatearMoneda(precioBase);
      spanRecargos.textContent = `+${this.formatearMoneda(sumaRecargos)}`;
      spanTotal.textContent = this.formatearMoneda(precioBase + sumaRecargos);
      return precioBase + sumaRecargos;
    };

    [selectTamano, selectRelleno].forEach((select) =>
      select.addEventListener("change", recalcularTotal)
    );
    contenedorExtras.addEventListener("change", recalcularTotal);
    recalcularTotal();

    form.addEventListener("submit", (e) => {
      e.preventDefault();

      if (!inputFecha.value || inputFecha.value < minDateStr) {
        inputFecha.classList.add("is-invalid");
        return;
      }
      inputFecha.classList.remove("is-invalid");

      const opcionesElegidas = [];
      const agregarOpcion = (id) => {
        if (id && !opcionesElegidas.some((o) => o.opcion_id === id)) {
          opcionesElegidas.push({ opcion_id: id });
        }
      };

      if (!selectTamano.disabled && selectTamano.value) {
        agregarOpcion(Number(selectTamano.value));
      }
      if (!selectRelleno.disabled && selectRelleno.value) {
        agregarOpcion(Number(selectRelleno.value));
      }
      extrasMarcados().forEach((input) => agregarOpcion(Number(input.value)));

      const nombresExtras = extrasMarcados()
        .map((input) => input.dataset.nombre)
        .filter(Boolean);

      const totalEstimado = recalcularTotal();
      const personalizacion = {
        tamano: selectTamano.selectedOptions[0]?.dataset.nombre || "",
        sabor_relleno: selectRelleno.selectedOptions[0]?.dataset.nombre || "",
        extras: nombresExtras.join(", "),
        mensaje: inputDedicatoria.value.trim(),
        notas: inputNotas.value.trim(),
        fecha_entrega_deseada: inputFecha.value,
        opciones: opcionesElegidas
      };

      this.agregarAlCarrito(producto, 1, personalizacion, totalEstimado);
    });
  },

  async inicializarAdminDashboard() {
    const tbody = document.getElementById("dashboard-pedidos-tbody");
    const kpiAlertas = document.getElementById("kpi-inventario-bajo");
    const kpiVentas = document.getElementById("kpi-ventas-hoy");
    const kpiDelta = document.getElementById("kpi-ventas-delta");
    const kpiPendientes = document.getElementById("kpi-pedidos-pendientes");
    const kpiPendientesDetalle = document.getElementById("kpi-pedidos-detalle");
    const chart = document.getElementById("ventas-semana-chart");
    const totalSemana = document.getElementById("ventas-semana-total");
    if (!tbody) return;

    const mismoDia = (a, b) =>
      a.getFullYear() === b.getFullYear() &&
      a.getMonth() === b.getMonth() &&
      a.getDate() === b.getDate();

    const sumar = (lista) => lista.reduce((total, p) => total + p.total, 0);

    try {
      const [pedidosCrudos, insumos] = await Promise.all([
        this.cargarDatos("/pedidos", "data/pedidos.json", true),
        this.cargarDatos("/insumos", "data/insumos.json", true)
      ]);
      const pedidos = pedidosCrudos.map(adaptarPedido);
      const noCancelados = pedidos.filter((p) => p.estado_codigo !== "cancelado");
      const hoy = new Date();
      const ayer = new Date(hoy);
      ayer.setDate(hoy.getDate() - 1);

      const ventasHoy = sumar(
        noCancelados.filter((p) => mismoDia(new Date(p.fecha), hoy))
      );
      const ventasAyer = sumar(
        noCancelados.filter((p) => mismoDia(new Date(p.fecha), ayer))
      );

      if (kpiVentas) kpiVentas.textContent = this.formatearMoneda(ventasHoy);

      if (kpiDelta) {
        if (ventasAyer > 0) {
          const variacion = ((ventasHoy - ventasAyer) / ventasAyer) * 100;
          kpiDelta.textContent = `${variacion >= 0 ? "+" : ""}${variacion.toFixed(0)}% vs. ayer`;
          kpiDelta.className = `mocca-badge ${variacion >= 0 ? "mocca-badge-ok" : "mocca-badge-error"}`;
        } else {
          kpiDelta.textContent = ventasHoy > 0 ? "Sin ventas ayer" : "—";
          kpiDelta.className = "mocca-badge mocca-badge-neutro";
        }
      }

      const pendientes = noCancelados.filter((p) =>
        ["recibido", "en_preparacion", "listo"].includes(p.estado_codigo)
      );
      const enPreparacion = pendientes.filter(
        (p) => p.estado_codigo === "en_preparacion"
      ).length;
      const listos = pendientes.filter((p) => p.estado_codigo === "listo").length;

      if (kpiPendientes) {
        kpiPendientes.textContent = `${pendientes.length} ${pendientes.length === 1 ? "pedido" : "pedidos"}`;
      }
      if (kpiPendientesDetalle) {
        kpiPendientesDetalle.textContent = `${enPreparacion} en preparación · ${listos} listos para entregar`;
      }

      const bajos = insumos.filter((i) => i.estado === "Bajo" || i.estado === "Sin stock");
      if (kpiAlertas) {
        kpiAlertas.textContent = `${bajos.length} ${bajos.length === 1 ? "alerta activa" : "alertas activas"}`;
      }

      if (chart) {
        const dias = [];
        for (let i = 6; i >= 0; i -= 1) {
          const dia = new Date(hoy);
          dia.setDate(hoy.getDate() - i);
          dias.push(dia);
        }
        const totales = dias.map((dia) =>
          sumar(noCancelados.filter((p) => mismoDia(new Date(p.fecha), dia)))
        );
        const maximo = Math.max(...totales, 0);
        const totalPeriodo = totales.reduce((a, b) => a + b, 0);

        chart.replaceChildren();
        dias.forEach((dia, indice) => {
          const total = totales[indice];
          const columna = document.createElement("div");
          columna.className = "mocca-chart-col";

          const contenedorBarra = document.createElement("div");
          contenedorBarra.className = "mocca-chart-bar-wrap";
          const barra = document.createElement("div");
          barra.className = "mocca-chart-bar";
          barra.style.height = maximo > 0
            ? `${Math.max((total / maximo) * 100, total > 0 ? 4 : 2)}%`
            : "3%";
          barra.title = `${dia.toLocaleDateString("es-SV", { weekday: "long", day: "numeric", month: "short" })}: ${this.formatearMoneda(total)}`;
          contenedorBarra.appendChild(barra);

          const etiqueta = document.createElement("span");
          etiqueta.className = "mocca-chart-label";
          etiqueta.textContent = dia.toLocaleDateString("es-SV", { weekday: "short" });

          columna.append(contenedorBarra, etiqueta);
          chart.appendChild(columna);
        });
        chart.setAttribute(
          "aria-label",
          `Ventas de los últimos 7 días: ${this.formatearMoneda(totalPeriodo)}`
        );
        if (totalSemana) totalSemana.textContent = this.formatearMoneda(totalPeriodo);
      }

      tbody.replaceChildren();
      pedidos.slice(0, 5).forEach((ped) => {
        const tr = document.createElement("tr");

        const tdId = document.createElement("td");
        const strongId = document.createElement("strong");
        strongId.textContent = ped.codigo;
        tdId.appendChild(strongId);

        const tdCliente = document.createElement("td");
        tdCliente.textContent = ped.cliente_nombre;

        const tdDetalle = document.createElement("td");
        tdDetalle.textContent = ped.detalle_resumen;

        const tdEntrega = document.createElement("td");
        tdEntrega.className = "small texto-suave";
        tdEntrega.textContent = ped.tipo_entrega;

        const tdTotal = document.createElement("td");
        tdTotal.className = "mocca-price fs-6";
        tdTotal.textContent = this.formatearMoneda(ped.total);

        const tdEstado = document.createElement("td");
        tdEstado.appendChild(this.crearBadgeEstadoPedido(ped.estado));

        tr.appendChild(tdId);
        tr.appendChild(tdCliente);
        tr.appendChild(tdDetalle);
        tr.appendChild(tdEntrega);
        tr.appendChild(tdTotal);
        tr.appendChild(tdEstado);
        tbody.appendChild(tr);
      });
    } catch {
      [kpiVentas, kpiPendientes, kpiAlertas].forEach((el) => {
        if (el) el.textContent = "—";
      });
      if (kpiDelta) {
        kpiDelta.textContent = "—";
        kpiDelta.className = "mocca-badge mocca-badge-neutro";
      }
      if (kpiPendientesDetalle) kpiPendientesDetalle.textContent = "—";
      if (chart) {
        chart.replaceChildren();
        const mensaje = document.createElement("p");
        mensaje.className = "text-center texto-suave small mb-0 w-100";
        mensaje.textContent = "No se pudieron cargar las ventas.";
        chart.appendChild(mensaje);
      }
      if (totalSemana) totalSemana.textContent = this.formatearMoneda(0);

      tbody.replaceChildren();
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = 6;
      td.className = "text-center texto-suave py-4";
      td.textContent = "No se pudieron cargar los datos recientes del Dashboard.";
      tr.appendChild(td);
      tbody.appendChild(tr);
    }
  },

   async inicializarAdminPedidos() {
    const tbody = document.getElementById("admin-pedidos-tbody");
    const inputBuscar = document.getElementById("pedidos-buscar");
    const selectEstado = document.getElementById("pedidos-filtro-estado");
    const selectFecha = document.getElementById("pedidos-filtro-fecha");
    if (!tbody) return;
    let pedidosLista = [];
    const pedidosCrudosPorId = new Map();

    const CODIGO_ESTADO = {
      Recibido: "recibido",
      "En preparación": "en_preparacion",
      Listo: "listo",
      Entregado: "entregado",
      Cancelado: "cancelado"
    };

    const inicioPeriodo = (periodo) => {
      const ahora = new Date();
      if (periodo === "hoy") {
        return new Date(ahora.getFullYear(), ahora.getMonth(), ahora.getDate());
      }
      if (periodo === "semana") {
        const inicio = new Date(ahora.getFullYear(), ahora.getMonth(), ahora.getDate());
        inicio.setDate(inicio.getDate() - 6);
        return inicio;
      }
      if (periodo === "mes") {
        return new Date(ahora.getFullYear(), ahora.getMonth(), 1);
      }
      return null;
    };

    const obtenerFiltrados = () => {
      const q = inputBuscar ? inputBuscar.value.trim().toLowerCase() : "";
      const est = selectEstado ? selectEstado.value : "Todos";
      const desde = inicioPeriodo(selectFecha ? selectFecha.value : "todos");

      return pedidosLista.filter((p) => {
        const coincideEstado = est === "Todos" || p.estado === est;
        const coincideTexto =
          p.codigo.toLowerCase().includes(q) ||
          p.cliente_nombre.toLowerCase().includes(q) ||
          p.cliente_telefono.toLowerCase().includes(q);
        const fecha = new Date(p.fecha);
        const coincidePeriodo =
          !desde || (!Number.isNaN(fecha.getTime()) && fecha >= desde);
        return coincideEstado && coincideTexto && coincidePeriodo;
      });
    };

    const renderizarTabla = () => {
      const filtrados = obtenerFiltrados();

      tbody.replaceChildren();
      if (filtrados.length === 0) {
        const tr = document.createElement("tr");
        const td = document.createElement("td");
        td.colSpan = 7;
        td.className = "text-center texto-suave py-4";
        td.textContent = "No hay pedidos que coincidan con los filtros seleccionados.";
        tr.appendChild(td);
        tbody.appendChild(tr);
        return;
      }

      filtrados.forEach((ped) => {
        const tr = document.createElement("tr");

        const tdId = document.createElement("td");
        const divId = document.createElement("div");
        divId.className = "fw-bold";
        divId.textContent = ped.codigo;
        const divFecha = document.createElement("div");
        divFecha.className = "small texto-suave";
        divFecha.textContent = this.formatearFechaSV(ped.fecha);
        tdId.appendChild(divId);
        tdId.appendChild(divFecha);

        const tdCli = document.createElement("td");
        const divNom = document.createElement("div");
        divNom.className = "fw-semibold";
        divNom.textContent = ped.cliente_nombre;
        const divTel = document.createElement("div");
        divTel.className = "small texto-suave";
        divTel.textContent = ped.cliente_telefono;
        tdCli.appendChild(divNom);
        tdCli.appendChild(divTel);

        const tdDet = document.createElement("td");
        const resumenDetalle = document.createElement("div");
        resumenDetalle.textContent = ped.detalle_resumen;
        const btnDetalle = document.createElement("button");
        btnDetalle.type = "button";
        btnDetalle.className = "btn btn-link btn-sm p-0 mt-1";
        btnDetalle.textContent = "Ver detalle";
        btnDetalle.addEventListener("click", () => {
          const crudo = pedidosCrudosPorId.get(ped.id);
          if (crudo) this.abrirDetallePedido(crudo);
        });
        tdDet.append(resumenDetalle, btnDetalle);

        const tdEnt = document.createElement("td");
        const divTipo = document.createElement("div");
        divTipo.className = "small";
        divTipo.textContent = ped.tipo_entrega;
        const divPago = document.createElement("div");
        divPago.className = "small texto-suave";
        divPago.textContent = `Pago: ${ped.metodo_pago}`;
        tdEnt.appendChild(divTipo);
        tdEnt.appendChild(divPago);

        const tdTot = document.createElement("td");
        tdTot.className = "mocca-price fs-6";
        tdTot.textContent = this.formatearMoneda(ped.total);

        const tdEst = document.createElement("td");
        tdEst.appendChild(this.crearBadgeEstadoPedido(ped.estado));

        const tdAcc = document.createElement("td");
        const selectCambiar = document.createElement("select");
        selectCambiar.className = "form-select form-select-sm";
        selectCambiar.setAttribute("aria-label", `Cambiar estado de pedido ${ped.codigo}`);
        ["Recibido", "En preparación", "Listo", "Entregado", "Cancelado"].forEach((opcion) => {
          const opt = document.createElement("option");
          opt.value = opcion;
          opt.textContent = opcion;
          if (ped.estado === opcion) opt.selected = true;
          selectCambiar.appendChild(opt);
        });

        const esFinal = ped.estado === "Entregado" || ped.estado === "Cancelado";
        selectCambiar.disabled = esFinal;
        if (esFinal) {
          selectCambiar.title = "Un pedido entregado o cancelado ya no cambia de estado.";
        }

        selectCambiar.addEventListener("change", async () => {
          const anterior = ped.estado;
          const nuevoCodigo = CODIGO_ESTADO[selectCambiar.value];
          selectCambiar.disabled = true;

          try {
            const actualizado = await apiFetch(`/pedidos/${ped.id}/estado`, {
              method: "PATCH",
              body: JSON.stringify({ estado: nuevoCodigo })
            });
            pedidosLista = pedidosLista.map((p) =>
              p.id === ped.id ? adaptarPedido(actualizado) : p
            );
            pedidosCrudosPorId.set(actualizado.id, actualizado);
            renderizarTabla();
            this.mostrarAviso(
              `${ped.codigo}: estado actualizado a "${ESTADOS_PEDIDO[nuevoCodigo] || selectCambiar.value}".`
            );
          } catch (error) {
            selectCambiar.value = anterior;
            selectCambiar.disabled = false;
            this.mostrarAviso(error.message || "No se pudo actualizar el estado.");
          }
        });

        tdAcc.appendChild(selectCambiar);

        tr.appendChild(tdId);
        tr.appendChild(tdCli);
        tr.appendChild(tdDet);
        tr.appendChild(tdEnt);
        tr.appendChild(tdTot);
        tr.appendChild(tdEst);
        tr.appendChild(tdAcc);
        tbody.appendChild(tr);
      });
    };

    const escaparCsv = (valor) => {
      let texto = String(valor ?? "");
      if (/^[=+\-@]/.test(texto)) texto = `'${texto}`;
      if (/[",\r\n]/.test(texto)) texto = `"${texto.replace(/"/g, '""')}"`;
      return texto;
    };

    const exportarCsv = () => {
      const pedidos = obtenerFiltrados();
      if (pedidos.length === 0) {
        this.mostrarAviso("No hay pedidos para exportar con los filtros actuales.");
        return;
      }

      const filas = [
        ["Codigo", "Fecha", "Cliente", "Telefono", "Entrega", "Pago", "Total (USD)", "Estado"],
        ...pedidos.map((p) => [
          p.codigo,
          this.formatearFechaSV(p.fecha),
          p.cliente_nombre,
          p.cliente_telefono,
          p.tipo_entrega,
          p.metodo_pago,
          Number(p.total).toFixed(2),
          p.estado
        ])
      ];
      const csv = filas
        .map((fila) => fila.map(escaparCsv).join(","))
        .join("\r\n");
      const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const enlace = document.createElement("a");
      enlace.href = url;
      const hoy = new Date();
      const marca = [
        hoy.getFullYear(),
        String(hoy.getMonth() + 1).padStart(2, "0"),
        String(hoy.getDate()).padStart(2, "0")
      ].join("-");
      enlace.download = `pedidos-cafe-mocca-${marca}.csv`;
      document.body.appendChild(enlace);
      enlace.click();
      enlace.remove();
      URL.revokeObjectURL(url);
      this.mostrarAviso(`Se exportaron ${pedidos.length} pedidos a CSV.`);
    };

    const btnExportar = document.getElementById("btn-exportar-pedidos");
    if (btnExportar) btnExportar.addEventListener("click", exportarCsv);

    try {
      const crudos = await this.cargarDatos("/pedidos");
      crudos.forEach((p) => pedidosCrudosPorId.set(p.id, p));
      pedidosLista = crudos.map(adaptarPedido);
      renderizarTabla();
      if (inputBuscar) inputBuscar.addEventListener("input", renderizarTabla);
      if (selectEstado) selectEstado.addEventListener("change", renderizarTabla);
      if (selectFecha) selectFecha.addEventListener("change", renderizarTabla);
    } catch (error) {
      tbody.replaceChildren();
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = 7;
      td.className = "text-center texto-suave py-4";
      const contenedor = document.createElement("div");
      contenedor.className = "d-flex flex-column align-items-center gap-2";
      const mensaje = document.createElement("span");
      mensaje.textContent = error.message || "No se pudieron cargar los pedidos.";
      const btnReintentar = document.createElement("button");
      btnReintentar.type = "button";
      btnReintentar.className = "btn btn-outline-secondary btn-sm";
      btnReintentar.textContent = "Reintentar";
      btnReintentar.addEventListener("click", () => this.inicializarAdminPedidos());
      contenedor.append(mensaje, btnReintentar);
      td.appendChild(contenedor);
      tr.appendChild(td);
      tbody.appendChild(tr);
    }
  },
  abrirDetallePedido(pedido) {
    const body = document.getElementById("pedido-detalle-body");
    const titulo = document.getElementById("modalDetallePedidoLabel");
    if (!body || !pedido) return;

    const codigo = `#MOC-${String(pedido.id).padStart(4, "0")}`;
    if (titulo) titulo.textContent = `Detalle del pedido ${codigo}`;
    body.replaceChildren();

    const agregarDato = (etiqueta, valor) => {
      if (valor === null || valor === undefined || valor === "") return;
      const p = document.createElement("p");
      p.className = "small mb-1";
      const strong = document.createElement("strong");
      strong.textContent = `${etiqueta}: `;
      p.append(strong, document.createTextNode(String(valor)));
      body.appendChild(p);
    };

    agregarDato("Cliente", pedido.contacto_nombre);
    agregarDato("Teléfono", pedido.contacto_telefono);
    agregarDato(
      "Entrega",
      pedido.tipo_entrega === "domicilio"
        ? `Domicilio — ${pedido.direccion_entrega || "sin dirección"}`
        : "Retiro en local"
    );
    agregarDato(
      "Fecha programada",
      pedido.fecha_entrega_programada
        ? this.formatearFechaSV(pedido.fecha_entrega_programada)
        : ""
    );
    agregarDato("Pago", pedido.metodo_pago?.nombre || "");
    agregarDato("Notas del pedido", pedido.notas || "");

    const separador = document.createElement("hr");
    separador.className = "my-2";
    body.appendChild(separador);

    const lista = document.createElement("div");
    lista.className = "vstack gap-2";

    (pedido.detalles || []).forEach((detalle) => {
      const card = document.createElement("div");
      card.className = "border rounded-3 p-2";

      const encabezado = document.createElement("div");
      encabezado.className = "d-flex justify-content-between align-items-start gap-2";
      const nombre = document.createElement("strong");
      nombre.textContent = `${detalle.producto?.nombre || `Producto #${detalle.producto_id}`} × ${detalle.cantidad}`;
      const subtotal = document.createElement("span");
      subtotal.className = "fw-semibold";
      subtotal.textContent = this.formatearMoneda(detalle.subtotal_linea);
      encabezado.append(nombre, subtotal);
      card.appendChild(encabezado);

      const precio = document.createElement("div");
      precio.className = "small texto-suave";
      precio.textContent =
        `Precio base: ${this.formatearMoneda(detalle.precio_aplicado)} · ` +
        `Recargo: ${this.formatearMoneda(detalle.recargo_personalizacion)}`;
      card.appendChild(precio);

      const pers = detalle.personalizacion;
      if (pers) {
        if (Array.isArray(pers.opciones) && pers.opciones.length > 0) {
          const ul = document.createElement("ul");
          ul.className = "small mb-1 ps-3";
          pers.opciones.forEach((item) => {
            const li = document.createElement("li");
            const nombreOpcion = item.opcion?.nombre || `Opción #${item.opcion_id}`;
            li.textContent = `${nombreOpcion} (+${this.formatearMoneda(item.recargo_aplicado)})`;
            ul.appendChild(li);
          });
          card.appendChild(ul);
        }
        if (pers.dedicatoria) {
          const p = document.createElement("p");
          p.className = "small mb-1";
          const strong = document.createElement("strong");
          strong.textContent = "Dedicatoria: ";
          p.append(strong, document.createTextNode(pers.dedicatoria));
          card.appendChild(p);
        }
        if (pers.notas) {
          const p = document.createElement("p");
          p.className = "small mb-0";
          const strong = document.createElement("strong");
          strong.textContent = "Notas de personalización: ";
          p.append(strong, document.createTextNode(pers.notas));
          card.appendChild(p);
        }
      }

      lista.appendChild(card);
    });

    body.appendChild(lista);

    const resumen = document.createElement("div");
    resumen.className = "d-flex justify-content-between border-top mt-3 pt-2 fw-bold";
    const etiquetaTotal = document.createElement("span");
    etiquetaTotal.textContent = "Total del pedido";
    const total = document.createElement("span");
    total.textContent = this.formatearMoneda(pedido.total);
    resumen.append(etiquetaTotal, total);
    body.appendChild(resumen);

    bootstrap.Modal.getOrCreateInstance(
      document.getElementById("modalDetallePedido")
    ).show();
  },

   async inicializarAdminCatalogo() {
    const tbody = document.getElementById("admin-catalogo-tbody");
    const form = document.getElementById("form-producto");
    const selectCategoria = document.getElementById("cat-categoria");
    const selectDisponibilidad = document.getElementById("cat-disponibilidad");
    const inputHoras = document.getElementById("cat-horas");
    const inputId = document.getElementById("cat-producto-id");
    const btnGuardar = document.getElementById("btn-guardar-producto");
    const btnCancelar = document.getElementById("btn-cancelar-edicion");
    const btnAgregarInsumo = document.getElementById("btn-agregar-linea-receta");
    const tbodyReceta = document.getElementById("receta-tbody");
    if (!tbody) return;

    let recetaProductoId = null;

    const renderReceta = (receta) => {
      const titulo = document.getElementById("receta-titulo");
      const subtitulo = document.getElementById("receta-subtitulo");
      const inputCosto = document.getElementById("readonly-costo");
      const inputPrecio = document.getElementById("readonly-precio");
      const inputMargen = document.getElementById("readonly-margen");

      tbodyReceta.replaceChildren();

      if (!receta || !receta.insumos || receta.insumos.length === 0) {
        const tr = document.createElement("tr");
        const td = document.createElement("td");
        td.colSpan = 5;
        td.className = "text-center py-3 texto-suave";
        td.textContent = receta
          ? "La receta aún no tiene insumos. Agrega el primero."
          : "Selecciona un producto para ver su receta.";
        tr.appendChild(td);
        tbodyReceta.appendChild(tr);
      } else {
        receta.insumos.forEach((linea) => {
          const tr = document.createElement("tr");

          const tdInsumo = document.createElement("td");
          tdInsumo.textContent = linea.insumo
            ? linea.insumo.nombre
            : `Insumo #${linea.insumo_id}`;

          const tdCantidad = document.createElement("td");
          tdCantidad.textContent = String(Number(linea.cantidad));

          const tdUnidad = document.createElement("td");
          tdUnidad.textContent = linea.unidad ? linea.unidad.codigo : "—";

          const factorReceta = Number(linea.unidad?.factor_a_base || 1);
          const factorInsumo = Number(linea.insumo?.unidad?.factor_a_base || 1);
          const costoInsumo = Number(linea.insumo?.costo_promedio || 0);
          const costoLinea =
            factorInsumo > 0
              ? (Number(linea.cantidad) * factorReceta / factorInsumo) * costoInsumo
              : 0;
          const tdCosto = document.createElement("td");
          tdCosto.className = "fw-semibold";
          tdCosto.textContent = this.formatearMoneda(costoLinea);

          const tdAcciones = document.createElement("td");
          const btnQuitar = document.createElement("button");
          btnQuitar.type = "button";
          btnQuitar.className = "btn btn-sm btn-outline-danger";
          btnQuitar.textContent = "Quitar";
          btnQuitar.addEventListener("click", async () => {
            btnQuitar.disabled = true;
            try {
              const actualizada = await apiFetch(
                `/recetas/${receta.producto_id}/insumos/${linea.insumo_id}`,
                { method: "DELETE" }
              );
              renderReceta(actualizada);
              this.mostrarAviso("Insumo quitado de la receta.");
            } catch (error) {
              this.mostrarAviso(error.message || "No se pudo quitar el insumo.");
              btnQuitar.disabled = false;
            }
          });
          tdAcciones.appendChild(btnQuitar);

          tr.append(tdInsumo, tdCantidad, tdUnidad, tdCosto, tdAcciones);
          tbodyReceta.appendChild(tr);
        });
      }

      if (titulo) {
        titulo.textContent = receta
          ? `Ficha Técnica de Receta: ${receta.producto_nombre}`
          : "Ficha Técnica de Receta";
      }
      if (subtitulo) {
        subtitulo.textContent = receta
          ? `${receta.nombre} · rinde ${Number(receta.rinde_cantidad)} unidad(es).`
          : "Selecciona un producto del catálogo para editar su receta.";
      }

      const costoUnitario =
        receta && receta.costo_unitario !== null && receta.costo_unitario !== undefined
          ? Number(receta.costo_unitario)
          : null;
      const precio = receta ? Number(receta.precio_base) : null;

      if (inputCosto) {
        inputCosto.value =
          costoUnitario === null ? "—" : this.formatearMoneda(costoUnitario);
      }
      if (inputPrecio) {
        inputPrecio.value = precio === null ? "—" : this.formatearMoneda(precio);
      }
      if (inputMargen) {
        if (costoUnitario !== null && precio !== null && precio > 0) {
          inputMargen.value = `${(((precio - costoUnitario) / precio) * 100).toFixed(2)} %`;
        } else {
          inputMargen.value = "—";
        }
      }
      if (btnAgregarInsumo) btnAgregarInsumo.disabled = !receta;
    };

    const refrescarReceta = async (prod) => {
      recetaProductoId = prod ? prod.id : null;
      if (!prod) {
        renderReceta(null);
        return;
      }
      try {
        const receta = await apiFetch(`/recetas/${prod.id}`);
        renderReceta(receta);
      } catch (error) {
        if (error.status === 404) {
          renderReceta({
            producto_id: prod.id,
            producto_nombre: prod.nombre,
            nombre: "Sin receta",
            rinde_cantidad: 1,
            precio_base: prod.precio_base,
            insumos: [],
            costo_unitario: null
          });
        } else {
          this.mostrarAviso(error.message || "No se pudo cargar la receta.");
          renderReceta(null);
        }
      }
    };

    const llenarInsumosReceta = async () => {
      const selectIns = document.getElementById("receta-insumo-select");
      if (!selectIns) return;
      try {
        const insumos = await apiFetch("/insumos");
        selectIns.replaceChildren();
        const placeholder = document.createElement("option");
        placeholder.value = "";
        placeholder.textContent =
          insumos && insumos.length > 0
            ? "Selecciona un insumo..."
            : "No hay insumos registrados";
        selectIns.appendChild(placeholder);

        (insumos || []).forEach((insumo) => {
          const opcion = document.createElement("option");
          opcion.value = String(insumo.id);
          const unidad = insumo.unidad?.codigo || "";
          opcion.textContent = `${insumo.nombre} (${Number(insumo.stock_actual).toFixed(2)} ${unidad})`;
          opcion.dataset.unidadId = String(insumo.unidad?.id || "");
          opcion.dataset.unidad = unidad;
          opcion.dataset.costo = String(insumo.costo_promedio || 0);
          selectIns.appendChild(opcion);
        });
      } catch (error) {
        this.mostrarAviso(error.message || "No se pudieron cargar los insumos.");
      }
    };

    const llenarCategorias = async () => {
      const categorias = await this.cargarCategorias();
      selectCategoria.replaceChildren();
      const placeholder = document.createElement("option");
      placeholder.value = "";
      placeholder.textContent = "Selecciona una categoría";
      selectCategoria.appendChild(placeholder);
      categorias.forEach((cat) => {
        const opcion = document.createElement("option");
        opcion.value = String(cat.id);
        opcion.textContent = cat.nombre;
        selectCategoria.appendChild(opcion);
      });
    };

    const renderTabla = (productos) => {
      tbody.replaceChildren();

      if (productos.length === 0) {
        const trVacio = document.createElement("tr");
        const tdVacio = document.createElement("td");
        tdVacio.colSpan = 7;
        tdVacio.className = "text-center py-4 texto-suave";
        tdVacio.textContent = "No hay productos activos.";
        trVacio.appendChild(tdVacio);
        tbody.appendChild(trVacio);
        return;
      }

      productos.forEach((prod) => {
        const tr = document.createElement("tr");

        const tdId = document.createElement("td");
        tdId.className = "fw-bold";
        tdId.textContent = `#CAT-00${prod.id}`;

        const tdProd = document.createElement("td");
        const divNom = document.createElement("div");
        divNom.className = "fw-semibold";
        divNom.textContent = prod.nombre;
        const divAlerg = document.createElement("div");
        divAlerg.className = "small texto-suave";
        divAlerg.textContent = `Alérgenos: ${prod.alergenos || "Ninguno"}`;
        tdProd.appendChild(divNom);
        tdProd.appendChild(divAlerg);

        const tdCat = document.createElement("td");
        tdCat.textContent = prod.categoria;

        const tdModalidad = document.createElement("td");
        const badgeMod = document.createElement("span");
        if (prod.es_personalizable) {
          badgeMod.className = "mocca-badge mocca-badge-cereza";
          badgeMod.textContent = `Personalizable (${prod.horas_anticipacion}h)`;
        } else {
          badgeMod.className = "mocca-badge mocca-badge-ok";
          badgeMod.textContent = "Disponible hoy";
        }
        tdModalidad.appendChild(badgeMod);

        const tdPrecio = document.createElement("td");
        tdPrecio.className = "mocca-price fs-6";
        tdPrecio.textContent = this.formatearMoneda(prod.precio_base);

        const tdEstado = document.createElement("td");
        const badgeVis = document.createElement("span");
        badgeVis.className = prod.activo ? "mocca-badge mocca-badge-ok" : "mocca-badge mocca-badge-neutro";
        badgeVis.textContent = prod.activo ? "Público" : "Oculto";
        tdEstado.appendChild(badgeVis);

        const tdAcciones = document.createElement("td");
        const btnEditar = document.createElement("button");
        btnEditar.type = "button";
        btnEditar.className = "btn btn-sm btn-outline-secondary";
        btnEditar.textContent = "Editar";
        btnEditar.addEventListener("click", () => cargarEnFormulario(prod));
        tdAcciones.appendChild(btnEditar);

        const btnEliminar = document.createElement("button");
        btnEliminar.type = "button";
        btnEliminar.className = "btn btn-sm btn-outline-danger ms-1";
        btnEliminar.textContent = "Eliminar";
        btnEliminar.addEventListener("click", async () => {
          if (!window.confirm(`¿Ocultar "${prod.nombre}" del catálogo?`)) return;
          btnEliminar.disabled = true;
          try {
            await apiFetch(`/productos/${prod.id}`, { method: "DELETE" });
            this.mostrarAviso("Producto oculto del catálogo.");
            if (String(inputId.value) === String(prod.id)) {
              limpiarFormulario();
            }
            renderTabla(await this.cargarProductos());
          } catch (error) {
            this.mostrarAviso(error.message || "No se pudo eliminar el producto.");
            btnEliminar.disabled = false;
          }
        });
        tdAcciones.appendChild(btnEliminar);

        tr.appendChild(tdId);
        tr.appendChild(tdProd);
        tr.appendChild(tdCat);
        tr.appendChild(tdModalidad);
        tr.appendChild(tdPrecio);
        tr.appendChild(tdEstado);
        tr.appendChild(tdAcciones);
        tbody.appendChild(tr);
      });
    };

    const cargarEnFormulario = async (prod) => {
      inputId.value = String(prod.id);
      document.getElementById("cat-nombre").value = prod.nombre;
      document.getElementById("cat-descripcion").value = prod.descripcion || "";
      selectCategoria.value = String(prod.categoria_id);
      document.getElementById("cat-precio").value = Number(prod.precio_base).toFixed(2);
      selectDisponibilidad.value = prod.disponibilidad === "bajo_pedido" ? "bajo_pedido" : "inmediata";
      selectDisponibilidad.dispatchEvent(new Event("change"));
      inputHoras.value = String(prod.horas_anticipacion || (prod.disponibilidad === "bajo_pedido" ? 24 : 0));
      document.getElementById("cat-imagen").value = prod.imagen_url || "";
      document.getElementById("cat-alergenos").value = prod.alergenos || "";
      document.getElementById("cat-switch-personalizable").checked = prod.es_personalizable;
      btnGuardar.innerHTML = '<i class="bi bi-floppy me-2" aria-hidden="true"></i>Actualizar Producto';
      btnCancelar.classList.remove("d-none");
      document.getElementById("form-prod-titulo").textContent = `Editar producto #${prod.id}`;
      await refrescarReceta(prod);
      form.scrollIntoView({ behavior: "smooth", block: "start" });
    };

    const limpiarFormulario = () => {
      form.reset();
      inputId.value = "";
      selectDisponibilidad.value = "inmediata";
      selectDisponibilidad.dispatchEvent(new Event("change"));
      inputHoras.value = "0";
      btnGuardar.innerHTML = '<i class="bi bi-floppy me-2" aria-hidden="true"></i>Guardar Producto';
      btnCancelar.classList.add("d-none");
      document.getElementById("form-prod-titulo").textContent = "Configurar Producto del Menú";
      recetaProductoId = null;
      renderReceta(null);
    };

    if (selectDisponibilidad && inputHoras) {
      selectDisponibilidad.addEventListener("change", () => {
        const bajoPedido = selectDisponibilidad.value === "bajo_pedido";
        inputHoras.disabled = !bajoPedido;
        if (!bajoPedido) {
          inputHoras.value = "0";
        } else if (Number(inputHoras.value) <= 0) {
          inputHoras.value = "24";
        }
      });
    }

    if (form) {
      form.addEventListener("submit", async (e) => {
        e.preventDefault();

        const id = inputId.value;
        const payload = {
          nombre: document.getElementById("cat-nombre").value.trim(),
          categoria_id: Number(selectCategoria.value),
          descripcion: document.getElementById("cat-descripcion").value.trim() || null,
          precio_base: document.getElementById("cat-precio").value,
          imagen_url: document.getElementById("cat-imagen").value.trim() || null,
          es_personalizable: document.getElementById("cat-switch-personalizable").checked,
          disponibilidad: selectDisponibilidad.value,
          horas_anticipacion: Number(inputHoras.value) || 0,
          alergenos: document.getElementById("cat-alergenos").value.trim() || null
        };

        if (payload.nombre.length < 2 || !payload.categoria_id || !payload.precio_base) {
          this.mostrarAviso("Completa nombre, categoría y precio válido.");
          return;
        }
        if (payload.disponibilidad === "bajo_pedido" && payload.horas_anticipacion <= 0) {
          this.mostrarAviso("Indica horas de anticipación mayores a 0.");
          return;
        }

        btnGuardar.disabled = true;
        try {
          if (id) {
            await apiFetch(`/productos/${id}`, { method: "PUT", body: JSON.stringify(payload) });
            this.mostrarAviso("Producto actualizado.");
          } else {
            await apiFetch("/productos/", { method: "POST", body: JSON.stringify(payload) });
            this.mostrarAviso("Producto creado.");
          }
          limpiarFormulario();
          const productos = await this.cargarProductos();
          renderTabla(productos);
        } catch (error) {
          this.mostrarAviso(error.message || "No se pudo guardar el producto.");
        } finally {
          btnGuardar.disabled = false;
        }
      });

      if (btnCancelar) btnCancelar.addEventListener("click", limpiarFormulario);
    }

    await llenarInsumosReceta();

    try {
      await llenarCategorias();
      const productos = await this.cargarProductos();
      renderTabla(productos);
    } catch {
      this.mostrarAviso("No se pudo cargar el catálogo.");
    }

    if (btnAgregarInsumo && tbodyReceta) {
      btnAgregarInsumo.disabled = true;
      btnAgregarInsumo.addEventListener("click", async () => {
        if (!recetaProductoId) {
          this.mostrarAviso("Selecciona un producto para editar su receta.");
          return;
        }
        const selectIns = document.getElementById("receta-insumo-select");
        const inputCant = document.getElementById("receta-insumo-cant");
        if (!selectIns || !inputCant) return;

        const opcion = selectIns.selectedOptions[0];
        const insumoId = Number(selectIns.value);
        const unidadId = Number(opcion?.dataset.unidadId || 0);
        const cantidad = Number.parseFloat(inputCant.value);

        if (!insumoId || !unidadId || !(cantidad > 0)) {
          this.mostrarAviso("Selecciona insumo, unidad y una cantidad válida.");
          return;
        }

        btnAgregarInsumo.disabled = true;
        try {
          const receta = await apiFetch(`/recetas/${recetaProductoId}/insumos`, {
            method: "POST",
            body: JSON.stringify({
              insumo_id: insumoId,
              cantidad,
              unidad_medida_id: unidadId
            })
          });
          renderReceta(receta);
          this.mostrarAviso("Insumo guardado en la receta.");
        } catch (error) {
          this.mostrarAviso(error.message || "No se pudo guardar el insumo.");
        } finally {
          btnAgregarInsumo.disabled = !recetaProductoId;
        }
      });
    }
  },

  async inicializarAdminSugerencias() {
    const grid = document.getElementById("sugerencias-grid");
    if (!grid) return;

    const boton = document.getElementById("btn-generar-sugerencias");
    const etiquetaBoton = document.getElementById("btn-generar-label");
    const filtroEstado = document.getElementById("filtro-estado");
    const filtroCategoria = document.getElementById("filtro-categoria");
    const filtroBusqueda = document.getElementById("filtro-busqueda");
    const alerta = document.getElementById("sugerencias-alerta");

    this._sugerencias = [];
    this._contenidoActual = null;

    const mostrarAlerta = (mensaje) => {
      if (!alerta) return;
      alerta.replaceChildren();
      if (!mensaje) {
        alerta.classList.add("d-none");
        return;
      }
      const texto = document.createElement("span");
      texto.textContent = mensaje;
      const reintentar = document.createElement("button");
      reintentar.type = "button";
      reintentar.className = "btn btn-sm btn-outline-dark ms-2";
      reintentar.textContent = "Reintentar";
      reintentar.addEventListener("click", () => cargar());
      alerta.append(texto, reintentar);
      alerta.classList.remove("d-none");
    };

    try {
      const categorias = await this.cargarDatos("/categorias", "data/categorias.json");
      (categorias || []).forEach((categoria) => {
        const opcion = document.createElement("option");
        opcion.value = String(categoria.id);
        opcion.textContent = categoria.nombre;
        filtroCategoria.appendChild(opcion);
      });
    } catch {
      /* El filtro por categoría es opcional */
    }

    const cargar = async () => {
      const cargando = document.getElementById("sugerencias-cargando");
      const vacio = document.getElementById("sugerencias-vacio");
      if (cargando) cargando.classList.remove("d-none");
      if (vacio) vacio.classList.add("d-none");
      grid.replaceChildren();
      mostrarAlerta("");

      try {
        let url = `/sugerencias?estado=${encodeURIComponent(filtroEstado.value)}&limite=200`;
        if (filtroCategoria.value) {
          url += `&categoria_id=${encodeURIComponent(filtroCategoria.value)}`;
        }
        const datos = await apiFetch(url);
        this._sugerencias = Array.isArray(datos) ? datos : [];
        this.renderizarSugerencias();
      } catch (error) {
        this._sugerencias = [];
        mostrarAlerta(error.message || "No se pudieron cargar las sugerencias.");
        this.renderizarSugerencias();
      } finally {
        if (cargando) cargando.classList.add("d-none");
      }
    };

    this._recargarSugerencias = cargar;

    boton.addEventListener("click", async () => {
      boton.disabled = true;
      if (etiquetaBoton) etiquetaBoton.textContent = "Generando...";
      try {
        const resumen = await apiFetch("/sugerencias/generar", { method: "POST" });
        const omitidas = resumen.omitidas_sin_historial + resumen.omitidas_sin_datos;
        showToast(`Se generaron ${resumen.creadas} sugerencias (${omitidas} omitidas).`, "success");
        await cargar();
      } catch (error) {
        showToast(error.message || "No se pudieron generar las sugerencias.", "danger");
      } finally {
        boton.disabled = false;
        if (etiquetaBoton) etiquetaBoton.textContent = "Generar ahora";
      }
    });

    filtroEstado.addEventListener("change", cargar);
    filtroCategoria.addEventListener("change", cargar);
    if (filtroBusqueda) {
      filtroBusqueda.addEventListener("input", () => this.renderizarSugerencias());
    }

    document.getElementById("btn-copiar-texto")?.addEventListener("click", () => {
      if (this._contenidoActual) this.copiarAlPortapapeles(this._contenidoActual.copy);
    });
    document.getElementById("btn-copiar-hashtags")?.addEventListener("click", () => {
      if (this._contenidoActual) this.copiarAlPortapapeles(this._contenidoActual.hashtags.join(" "));
    });
    document.getElementById("btn-descargar-imagen")?.addEventListener("click", () => {
      this.descargarImagenSugerencia();
    });

    await cargar();
  },

  renderizarSugerencias() {
    const grid = document.getElementById("sugerencias-grid");
    const vacio = document.getElementById("sugerencias-vacio");
    const etiqueta = document.getElementById("sugerencias-ultima");
    if (!grid) return;

    grid.replaceChildren();
    const busqueda = (document.getElementById("filtro-busqueda")?.value || "")
      .trim()
      .toLowerCase();
    const lista = (this._sugerencias || []).filter(
      (s) => !busqueda || s.producto_nombre.toLowerCase().includes(busqueda)
    );

    if (etiqueta) {
      if (lista.length > 0) {
        const ultima = lista.reduce((max, s) => {
          const fecha = new Date(s.fecha_calculo);
          return !max || fecha > max ? fecha : max;
        }, null);
        etiqueta.textContent = `Última generación: ${this.formatearFechaSV(
          ultima.toISOString()
        )} · ${lista.length} sugerencia(s).`;
      } else {
        etiqueta.textContent = "Sin sugerencias para los filtros actuales.";
      }
    }

    if (lista.length === 0) {
      if (vacio) vacio.classList.remove("d-none");
      return;
    }
    if (vacio) vacio.classList.add("d-none");

    lista.forEach((s) => grid.appendChild(this.crearTarjetaSugerencia(s)));
  },

  crearTarjetaSugerencia(s) {
    const col = document.createElement("div");
    col.className = "col-12 col-md-6 col-xl-4";

    const card = document.createElement("div");
    card.className =
      "mocca-card p-3 shadow-sm h-100 d-flex flex-column justify-content-between";

    const cuerpo = document.createElement("div");

    const encabezado = document.createElement("div");
    encabezado.className =
      "d-flex justify-content-between align-items-center gap-2 mb-2";
    const categoria = document.createElement("span");
    categoria.className = "badge bg-light text-dark border";
    categoria.textContent = s.categoria_nombre;
    const estado = document.createElement("span");
    estado.className = `badge ${
      s.estado === "aceptada"
        ? "text-bg-success"
        : s.estado === "descartada"
        ? "text-bg-secondary"
        : "text-bg-warning"
    }`;
    estado.textContent = s.estado;
    encabezado.appendChild(categoria);
    encabezado.appendChild(estado);

    const titulo = document.createElement("h2");
    titulo.className = "font-title fw-bold fs-6 mb-2 mocca-u-b0166e";
    titulo.textContent = s.producto_nombre;

    const cifras = document.createElement("div");
    cifras.className = "bg-light p-2 rounded border mb-3 small";
    const filas = [
      ["Stock actual", `${s.stock_disponible} u.`],
      [
        "Demanda esperada",
        s.demanda_esperada !== null && s.demanda_esperada !== undefined
          ? `${Number(s.demanda_esperada).toFixed(2)} u/día`
          : "—"
      ],
      [
        "Índice de demanda",
        s.indice_demanda !== null && s.indice_demanda !== undefined
          ? `${Number(s.indice_demanda).toFixed(2)}×`
          : "—"
      ],
      [
        "Costo de referencia",
        s.costo_unitario_ref !== null && s.costo_unitario_ref !== undefined
          ? this.formatearMoneda(s.costo_unitario_ref)
          : "Sin costo"
      ],
      ["Precio base", this.formatearMoneda(s.precio_base)],
      [
        "Precio sugerido",
        s.precio_sugerido !== null && s.precio_sugerido !== undefined
          ? this.formatearMoneda(s.precio_sugerido)
          : "—"
      ]
    ];

    let margenSugerido = null;
    if (
      s.precio_sugerido !== null &&
      s.precio_sugerido !== undefined &&
      s.costo_unitario_ref !== null &&
      s.costo_unitario_ref !== undefined &&
      Number(s.precio_sugerido) > 0
    ) {
      margenSugerido =
        ((Number(s.precio_sugerido) - Number(s.costo_unitario_ref)) /
          Number(s.precio_sugerido)) *
        100;
      filas.push(["Margen", `${margenSugerido.toFixed(1)} %`]);
    }

    filas.forEach(([etiqueta, valor]) => {
      const fila = document.createElement("div");
      fila.className = "d-flex justify-content-between gap-2";
      const izquierda = document.createElement("span");
      izquierda.className = "text-muted";
      izquierda.textContent = etiqueta;
      const derecha = document.createElement("span");
      derecha.className = "fw-semibold";
      derecha.textContent = valor;
      fila.appendChild(izquierda);
      fila.appendChild(derecha);
      cifras.appendChild(fila);
    });

    const produccion = document.createElement("p");
    produccion.className = "small mb-2";
    produccion.textContent =
      s.cantidad_sugerida !== null && s.cantidad_sugerida > 0
        ? `Producir ${s.cantidad_sugerida} unidad(es) adicional(es).`
        : "Stock suficiente para la demanda esperada.";

    const motivos = [];
    const indice = s.indice_demanda !== null && s.indice_demanda !== undefined
      ? Number(s.indice_demanda)
      : null;
    const demanda = s.demanda_esperada !== null && s.demanda_esperada !== undefined
      ? Number(s.demanda_esperada)
      : null;
    const stock = Number(s.stock_disponible) || 0;

    if (indice !== null && indice > 1.05) {
      motivos.push("la demanda supera el promedio");
    } else if (indice !== null && indice < 0.95) {
      motivos.push("la demanda está por debajo del promedio");
    }
    if (demanda !== null && stock < demanda) {
      motivos.push("el stock no cubre la demanda diaria");
    }
    if (margenSugerido !== null && margenSugerido < 20) {
      motivos.push("el margen sugerido es ajustado");
    }
    if (motivos.length === 0) {
      motivos.push("los indicadores están dentro de lo esperado");
    }

    const porque = document.createElement("p");
    porque.className = "small fst-italic text-muted mb-2";
    porque.textContent = `Por qué: ${motivos.join("; ")}.`;

    cuerpo.appendChild(encabezado);
    cuerpo.appendChild(titulo);
    cuerpo.appendChild(cifras);
    cuerpo.appendChild(produccion);
    cuerpo.appendChild(porque);

    const acciones = document.createElement("div");
    acciones.className = "d-flex gap-2 border-top pt-2 flex-wrap";

    if (s.estado === "pendiente") {
      const aceptar = document.createElement("button");
      aceptar.type = "button";
      aceptar.className = "btn btn-mocca-primary btn-sm flex-grow-1 py-1";
      aceptar.textContent = "Aceptar";
      aceptar.addEventListener("click", () =>
        this.cambiarEstadoSugerencia(s.id, "aceptada", aceptar)
      );

      const descartar = document.createElement("button");
      descartar.type = "button";
      descartar.className = "btn btn-outline-danger btn-sm flex-grow-1 py-1";
      descartar.textContent = "Descartar";
      descartar.addEventListener("click", () =>
        this.cambiarEstadoSugerencia(s.id, "descartada", descartar)
      );

      acciones.appendChild(aceptar);
      acciones.appendChild(descartar);
    }

    const contenido = document.createElement("button");
    contenido.type = "button";
    contenido.className = "btn btn-outline-secondary btn-sm flex-grow-1 py-1";
    contenido.textContent = "Contenido";
    contenido.addEventListener("click", () => this.abrirContenidoSugerencia(s.id));
    acciones.appendChild(contenido);

    card.appendChild(cuerpo);
    card.appendChild(acciones);
    col.appendChild(card);
    return col;
  },

  async cambiarEstadoSugerencia(id, estado, boton) {
    boton.disabled = true;
    try {
      await apiFetch(`/sugerencias/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ estado })
      });
      showToast(
        estado === "aceptada" ? "Sugerencia aceptada." : "Sugerencia descartada.",
        "success"
      );
      if (this._recargarSugerencias) await this._recargarSugerencias();
    } catch (error) {
      showToast(error.message || "No se pudo actualizar la sugerencia.", "danger");
      boton.disabled = false;
    }
  },

  async abrirContenidoSugerencia(id) {
    try {
      const c = await apiFetch(`/sugerencias/${id}/contenido`);
      this._contenidoActual = c;

      document.getElementById("modalContenidoLabel").textContent = c.titulo;
      document.getElementById("contenido-titulo").textContent = c.titulo;
      const detalles = [
        c.precio_texto,
        c.cantidad_texto,
        c.mejor_dia ? `Mejor día: ${c.mejor_dia}` : null
      ].filter(Boolean);
      document.getElementById("contenido-precio").textContent = detalles.join(" · ");
      document.getElementById("contenido-texto").value = c.copy;
      document.getElementById("contenido-hashtags").value = c.hashtags.join(" ");

      const imagen = document.getElementById("contenido-imagen");
      if (c.imagen_url) {
        imagen.src = this.resolverRuta(c.imagen_url);
        imagen.alt = c.titulo;
        imagen.classList.remove("d-none");
      } else {
        imagen.classList.add("d-none");
        imagen.removeAttribute("src");
        imagen.alt = "";
      }

      const whatsapp = document.getElementById("btn-abrir-whatsapp");
      const aviso = document.getElementById("contenido-whatsapp-aviso");
      const descargar = document.getElementById("btn-descargar-imagen");
      if (c.whatsapp_url) {
        whatsapp.href = c.whatsapp_url;
        whatsapp.classList.remove("disabled");
        whatsapp.removeAttribute("aria-disabled");
        aviso.classList.add("d-none");
      } else {
        whatsapp.href = "#";
        whatsapp.classList.add("disabled");
        whatsapp.setAttribute("aria-disabled", "true");
        aviso.classList.remove("d-none");
      }
      descargar.disabled = !c.imagen_url;

      const modal = document.getElementById("modalContenido");
      if (window.bootstrap && window.bootstrap.Modal) {
        window.bootstrap.Modal.getOrCreateInstance(modal).show();
      }
    } catch (error) {
      showToast(error.message || "No se pudo cargar el contenido.", "danger");
    }
  },

  async copiarAlPortapapeles(texto) {
    try {
      await navigator.clipboard.writeText(texto);
      showToast("Copiado al portapapeles.", "success");
    } catch {
      const area = document.createElement("textarea");
      area.value = texto;
      area.style.position = "fixed";
      area.style.opacity = "0";
      document.body.appendChild(area);
      area.select();
      document.execCommand("copy");
      area.remove();
      showToast("Copiado al portapapeles.", "success");
    }
  },

  descargarImagenSugerencia() {
    const contenido = this._contenidoActual;
    if (!contenido || !contenido.imagen_url) return;
    const url = this.resolverRuta(contenido.imagen_url);
    const enlace = document.createElement("a");
    enlace.href = url;
    enlace.download = url.split("/").pop() || "producto.webp";
    enlace.target = "_blank";
    enlace.rel = "noopener";
    document.body.appendChild(enlace);
    enlace.click();
    enlace.remove();
  },
};
document.addEventListener("DOMContentLoaded", () => {
  MoccaUI.actualizarBadgeCarrito();
  MoccaUI.cargarHorariosFooter();
  MoccaUI.inicializarHome();
  MoccaUI.inicializarCatalogo();
  MoccaUI.inicializarDetalleProducto();
  MoccaUI.inicializarPersonalizar();
  MoccaUI.inicializarAdminDashboard();
  MoccaUI.inicializarAdminPedidos();
  MoccaUI.inicializarAdminCatalogo();
  MoccaUI.inicializarAdminSugerencias();
});

/**
 * Convierte una fecha en formato UTC a fecha/hora local legible
 */
function formatDate(utcDateString) {
    if (!utcDateString) return '';
    const date = new Date(utcDateString);
    return date.toLocaleString();
}

/**
 * Muestra una alerta visual tipo Toast en la interfaz sin innerHTML (seguro contra XSS)
 */
function showToast(message, type = 'success') {
    let container = document.getElementById('toast-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toast-container';
        container.className = 'toast-container position-fixed bottom-0 end-0 p-3';
        container.style.zIndex = '1080';
        document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = `toast align-items-center text-white bg-${type === 'success' ? 'success' : 'danger'} border-0 mb-2 shadow`;
    toast.setAttribute('role', 'alert');
    toast.setAttribute('aria-live', 'assertive');
    toast.setAttribute('aria-atomic', 'true');
    
    const flexContainer = document.createElement('div');
    flexContainer.className = 'd-flex';

    const body = document.createElement('div');
    body.className = 'toast-body';
    body.textContent = message; // Uso estricto de textContent para seguridad

    const closeBtn = document.createElement('button');
    closeBtn.type = 'button';
    closeBtn.className = 'btn-close btn-close-white me-2 m-auto';
    closeBtn.setAttribute('data-bs-dismiss', 'toast');
    closeBtn.setAttribute('aria-label', 'Close');

    flexContainer.appendChild(body);
    flexContainer.appendChild(closeBtn);
    toast.appendChild(flexContainer);
    container.appendChild(toast);
    
    if (window.bootstrap && window.bootstrap.Toast) {
        const bsToast = new window.bootstrap.Toast(toast, { delay: 3500 });
        bsToast.show();
        toast.addEventListener('hidden.bs.toast', () => toast.remove());
    } else {
        setTimeout(() => toast.remove(), 3500);
    }
}
