# Café Mocca — Aplicación web

Aplicación de pastelería y bistro con **backend FastAPI + PostgreSQL** y **frontend HTML/CSS/JS**. Incluye catálogo, carrito, personalización de pasteles, checkout, seguimiento de pedidos, panel de administración, inventario y kárdex.

> Proyecto de demostración. No está pensado para producción: usa datos de demostración y configuración local.

## Propuesta de valor

Café Mocca conecta tres necesidades reales de un negocio de pastelería:

1. **Para el cliente:** pedir en línea con precios reales, personalizar pasteles, elegir entrega a domicilio o retiro, y seguir el estado del pedido sin llamar a la tienda.
2. **Para el administrador:** operar pedidos, inventario, catálogo, recetas y contenido en un solo panel, con exportación CSV y control de stock.
3. **Para el negocio:** convertir el historial de ventas en decisiones. El motor de **Sugerencias IA** analiza demanda, stock, margen y costos para recomendar cuánto producir, a qué precio, y genera contenido listo para redes sociales.

---

## 1. Estado actual

**Funcional y verificable:**

- Login y registro con JWT; rutas de administrador protegidas por rol.
- Catálogo con búsqueda por texto, alérgenos y filtro por categoría.
- Carrito persistente y checkout real (domicilio o retiro).
- Personalización de pasteles con opciones cargadas desde la base de datos.
- Precios, recargos y costo de envío calculados **en el servidor**.
- Seguimiento del pedido con estado, detalle, opciones y totales reales.
- Admin de pedidos: búsqueda, filtro por estado y **periodo**, detalle, **exportación CSV**, y cambio de estado con devolución de stock al cancelar.
- Inventario: insumos, movimientos (kárdex), stock de productos y alertas.
- Catálogo admin: CRUD de producto, **receta persistente** (insumos por producto) y eliminación con confirmación.
- **Sugerencias IA**: motor de decisiones de negocio que analiza el historial de ventas, stock y costos; sugiere cantidad de producción, precio y genera contenido para redes sociales.
- Seguimiento del pedido con actualización **sin recargar** la página (botón y sondeo automático cada 30 s).
- Carrito que lista **opciones y extras elegidos** en cada línea.
- Dashboard con KPIs y últimos pedidos.
- Costo de envío configurable desde la tabla `configuracion`.

**Limitaciones conocidas** (documentadas al final): no hay suite `pytest`; el seguimiento usa sondeo, no WebSockets; las sugerencias IA son heurísticas basadas en reglas, no un modelo de machine learning; y `historial_ventas` es una tabla de apoyo analítico que no se usa como fuente de verdad.

---

## 2. Requisitos

- **Python 3.10 o superior** (probado con 3.11.9).
- **PostgreSQL 12 o superior** (probado con 18.6). Incluye `psql` y pgAdmin.
- Navegador moderno (Chrome, Edge o Firefox).
- Opcional: **VS Code + extensión Live Server** para servir el frontend.

---

## 3. Puesta en marcha (una sola vez)

### 3.1 Clonar el repositorio

```bash
git clone https://github.com/JR88GG/cafe_mocca_web.git
cd cafe_mocca_web
```

Si el PR del avance todavía no está fusionado, usa la rama de integración:

```bash
git checkout integracion
```

### 3.2 Crear el entorno virtual e instalar dependencias

**Windows (PowerShell):**

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
# Si PowerShell bloquea la activación:
# Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
pip install --upgrade pip
pip install -r requirements.txt
```

**macOS / Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 3.3 Crear el rol y la base de datos

Abre **SQL Shell (psql)** desde el menú Inicio (o una terminal con `psql` en el PATH) y conéctate como `postgres`:

```bash
psql -U postgres -h localhost
```

Dentro de `psql`:

```sql
CREATE ROLE cafe_mocca_app LOGIN PASSWORD 'ClaveSegura123';
CREATE DATABASE cafe_mocca WITH ENCODING 'UTF8';
\q
```

- Usa una contraseña **solo con letras y números**. Símbolos como `@`, `/` o `#` rompen la URL de conexión si no se codifican.
- Esa contraseña solo va en tu `.env`; nunca se sube al repositorio.
- **Alternativa con pgAdmin:** crea el rol y la base desde el menú. Ejecuta `CREATE DATABASE` sola en el Query Tool.

