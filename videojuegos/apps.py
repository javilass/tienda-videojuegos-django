from django.apps import AppConfig


class VideojuegosConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "videojuegos"

    def ready(self):
        # (EVA04) Conecta las señales que registran el inicio y cierre de sesión
        from . import senales  # noqa: F401
