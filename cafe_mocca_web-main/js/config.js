const API_BASE_URL = "http://127.0.0.1:8000";
const USE_MOCK_DATA = false;
const ES_ADMIN = window.location.pathname.includes("/admin_vistas/");
const RUTA_LOGIN = ES_ADMIN ? "../usuarios_vistas/login.html" : "login.html";