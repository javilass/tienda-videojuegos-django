"""
(EVA04) DECORADOR PERSONALIZADO para proteger vistas HTML.

Uso:   @sesion_requerida  encima de la vista.
Es lo mismo que escribir:  vista = sesion_requerida(vista)

functools.wraps copia el nombre y la documentación de la vista original a la envoltura.
"""
from functools import wraps

from django.contrib.auth import logout
from django.contrib.auth.views import redirect_to_login

from .models import SesionUsuario


def sesion_requerida(vista):
    """Permite entrar solo con una sesión que exista en SesionUsuario, esté activa y no haya vencido.
    Si no, impide el acceso y redirige al login."""
    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        registro = None
        if request.user.is_authenticated:
            registro = SesionUsuario.objects.filter(
                clave_sesion=request.session.session_key, usuario=request.user).first()

        if registro is None or not registro.esta_vigente():
            logout(request)   # si había una sesión inválida, la limpia
            # Redirige a /login/?next=/pagina/que/queria/
            return redirect_to_login(request.get_full_path())

        return vista(request, *args, **kwargs)   # sesión válida: ejecuta la vista original

    return envoltura
