"""
(Punto 4) Context processor: agrega variables a TODOS los templates automáticamente.
Así cualquier template puede usar {{ rol_usuario }} y {% if es_admin %} sin que cada vista lo envíe.
Se activa en settings.py -> TEMPLATES -> context_processors.
"""
from .permisos import es_administrador


def rol(request):
    if not request.user.is_authenticated:
        return {'es_admin': False}
    admin = es_administrador(request.user)
    return {'es_admin': admin, 'rol_usuario': 'Administrador' if admin else 'Trabajador'}
