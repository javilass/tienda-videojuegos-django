# Zona Arcade: nuevas funciones (Evaluación 3)

Este archivo documenta todo lo agregado en la rama `feature/api-autenticacion`.
Cada punto corresponde a **un commit**, para que se vea el avance paso a paso.

| Punto | Qué agrega | Commit |
|---|---|---|
| 1 | Login y logout web, CRUD protegido | `Punto 1: login/logout web y CRUD protegido` |

**Tip:** en VSCode, `Ctrl+Shift+V` muestra este archivo con formato.

---

## Cómo probarlo después de hacer `git pull`

```bash
pip install -r requirements.txt     # instala lo nuevo
python manage.py migrate            # aplica los cambios a la BD
python manage.py createsuperuser    # si aún no tienes un usuario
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
