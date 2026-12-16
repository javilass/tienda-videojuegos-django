"""
(EVA04) SEÑALES: Django las ejecuta solo cuando alguien inicia o cierra sesión.
Así se registra cada sesión en la tabla SesionUsuario sin modificar las vistas de login y logout.
Se conectan en apps.py.
"""
from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.dispatch import receiver
from django.utils import timezone

from .models import SesionUsuario


@receiver(user_logged_in)
def registrar_inicio(sender, request, user, **kwargs):
    """Al iniciar sesión: guarda quién, desde dónde y hasta cuándo dura la sesión."""
    SesionUsuario.objects.create(
        usuario=user,
        clave_sesion=request.session.session_key,
        ip=request.META.get('REMOTE_ADDR'),
        navegador=request.META.get('HTTP_USER_AGENT', '')[:255],
        expira=request.session.get_expiry_date(),   # ahora + SESSION_COOKIE_AGE
    )


@receiver(user_logged_out)
def registrar_cierre(sender, request, user, **kwargs):
    """Al cerrar sesión: la marca como cerrada y anota la hora."""
    SesionUsuario.objects.filter(clave_sesion=request.session.session_key).update(
        activa=False, cierre=timezone.now())
