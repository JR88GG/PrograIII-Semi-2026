// js/api.js
const SESSION_TOKEN_KEY = 'token';
const SESSION_USER_KEY = 'user';

function limpiarSesion() {
    sessionStorage.removeItem(SESSION_TOKEN_KEY);
    sessionStorage.removeItem(SESSION_USER_KEY);
}

function redirigirLogin() {
    if (window.location.pathname.endsWith('login.html')) return;
    window.location.replace(RUTA_LOGIN);
}

function formatearDetalle(detail) {
    if (Array.isArray(detail)) {
        return detail.map((d) => d.msg || JSON.stringify(d)).join(' · ');
    }
    return detail || '';
}

async function apiFetch(endpoint, options = {}) {
    const headers = { ...(options.headers || {}) };
    if (options.body && !headers['Content-Type']) {
        headers['Content-Type'] = 'application/json';
    }

    const token = sessionStorage.getItem(SESSION_TOKEN_KEY);
    if (token) headers['Authorization'] = `Bearer ${token}`;

    const response = await fetch(`${API_BASE_URL}${endpoint}`, { ...options, headers });

    if (response.status === 401) {
        limpiarSesion();
        redirigirLogin();
        const error = new Error('Tu sesión expiró. Vuelve a iniciar sesión.');
        error.status = 401;
        throw error;
    }

    if (response.status === 204) return null;

    if (!response.ok) {
        const cuerpo = await response.json().catch(() => ({}));
        let mensaje = formatearDetalle(cuerpo.detail);
        if (response.status === 403) mensaje = mensaje || 'No tienes permisos para esta acción.';
        if (response.status === 429) mensaje = 'Demasiadas solicitudes. Espera un minuto.';
        const error = new Error(mensaje || `Error HTTP ${response.status}`);
        error.status = response.status;
        throw error;
    }

    return await response.json();
}