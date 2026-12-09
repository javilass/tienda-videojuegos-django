# Zona Arcade: nuevas funciones (Evaluación 3)

Este archivo documenta todo lo agregado en la rama `feature/api-autenticacion`.
Cada punto corresponde a **un commit**, para que se vea el avance paso a paso.

| Punto | Qué agrega | Commit |
|---|---|---|
| 1 | Login y logout web, CRUD protegido | `Punto 1: login/logout web y CRUD protegido` |
| 2 | API REST con token + CRUD por API | `Punto 2: API REST con token y CRUD de videojuegos` |
| 3 | Cada juego guarda qué usuario lo creó | `Punto 3: registrar el usuario que crea cada videojuego` |
| 4 | Roles Administrador y Trabajador | `Punto 4: roles Administrador y Trabajador` |

**Tip:** en VSCode, `Ctrl+Shift+V` muestra este archivo con formato.

---

## Cómo probarlo después de hacer `git pull`

```bash
pip install -r requirements.txt     # instala lo nuevo (djangorestframework)
python manage.py migrate            # aplica los cambios a la BD
python manage.py createsuperuser    # si aún no tienes un usuario (el superusuario es Administrador)
python manage.py runserver
```

Pruebas automáticas (no tocan los datos reales):

```bash
python manage.py test videojuegos
```

Sin XAMPP encendido, se puede probar con SQLite: `set USAR_SQLITE=1` (Windows) o `USAR_SQLITE=1` (Mac/Linux) antes del comando.

---

## Punto 1: Login y logout web + CRUD protegido

**Problema que resuelve:** antes, cualquier persona podía crear, editar o **borrar** juegos sin identificarse.

**Qué cambió:**

| Archivo | Cambio |
|---|---|
| `videojuegos/urls.py` | Rutas `/login/` y `/logout/` usando las vistas que ya trae Django (`LoginView`, `LogoutView`). No tuvimos que programar el login. |
| `videojuegos/templates/videojuegos/login.html` | Formulario de inicio de sesión (nuevo). |
| `videojuegos/views.py` | `@login_required` sobre `videojuego_crear`, `videojuego_editar` y `videojuego_eliminar`. |
| `tienda/settings.py` | `LOGIN_URL`, `LOGIN_REDIRECT_URL`, `LOGOUT_REDIRECT_URL` y `MESSAGE_TAGS` (los errores se ven en rojo). |
| `base.html` | La barra muestra el usuario conectado y el botón **Salir**, o **Iniciar sesión** si no hay sesión. Los mensajes usan su color (verde = éxito, rojo = error). |
| `lista.html`, `detalle.html`, `inicio.html` | Los botones Agregar, Editar y Eliminar solo aparecen con sesión iniciada. |
| `videojuegos/tests.py` | Pruebas automáticas (nuevo). |

**Quién puede hacer qué:**

| Acción | Sin sesión | Con sesión |
|---|---|---|
| Ver inicio, catálogo y detalle | ✅ | ✅ |
| Crear, editar, eliminar | ❌ lo manda a `/login/` | ✅ |

**Cómo funciona `@login_required`:** antes de ejecutar la vista, Django revisa `request.user.is_authenticated`. Si es `False`, redirige a `LOGIN_URL` agregando `?next=/la/pagina/que/queria`, y después del login lo devuelve a esa página.

**¿Por qué el logout es un formulario POST y no un enlace?** Un enlace GET lo puede disparar cualquier página (por ejemplo, con una imagen escondida) y cerrarte la sesión. Con POST + `{% csrf_token %}` solo se cierra desde nuestro sitio. Además, Django 5 ya no acepta logout por GET.

**Ocultar botones no basta:** esconderlos en el HTML es solo comodidad. La protección real es el `@login_required` en la vista, porque alguien podría escribir la URL a mano.

**Preguntas probables de la defensa:**

- *¿Dónde se guardan las contraseñas?* En la tabla `auth_user`, encriptadas con hash (PBKDF2). Nunca en texto plano.
- *¿Cómo sabe Django que sigo conectado?* Guarda una cookie `sessionid`, y en la tabla `django_session` está a qué usuario corresponde.

---

## Punto 2: API REST con token + CRUD por API

**Qué es una API REST:** las mismas operaciones de la tienda, pero respondiendo **JSON** en vez de páginas HTML. La puede usar una app móvil, otro sistema, Postman, etc. Usamos **Django REST Framework (DRF)**.

