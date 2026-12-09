"""
ROLES (Punto 4).

Hay dos roles:
  - Administrador: está en el grupo "Administrador" (o es superusuario). Puede hacer todo.
  - Trabajador:    cualquier otro usuario con sesión. Puede editar juegos, pero NO cambiar
                   el precio, NO crear juegos nuevos y NO eliminar.

El grupo "Administrador" lo crea la migración 0003. A un usuario se le asigna el grupo
desde el panel /admin/ (Usuarios -> elegir usuario -> Grupos).
"""
from rest_framework.permissions import BasePermission

GRUPO_ADMIN = 'Administrador'


def es_administrador(user):
    """True si el usuario es administrador de la tienda."""
    if not user.is_authenticated:
        return False
    return user.is_superuser or user.groups.filter(name=GRUPO_ADMIN).exists()


class SoloAdminCreaYElimina(BasePermission):
    """Permiso para la API: crear (POST) y eliminar (DELETE) solo para administradores."""
    message = 'Solo un administrador puede crear o eliminar videojuegos.'

    def has_permission(self, request, view):
        if request.method in ('POST', 'DELETE'):
            return es_administrador(request.user)
        return True
