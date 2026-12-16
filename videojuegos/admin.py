from django.contrib import admin

from .models import SesionUsuario, Videojuego


@admin.register(Videojuego) #permite registrar el modelo en el admin de Django
class VideojuegoAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'plataforma', 'genero', 'precio', 'stock', 'anio_lanzamiento', 'creado_por')
    list_filter = ('plataforma', 'genero', 'clasificacion')
    search_fields = ('titulo',)


@admin.register(SesionUsuario)
class SesionUsuarioAdmin(admin.ModelAdmin):
    """(EVA04) Ver las sesiones registradas e invalidarlas desde /admin/."""
    list_display = ('usuario', 'inicio', 'expira', 'activa', 'ip')
    list_filter = ('activa',)
    readonly_fields = ('usuario', 'clave_sesion', 'ip', 'navegador', 'inicio', 'expira', 'activa', 'cierre')
    actions = ['invalidar']

    @admin.action(description='Invalidar las sesiones seleccionadas')
    def invalidar(self, request, queryset):
        for sesion in queryset.filter(activa=True):
            sesion.cerrar()