**Qué cambió:**

| Archivo | Cambio |
|---|---|
| `requirements.txt` | `djangorestframework` |
| `tienda/settings.py` | `rest_framework` y `rest_framework.authtoken` en `INSTALLED_APPS`, más el bloque `REST_FRAMEWORK` (autenticación por token y permisos por defecto). |
| `videojuegos/serializers.py` | **Nuevo.** Es el "forms.py" de la API: `LoginSerializer` y `VideojuegoSerializer`, con **las mismas validaciones** que el formulario web. |
| `videojuegos/api_views.py` | **Nuevo.** `LoginAPIView`, `LogoutAPIView` y `VideojuegoViewSet` (CRUD completo). |
| `videojuegos/urls.py` | Rutas `/api/...` (un `DefaultRouter` arma las del CRUD). |
| `base.html` | Enlace **API** en la barra. |

`migrate` crea la tabla nueva `authtoken_token` (un token por usuario).

### Endpoints

| Método | URL | Qué hace | ¿Token? |
|---|---|---|---|
| POST | `/api/auth/login/` | Recibe `username` y `password`, devuelve el **token** | No |
| POST | `/api/auth/logout/` | Borra el token (deja de servir) | Sí |
| GET | `/api/videojuegos/` | Lista. Filtros: `?q=zelda`, `?plataforma=PS5` | No |
| POST | `/api/videojuegos/` | Crea | Sí |
| GET | `/api/videojuegos/<id>/` | Detalle | No |
| PUT | `/api/videojuegos/<id>/` | Modifica todos los campos | Sí |
| PATCH | `/api/videojuegos/<id>/` | Modifica solo los campos enviados | Sí |
| DELETE | `/api/videojuegos/<id>/` | Elimina | Sí |

Códigos de respuesta: **200** OK, **201** creado, **400** datos inválidos (dice qué campo falló), **401** falta el token o es inválido, **404** no existe.

### Cómo funciona el token

1. El cliente manda usuario y contraseña a `/api/auth/login/`.
2. Si son correctos, Django busca o crea un token para ese usuario (tabla `authtoken_token`) y lo devuelve.
3. En cada petición siguiente, el cliente manda la cabecera `Authorization: Token <clave>`. Así no vuelve a enviar la contraseña.
4. `/api/auth/logout/` borra el token. Si alguien lo copió, ya no le sirve.

### Probarlo

**Opción A, en el navegador (la más fácil para la demo):** entra a http://127.0.0.1:8000/api/videojuegos/. DRF muestra una página navegable. Si iniciaste sesión en la web, abajo aparece un formulario para crear juegos (usa la sesión en vez del token).

**Opción B, con Postman o Thunder Client (extensión de VSCode):**

1. `POST http://127.0.0.1:8000/api/auth/login/`, Body → JSON:
   ```json
   {"username": "admin", "password": "tu_clave"}
   ```
   Copia el `token` de la respuesta.
2. `POST http://127.0.0.1:8000/api/videojuegos/`, pestaña Headers: `Authorization` = `Token 9944b09...`, Body → JSON:
   ```json
   {"titulo": "Celeste", "plataforma": "PC", "genero": "AVENTURA", "precio": 9990,
    "stock": 3, "anio_lanzamiento": 2018, "clasificacion": "E"}
   ```
3. Prueba lo mismo **sin** el header Authorization: responde **401**.
4. Prueba con `"precio": 0`: responde **400** con el error del precio.

**Opción C, con curl** (en Windows usar `curl.exe` en la terminal):

```bash
curl -X POST http://127.0.0.1:8000/api/auth/login/ -H "Content-Type: application/json" -d "{\"username\":\"admin\",\"password\":\"tu_clave\"}"
curl http://127.0.0.1:8000/api/videojuegos/?plataforma=SWITCH
curl -X DELETE http://127.0.0.1:8000/api/videojuegos/3/ -H "Authorization: Token TU_TOKEN"
```

### Ejemplo de respuesta (GET `/api/videojuegos/1/`)

```json
{
  "id": 1,
  "titulo": "The Legend of Zelda: Tears of the Kingdom",
  "plataforma": "SWITCH",
  "plataforma_nombre": "Nintendo Switch",
  "genero": "AVENTURA",
  "genero_nombre": "Aventura",
  "precio": "59990",
  "stock": 12,
  "disponible": true,
  "anio_lanzamiento": 2023,
  "clasificacion": "E",
  "descripcion": "Link explora Hyrule por tierra y cielo...",
  "fecha_registro": "2026-11-10T09:00:00-03:00",
  "creado_por": null
}
```