### 3.4 Ejecutar el esquema

Desde la raíz del proyecto:

```bash
psql -U postgres -h localhost -d cafe_mocca -v ON_ERROR_STOP=1 -f cafe_mocca_schema.sql
```

Debe terminar con el aviso `Permisos otorgados a cafe_mocca_app`. El esquema crea 20 tablas, la empresa, métodos de pago, horarios, unidades de medida y la configuración base.

> El archivo `cafe_mocca_schema.sql` es la fuente de verdad del esquema y debe estar en la raíz del proyecto. Si no aparece al clonar, pídelo al equipo.

> **Importante:** el rol `cafe_mocca_app` debe existir **antes** de ejecutar el esquema para que se otorguen los permisos. Si lo creaste después, vuelve a ejecutar el bloque de permisos o el esquema completo sobre una base limpia.

### 3.5 Cargar datos de demostración

El esquema no incluye productos ni opciones de personalización. Para probar el flujo completo, carga el seed:

```bash
psql -U postgres -h localhost -d cafe_mocca -v ON_ERROR_STOP=1 -f seed_demo.sql
```

Crea (en una base limpia):

- 6 categorías.
- 23 productos (18 activos), incluido **Pastel de Arándanos por Encargo** (personalizable).
- 8 opciones globales: tamaños, rellenos y extras.
- 5 insumos con stock para probar el kárdex.
- Stock inicial de productos terminados para probar ventas y devoluciones.

Es idempotente: puedes ejecutarlo varias veces sin duplicar filas.

#### Historial sintético para Sugerencias IA (opcional, demo)

Para que el motor de sugerencias tenga datos suficientes:

```bash
psql -U postgres -h localhost -d cafe_mocca -v ON_ERROR_STOP=1 -f seed_historial.sql
```

Inserta 45 días de pedidos históricos (≈157 pedidos) con productos, fechas, estados y costos estimados. Requiere al menos un usuario con rol `cliente`. Es reproducible y **borra** los pedidos marcados `SEED_HISTORIAL` y las sugerencias previas antes de volver a insertar.

### 3.6 Configurar el archivo `.env`

Copia el ejemplo y edítalo:

```powershell
# Windows
Copy-Item .env.example .env
```

```bash
# macOS / Linux
cp .env.example .env
```

Contenido mínimo:

```env
DATABASE_URL=postgresql+psycopg2://cafe_mocca_app:ClaveSegura123@localhost:5432/cafe_mocca
SECRET_KEY=PEGA_AQUI_UNA_CLAVE_GENERADA
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
CORS_ORIGINS=http://localhost:5500,http://127.0.0.1:5500
```

Genera la clave:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

- El prefijo **`postgresql+psycopg2://`** es obligatorio.
- Si tu frontend corre en otro puerto, agrégalo a `CORS_ORIGINS`.
- `.env` está en `.gitignore`: **no lo subas**.

### 3.7 Arrancar la API

Con el entorno virtual activo:

```bash
uvicorn app.main:app --reload
```

Comprueba:

- Documentación interactiva: <http://127.0.0.1:8000/docs>
- Productos: <http://127.0.0.1:8000/productos/>
- Costo de envío: <http://127.0.0.1:8000/configuracion/costo-envio>

```powershell
Invoke-RestMethod http://127.0.0.1:8000/configuracion/costo-envio
# costo_envio_domicilio
# ---------------------
# 2.50
```

### 3.8 Servir el frontend

**Opción A — VS Code (recomendada para el equipo):**

