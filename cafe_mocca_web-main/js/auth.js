// js/auth.js
const TOKEN_KEY = 'token';
const USER_KEY = 'user';

export async function loginUser(email, password) {
    const formData = new URLSearchParams();
    formData.append('username', email);
    formData.append('password', password);

    const response = await fetch(`${API_BASE_URL}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: formData
    });

    if (!response.ok) {
        const err = await response.json().catch(() => ({}));
        const error = new Error(
            response.status === 429
                ? 'Demasiados intentos. Espera un minuto.'
                : (err.detail || 'Correo o contraseña incorrectos')
        );
        error.status = response.status;
        throw error;
    }

    const data = await response.json();
    sessionStorage.setItem(TOKEN_KEY, data.access_token);

    const usuario = await apiFetch('/auth/me');
    sessionStorage.setItem(USER_KEY, JSON.stringify(usuario));
    if (typeof Carrito !== "undefined") {
        Carrito.limpiarSiCambiaDueno(usuario.id);
    }
    return usuario;
}

export async function registerUser({ nombre, email, password }) {
    return await apiFetch('/auth/registro', {
        method: 'POST',
        body: JSON.stringify({ nombre, email, password })
    });
}

export function logoutUser() {
    sessionStorage.removeItem(TOKEN_KEY);
    sessionStorage.removeItem(USER_KEY);
    if (typeof Carrito !== "undefined") Carrito.cerrarSesion();
    window.location.replace(RUTA_LOGIN);
}

export function getCurrentUser() {
    try {
        return JSON.parse(sessionStorage.getItem(USER_KEY) || 'null');
    } catch {
        return null;
    }
}

export function rutaInicioPorRol(usuario) {
    return usuario && usuario.rol === "admin" ? "../admin_vistas/dashboard.html" : "catalogo.html";
}