### Reglas que la API respeta (igual que la web)

- Precio mayor que cero, año entre 1970 y el año actual, título de al menos 2 letras.
- No se repite el mismo juego en la misma plataforma.
- El **título no se puede modificar** al editar.

**Preguntas probables de la defensa:**

- *¿Qué es un serializer?* Convierte objetos de Python a JSON (para responder) y valida el JSON que llega (para guardar). Es el equivalente de un `ModelForm`, pero para la API.
- *¿Qué es un ViewSet?* Una clase que agrupa las 5 acciones del CRUD (`list`, `create`, `retrieve`, `update`, `destroy`). El router genera las URLs solo.
- *¿Por qué token y no sesión?* La sesión depende de cookies del navegador. Un token sirve para cualquier cliente (app móvil, Postman, otro servidor).
- *¿Qué es `IsAuthenticatedOrReadOnly`?* Un permiso: los métodos de lectura (GET) son libres, y los que modifican (POST, PUT, PATCH, DELETE) exigen estar identificado.
- *¿Por qué la contraseña es `write_only`?* Para que se pueda recibir pero nunca aparezca en una respuesta.

---

## Punto 3: Usuario que crea cada videojuego

**Qué resuelve:** ahora sabemos **quién** agregó cada juego. Es la primera relación entre dos tablas del proyecto: `videojuegos_videojuego` → `auth_user`.

**Qué cambió:**

| Archivo | Cambio |
|---|---|
| `videojuegos/models.py` | Campo nuevo `creado_por = ForeignKey(User, on_delete=SET_NULL, null=True)`. |
| `videojuegos/migrations/0002_videojuego_creado_por.py` | **Nueva** migración: agrega la columna `creado_por_id` a la tabla. |
| `videojuegos/views.py` | En crear: `form.save(commit=False)` → se asigna `request.user` → `save()`. |
| `videojuegos/api_views.py` | `perform_create` guarda el usuario dueño del token. |
| `videojuegos/serializers.py` | La API muestra `"creado_por": "username"` (solo lectura). |
| `detalle.html` / `admin.py` | Se ve "Registrado ... por **usuario**". |
| `consultas_crud.sql` | Consulta con `LEFT JOIN` para ver quién creó cada juego. |

**Después del `git pull` hay que correr `python manage.py migrate`.** Los juegos que ya existían (y los 8 de ejemplo) quedan con `creado_por` vacío (NULL). Por eso el campo es `null=True`.

**Decisiones:**

- **`on_delete=SET_NULL`** (y no `CASCADE`): si se borra un usuario, sus juegos **siguen en el catálogo** y solo quedan sin creador. Con `CASCADE` se borrarían todos sus juegos.
- **El creador no se elige en el formulario ni en el JSON:** siempre es el usuario conectado. Si alguien manda `"creado_por": 5` en la API, se ignora, así nadie puede hacerse pasar por otro.
- **`commit=False`:** arma el objeto con los datos del formulario **sin guardarlo**. Así podemos completar `creado_por` antes del `INSERT`.

**Preguntas probables de la defensa:**

- *¿Qué es una ForeignKey?* Una columna que guarda el `id` de un registro de otra tabla. Aquí, `creado_por_id` guarda el `id` de `auth_user`. Es una relación **uno a muchos**: un usuario puede crear muchos juegos.
- *¿Qué hace `related_name='videojuegos_creados'`?* Permite ir al revés: `usuario.videojuegos_creados.all()` lista los juegos de ese usuario.

---

## Punto 4: Roles Administrador y Trabajador

**Idea:** el **Administrador** maneja el catálogo y los precios; el **Trabajador** maneja el inventario.

| Acción | Sin sesión | Trabajador | Administrador |
|---|---|---|---|
| Ver catálogo y detalle (web y API) | ✅ | ✅ | ✅ |
| Editar stock, descripción, etc. | ❌ | ✅ | ✅ |
| Cambiar el **precio** | ❌ | ❌ (campo bloqueado) | ✅ |
| **Crear** un juego | ❌ | ❌ | ✅ |
| **Eliminar** un juego | ❌ | ❌ | ✅ |

**¿Quién es Administrador?** Un usuario del grupo **"Administrador"**, o cualquier **superusuario** (el de `createsuperuser`). Todos los demás usuarios con sesión son **Trabajador**.