1. Instala la extensión **Live Server**.
2. Clic derecho en `usuarios_vistas/index.html` → **Open with Live Server**.
3. Abre `http://127.0.0.1:5500/usuarios_vistas/index.html`.

**Opción B — sin VS Code:**

Desde la raíz del proyecto (en otra terminal):

```bash
python -m http.server 5500
```

Luego abre:

```text
http://127.0.0.1:5500/usuarios_vistas/index.html
```

> **No abras los HTML con `file://`**: el navegador bloquea `fetch` y las rutas relativas. Usa siempre un servidor local en el puerto 5500.

### 3.9 Crear el usuario administrador

El registro público crea usuarios con rol **cliente**. Para el panel de administración:

1. Entra a <http://127.0.0.1:5500/usuarios_vistas/login.html> → **Crear Cuenta**.
   - O usa `/docs` → `POST /auth/registro`:
     ```json
     {
       "nombre": "Profesor Demo",
       "email": "profesor@ejemplo.com",
       "password": "ClaveSegura123"
     }
     ```
   - El correo debe ir en **minúsculas**.
2. Promueve la cuenta desde `psql`:
   ```sql
   UPDATE usuarios SET rol = 'admin' WHERE email = 'profesor@ejemplo.com';
   ```
3. Cierra sesión y vuelve a entrar. El rol viaja dentro del token; el token anterior sigue diciendo "cliente".
4. Panel de administración: <http://127.0.0.1:5500/admin_vistas/dashboard.html>

---

## 4. Guion de prueba

### 4.1 Como cliente

1. Inicia sesión con una cuenta de cliente (o créala desde `usuarios_vistas/login.html`).
2. Abre el catálogo y busca `pastel` o selecciona la categoría **Pastelería**.
3. Abre **Pastel de Arándanos por Encargo** → **Personalizar**.
4. Elige tamaño, relleno y extras; agrega dedicatoria y notas.
5. Agrega al carrito y revisa el subtotal y el envío. El carrito muestra tamaño, relleno, extras, dedicatoria, notas y fecha deseada.
6. Ve a **Proceder al Pago**:
   - Entrega a domicilio, dirección y método de pago.
   - Confirma el pedido.
7. En **Seguimiento** verás estado, productos, opciones, precio por línea y total. Puedes pulsar **Actualizar** o esperar el sondeo automático; la página no se recarga.
8. Repite el checkout con **Retiro en tienda**: el envío debe ser `$0.00`.

> Si no hay `?pedido=ID` en la URL, Seguimiento muestra el pedido más reciente del usuario.

### 4.2 Como administrador

1. **Dashboard:** KPIs y últimos pedidos.
2. **Pedidos:**
   - Busca por ID, cliente o teléfono; filtra por estado y por **periodo** (hoy, últimos 7 días, este mes).
   - Pulsa **Exportar CSV** para descargar exactamente los pedidos filtrados (con BOM UTF-8 para Excel).
   - Pulsa **Ver detalle** para ver la personalización completa.
   - Cambia el estado: `recibido → en preparación → listo → entregado`.
   - Cancela un pedido para ver la devolución de stock (en los productos con inventario registrado).
3. **Inventario:**
   - Crea un insumo.
   - Registra una compra (entrada) y una merma (salida).
   - Revisa el kárdex y el stock actualizado.
4. **Catálogo:** crea o edita un producto, asígnalo a una categoría, define su receta de insumos y elimínalo con confirmación (borrado lógico).
5. **Sugerencias IA:** pulsa **Generar ahora**; revisa el “por qué” (demanda, stock, margen), acepta o descarta, y abre el contenido generado para copiarlo o compartirlo.
6. **Costo de envío:** cambia el valor en la base y recarga carrito/checkout:
   ```sql
   UPDATE configuracion SET valor = '3.25' WHERE clave = 'costo_envio_domicilio';
   -- Restaura después:
   UPDATE configuracion SET valor = '2.50' WHERE clave = 'costo_envio_domicilio';
   ```

