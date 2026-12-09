// js/guard.js
(function () {
    const token = sessionStorage.getItem('token');
    let usuario = null;
    try {
        usuario = JSON.parse(sessionStorage.getItem('user') || 'null');
    } catch {
        usuario = null;
    }
    if (!token || !usuario || usuario.rol !== 'admin') {
        window.location.replace(RUTA_LOGIN);
    }
})();