**Qué cambió:**

| Archivo | Cambio |
|---|---|
| `videojuegos/permisos.py` | **Nuevo.** `es_administrador(user)` y el permiso de API `SoloAdminCreaYElimina`. Toda la regla de roles está en un solo lugar. |
| `videojuegos/migrations/0003_grupo_administrador.py` | **Nueva** migración de datos: crea el grupo "Administrador" al hacer `migrate`. |
| `videojuegos/context_processors.py` | **Nuevo.** Entrega `es_admin` y `rol_usuario` a todos los templates. Se registra en `settings.py` → `TEMPLATES`. |
| `videojuegos/views.py` | Crear y eliminar revisan el rol. Si no es admin: mensaje rojo y redirección. Editar pasa `es_admin` al formulario. |
| `videojuegos/forms.py` | `VideojuegoEditarForm(es_admin=False)` deja el **precio bloqueado** (`disabled`), igual que el título. |
| `videojuegos/api_views.py` | El ViewSet usa `[IsAuthenticatedOrReadOnly, SoloAdminCreaYElimina]`. El login por API también informa el `rol`. |
| `videojuegos/serializers.py` | Si un Trabajador intenta cambiar el precio por la API: error 400. |
| Templates | La barra muestra el rol junto al usuario. Los botones Agregar y Eliminar solo se ven si eres admin. |

### Cómo crear un Trabajador y un Administrador (para la demo)

1. `python manage.py migrate` (crea el grupo).
2. Entra a http://127.0.0.1:8000/admin/ con el superusuario.
3. **Usuarios → Agregar usuario**: crea, por ejemplo, `cajero`. Queda como **Trabajador**.
4. Para hacer a alguien **Administrador**: abre el usuario → sección **Grupos** → pasa "Administrador" a la derecha → Guardar.

### En la API

- Trabajador hace `POST` o `DELETE` → **403 Forbidden** con el mensaje "Solo un administrador puede crear o eliminar videojuegos."
- Trabajador hace `PATCH {"stock": 50}` → **200**.
- Trabajador hace `PATCH {"precio": 1}` → **400** con el error en `precio`.
- La respuesta del login incluye `"rol": "Administrador"` o `"rol": "Trabajador"`.

**Diferencia 401 / 403:** **401** = "no sé quién eres" (falta el token). **403** = "sé quién eres, pero no tienes permiso".

**Preguntas probables de la defensa:**

- *¿Por qué grupos y no un campo "rol" en el usuario?* Los grupos ya vienen en Django (`auth_group`), se administran desde `/admin/` sin programar nada y no hay que modificar el modelo de usuario.
- *¿Qué es una migración de datos?* Una migración que no cambia columnas, sino que inserta datos con `RunPython`. Así el grupo existe en todos los computadores sin crearlo a mano.
- *¿Qué es un context processor?* Una función que agrega variables a todos los templates. Evita repetir `es_admin` en cada vista.
- *Si escondemos el botón Eliminar, ¿para qué validar en la vista?* Porque alguien puede escribir la URL o usar la API directamente. La seguridad real está en el servidor; ocultar el botón es solo para que la página sea clara.

---

## Resumen de archivos nuevos

```
NUEVAS_FUNCIONES.md                          ← este documento
videojuegos/
├── api_views.py                             ← vistas de la API (Punto 2)
├── serializers.py                           ← validación y JSON de la API (Punto 2)
├── permisos.py                              ← roles (Punto 4)
├── context_processors.py                    ← rol disponible en los templates (Punto 4)
├── tests.py                                 ← 26 pruebas automáticas (Puntos 1 a 4)
├── migrations/0002_videojuego_creado_por.py ← columna creado_por (Punto 3)
├── migrations/0003_grupo_administrador.py   ← grupo Administrador (Punto 4)
└── templates/videojuegos/login.html         ← página de login (Punto 1)
```

## Comparación con los proyectos de referencia

| Funcionalidad | Zona Arcade | Inmobiliaria | Florería |
|---|---|---|---|
| Login y logout web | ✅ | ✅ | ✅ |
| API: login y logout con token | ✅ | ✅ | ❌ |
| API: CRUD del catálogo | ✅ | ❌ | ❌ |
| Usuario creador | ✅ | ✅ | ✅ |
| Roles | ✅ | ❌ | ✅ |
| Pruebas automáticas | ✅ 26 | ❌ | ❌ |