### 4.3 Reglas que se pueden demostrar

- Los precios, recargos y el envío salen de la base de datos, no del navegador.
- Un producto no personalizable rechaza una personalización (`400`).
- Solo se permite un `tamaño` y un `relleno` por línea; los `extra` pueden ser varios.
- Si no hay stock, el pedido falla con `409` y no descuenta nada.
- Sin token, los endpoints protegidos responden `401`; un cliente en una ruta de admin recibe `403`.
- Un cliente no puede ver pedidos de otro usuario.
- El total siempre cumple `total = subtotal + costo_envio` (restricción en la base).

### 4.4 Guion de demo de Sugerencias IA (5–7 minutos)

1. **Problema:** el negocio no sabe cuánto producir mañana ni qué publicar en redes. Producir de más genera merma; producir de menos pierde ventas.
2. **Datos:** muestra `seed_historial.sql` y explica que el motor lee pedidos no cancelados, stock y costo de referencia. No usa un chatbot ni servicios externos.
3. **Sugerencia:** en `Sugerencias IA` pulsa **Generar ahora**. Abre una tarjeta y lee en voz alta el bloque **Por qué**: demanda esperada, índice, stock y margen.
4. **Decisión:** pulsa **Aceptar** o **Descartar**. Aclara que la decisión queda registrada y que el sistema **no** cambia precios ni inventario automáticamente: el administrador decide.
5. **Contenido:** pulsa **Ver contenido**, copia el texto o los hashtags, descarga la imagen y abre WhatsApp/Instagram/TikTok.
6. **Cierre:** el flujo completo es *datos → análisis → recomendación → decisión humana → contenido*. Ese es el valor de negocio, no “hablar con una IA”.

---

## 5. Estructura del proyecto

```text
cafe_mocca_web/
├── app/                     Backend FastAPI
│   ├── routers/             Endpoints HTTP (auth, productos, pedidos, recetas…)
│   ├── services/            Lógica de negocio y transacciones
│   ├── models.py            Modelos SQLAlchemy (tablas)
│   ├── schemas.py           Validación Pydantic (entrada/salida)
│   ├── database.py          Conexión y sesiones
│   ├── dependencies.py      Autenticación JWT y roles
│   ├── security.py          Hash de contraseñas y tokens
│   ├── config.py            Configuración desde .env
│   └── main.py              Punto de entrada de la API
├── usuarios_vistas/         Frontend del cliente
├── admin_vistas/            Frontend del administrador
├── js/                      Lógica del frontend
├── css/                     Estilos
├── img/                     Imágenes
├── data/                    JSON de respaldo si la API no está disponible
├── cafe_mocca_schema.sql    Esquema de PostgreSQL (fuente de verdad)
├── seed_demo.sql            Datos de demostración
├── seed_historial.sql       Historial sintético para Sugerencias IA
├── requirements.txt
└── .env.example
```

### 5.1 Arquitectura del backend

El backend sigue una separación por capas. Cada petición HTTP recorre este camino:

```text
Navegador → router → dependency (JWT/rol) → service → model/SQLAlchemy → PostgreSQL
                     ↑                                      ↓
                 schema Pydantic  ←──────────  respuesta validada
```

| Capa | Archivo(s) | Responsabilidad |
|---|---|---|
| **Routers** | `app/routers/*.py` | Declaran rutas, dependencias y códigos HTTP. No contienen reglas de negocio: delegan en `services`. |
| **Schemas** | `app/schemas.py` | Validan y serializan datos con Pydantic v2. Los `*Create`/`*Update` validan entrada; los `*Out` controlan la salida (nunca exponen `password_hash`). |
| **Services** | `app/services/*.py` | Lógica de negocio y transacciones: precios, stock, recetas, sugerencias, reglas de estado. Aquí viven `commit`, `rollback` y `SELECT ... FOR UPDATE`. |
| **Models** | `app/models.py` | Clases SQLAlchemy que representan las 20 tablas, sus FKs y relaciones. |
| **Dependencies** | `app/dependencies.py` | `get_db`, `get_current_user` y `get_current_admin`; validan el JWT y el rol antes de llegar al router. |
| **Database** | `app/database.py` | `engine`, `SessionLocal` y `get_db`. No se usa `create_all`: el esquema lo define `cafe_mocca_schema.sql`. |

**POO y reutilización:** los modelos heredan de `Base`; las excepciones de negocio se expresan con `HTTPException`; los servicios agrupan funciones por dominio y reutilizan otros servicios (`pedidos` usa `configuracion` y `costos`; `recetas` usa `costos`). Esto permite probar la lógica sin levantar la API.

**API REST:** cada recurso tiene rutas y verbos consistentes (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`) y respuestas tipadas con `response_model`. La documentación interactiva en `/docs` (Swagger UI) muestra los 31 paths y los 42 schemas generados automáticamente desde el código.

**Ejemplo de flujo:** `POST /pedidos/` → `routers/pedidos.py` valida el body con `PedidoCreate` y el JWT con `get_current_user` → `services/pedidos.py` consulta precios, bloquea inventario, calcula totales y confirma la transacción → el resultado se serializa con `PedidoOut`. El router solo tiene 4 líneas de código.

---

### 5.2 Modelo de datos y 3FN

El esquema lo define `cafe_mocca_schema.sql` (20 tablas, 20 claves foráneas y 54 restricciones `CHECK`). La aplicación **no** usa `Base.metadata.create_all()`: los modelos SQLAlchemy solo leen y escriben una base cuyo esquema ya existe.

Entidades principales y relaciones:

```text
categorias 1──N productos 1──N inventario_producto
                      │ 1──N recetas 1──N receta_insumos N──1 insumos N──1 unidades_medida
                      └──N opciones_personalizacion

usuarios 1──N pedidos N──1 metodos_pago
pedidos 1──N detalle_pedido N──1 productos
detalle_pedido 1──1 personalizacion 1──N personalizacion_opciones N──1 opciones_personalizacion
insumos 1──N movimientos_inventario N──1 usuarios / pedidos
empresa, horarios_atencion, configuracion  (catálogos de una sola fila o configuración)
```

¿Por qué está en **tercera forma normal (3FN)**?

- **1FN:** cada campo guarda un valor atómico. Por ejemplo, `pedidos` no guarda una lista de productos; el detalle vive en `detalle_pedido`.
- **2FN:** las tablas de detalle usan claves compuestas/foráneas y todos los atributos dependen de la clave completa. `personalizacion_opciones` relaciona una personalización con una opción concreta.
- **3FN:** no hay dependencias transitivas. El precio del método de pago, el nombre de la categoría o la unidad de un insumo se guardan una sola vez en su tabla (`metodos_pago`, `categorias`, `unidades_medida`) y se referencian por FK; no se copian en cada pedido o producto.
- Los totales `subtotal`, `costo_envio` y `total` de `pedidos` son un caso justificado: se almacenan como **snapshot histórico** (el precio del envío o del producto puede cambiar después) y la BD garantiza `total = subtotal + costo_envio` con un `CHECK`.
- `detalle_pedido.precio_aplicado`, `recargo_personalizacion` y `costo_unitario_estimado` también son snapshots: conservan el valor vigente al momento de la venta.

**Tablas derivadas / de apoyo (excepciones documentadas):**

- `historial_ventas` y `sugerencias_ia` son datos **analíticos**. Se recalculan a partir de `pedidos`/`detalle_pedido` y no son la fuente de verdad.
- La fuente de verdad transaccional son `pedidos` y `detalle_pedido`. Si se borra el historial analítico, el negocio sigue funcionando.
- `configuracion`, `empresa` y `horarios_atencion` son catálogos de parámetros; se modelan aparte para no repetir valores en cada pedido.

**Integridad respaldada por PostgreSQL:** además de las FKs, hay `CHECK` que impiden datos inválidos (estados válidos, precio ≥ 0, cantidad > 0, `total = subtotal + envío`, retiro sin costo de envío, domicilio con dirección, etc.). La validación de Pydantic es la primera barrera; la BD es el respaldo final.

---

## 6. Problemas comunes

| Síntoma | Causa probable | Solución |
|---|---|---|
| `Falta SECRET_KEY en tu archivo .env` | No existe `.env` o está vacío | Crea `.env` desde `.env.example` y genera la clave (3.6). |
| `No module named 'psycopg'` | URL sin `+psycopg2` | Usa `postgresql+psycopg2://...`. |
| `password authentication failed` | Contraseña distinta o con símbolos | Usa una clave alfanumérica y actualízala en `.env` y en PostgreSQL. |
| `connection refused` | PostgreSQL apagado o en otro puerto | Inicia el servicio; el puerto por defecto es `5432`. |
| `relation "usuarios" does not exist` | Base equivocada o esquema no ejecutado | Conéctate a `cafe_mocca` y ejecuta el esquema (3.4). |
| `permission denied for table ...` | El rol se creó después del esquema | Reejecuta el bloque de permisos o el esquema sobre una base limpia. |
| El script dice "ya existe" | La base no estaba vacía | Reinicia la base (sección 7) y vuelve a ejecutar. |
| Error de CORS en el navegador | El frontend no corre en el puerto 5500 | Usa el puerto 5500 o agrégalo a `CORS_ORIGINS` y reinicia la API. |
| `401` o `403` inesperado | Sin sesión o rol cliente | Inicia sesión; para admin, promueve y vuelve a entrar. |
| `429 Too Many Requests` | Límite de 5 intentos por minuto en login | Espera un minuto. |
| Las imágenes no cargan | Abriste el HTML con `file://` | Sirve el frontend con Live Server o `http.server`. |
| El puerto 5500 está ocupado | Otro servidor o instancia | Usa otro puerto y actualiza `CORS_ORIGINS`. |

---

## 7. Reiniciar la base de datos (solo desarrollo)

Si necesitas empezar de cero, **esto borra todos los datos**:

```sql
DROP SCHEMA public CASCADE;
CREATE SCHEMA public;
```

Luego vuelve a ejecutar `cafe_mocca_schema.sql` y `seed_demo.sql`.

También puedes eliminar y recrear la base desde `psql`:

```sql
DROP DATABASE cafe_mocca;
CREATE DATABASE cafe_mocca WITH ENCODING 'UTF8';
```

### 7.1 Respaldo y restauración

Respaldo comprimido (formato propio de PostgreSQL):

```powershell
& "C:\Program Files\PostgreSQL\18\bin\pg_dump.exe" -U postgres -h localhost -Fc -d cafe_mocca -f respaldo_cafe_mocca.dump
```

Restauración sobre una base **vacía**:

```powershell
& "C:\Program Files\PostgreSQL\18\bin\pg_restore.exe" -U postgres -h localhost -d cafe_mocca --clean --if-exists respaldo_cafe_mocca.dump
```

- `--clean --if-exists` elimina los objetos existentes antes de restaurar: úsalo solo en desarrollo.
- Alternativa en SQL plano: `pg_dump ... -Fp -f respaldo.sql` y luego `psql -U postgres -d cafe_mocca -f respaldo.sql`.
- Guarda los respaldos fuera del repositorio; pueden contener datos personales de demostración.

---

## 8. Limitaciones conocidas

- No hay suite de pruebas automatizadas (`pytest`); la verificación es manual con scripts y `/docs`.
- El **seguimiento** se actualiza con sondeo cada 30 s y un botón manual; no usa WebSockets ni notificaciones push.
- **Sugerencias IA** es un motor de reglas (promedios, índices de demanda, margen y stock), no un modelo de machine learning entrenado.
- `historial_ventas` es una tabla de apoyo analítico; la fuente de verdad de las ventas siguen siendo `pedidos` y `detalle_pedido`.
- No se implementa pago en línea: el checkout registra el método de pago, pero el cobro es presencial o por transferencia.
- El frontend se sirve como archivos estáticos; no hay build, bundler ni framework SPA.
- La personalización de pasteles está limitada a las opciones cargadas en la base de datos.

---

## 9. Seguridad y datos

- `.env`, `venv/`, `__pycache__/` y archivos locales están en `.gitignore`.
- Nunca subas contraseñas reales, tokens ni el `.env`.
- Las cuentas y contraseñas de este README son de demostración.
- El login tiene límite de 5 intentos por minuto.
- Los errores internos no se exponen al frontend.

---

## 10. Equipo y flujo de trabajo

- **Rama de integración:** `integracion`.
- **Rama estable:** `main` (recibe los avances por Pull Request).
- Antes de trabajar: `git pull` de la rama correspondiente.
- Para cambios: crea una rama (`feature/nombre`), haz commits pequeños y abre un PR hacia `integracion`.
- No commitees `.env`, `venv/`, `__pycache__/` ni archivos de log locales.

**Equipo:** Herber, Jaime y Rodrigo.

---

## 11. Archivos clave

| Archivo | Para qué sirve |
|---|---|
| `cafe_mocca_schema.sql` | Crea todas las tablas, restricciones y datos base. |
| `seed_demo.sql` | Carga categorías, productos, opciones e insumos de demostración. |
| `seed_historial.sql` | Genera el historial sintético para Sugerencias IA. |
| `.env.example` | Plantilla de configuración local. |
| `app/main.py` | Punto de entrada de la API y handler global de errores. |
| `app/services/` | Lógica de negocio: pedidos, inventario, insumos, recetas, productos, categorías, costos, sugerencias. |
| `js/config.js` | URL de la API y ruta de login. |
| `js/ui.js` | Lógica de las pantallas del cliente y del admin. |

---

## 12. Sugerencias IA: motor de decisiones (no un chatbot)

El módulo **no es un chatbot ni un modelo de machine learning**. Es un **motor de reglas de negocio** que convierte datos históricos en decisiones accionables. Su lógica vive en `app/services/sugerencias.py` y se ejecuta en el servidor.

**Datos que usa:** `detalle_pedido` y `pedidos` (solo no cancelados), `inventario_producto`, `recetas`/`costos` y la configuración `margen_minimo_pct` (30 % por defecto). Los días se agrupan en la zona horaria `America/El_Salvador`.

**Cómo calcula (resumen):**

- **Historial mínimo:** el producto necesita al menos 14 días desde su primera venta.
- **Demanda esperada:** promedio del mismo día de la semana en las últimas 4 semanas; si no hay 4 ocurrencias, usa el promedio de los últimos 14 días.
- **Índice de demanda:** demanda esperada ÷ promedio de 14 días. `> 1` significa que ese día se vende más de lo habitual.
- **Cantidad sugerida:** `ceil(demanda_esperada × 1.10 − stock_actual)`, con mínimo 0. El 1.10 es un colchón de seguridad del 10 %.
- **Precio sugerido:** parte del precio base; sube 5 % si el índice es ≥ 1.20 y baja 5 % si es ≤ 0.80, con tope de ±10 %. Nunca baja del costo de referencia más el margen mínimo; si ese piso supera el tope, no se sugiere precio.
- **Contenido:** genera título, copy, hashtags, CTA, imagen del producto, enlace de WhatsApp (si hay teléfono de empresa) y el “mejor día” histórico de venta.

**Qué NO hace (por diseño):**

- No modifica precios ni stock al aceptar una sugerencia: solo registra `aceptada` o `descartada`.
- No llama a APIs de IA generativa ni a servicios externos.
- No reemplaza la decisión del administrador; le da evidencia para decidir más rápido.
- No usa `historial_ventas` como fuente de verdad: lo que importa son los pedidos reales.
