"""
SERIALIZERS (Punto 2) = el "forms.py" de la API.

Un serializer hace dos cosas:
  1) Convierte un objeto de Python (un Videojuego) en JSON para responder.
  2) Recibe JSON, lo VALIDA y lo convierte en un objeto para guardar.

Las validaciones son las mismas que en forms.py, así la web y la API aceptan los mismos datos.
"""
from datetime import date

from django.contrib.auth import authenticate
from rest_framework import serializers

from .forms import ANIO_MINIMO
from .models import Videojuego
from .permisos import es_administrador


class LoginSerializer(serializers.Serializer):
    """Recibe usuario y contraseña, y revisa que sean correctos."""
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(max_length=128, write_only=True)  # nunca se devuelve en la respuesta

    def validate(self, datos):
        usuario = authenticate(username=datos['username'], password=datos['password'])
        if usuario is None or not usuario.is_active:
            raise serializers.ValidationError('Usuario o contraseña incorrectos.')
        datos['usuario'] = usuario
        return datos


class VideojuegoSerializer(serializers.ModelSerializer):
    """Convierte un Videojuego en JSON y valida los datos que llegan por la API."""

    # Campos "de solo lectura" extra: el texto legible de cada opción (ej: "PlayStation 5")
    plataforma_nombre = serializers.CharField(source='get_plataforma_display', read_only=True)
    genero_nombre = serializers.CharField(source='get_genero_display', read_only=True)
    disponible = serializers.BooleanField(read_only=True)
    # Se declara a mano para que el mínimo lo revise validate_precio (igual que forms.py)
    precio = serializers.DecimalField(max_digits=10, decimal_places=0)
    # (Punto 3) Se muestra el nombre del usuario creador; es solo lectura
    creado_por = serializers.SlugRelatedField(slug_field='username', read_only=True)

    class Meta:
        model = Videojuego
        fields = ['id', 'titulo', 'plataforma', 'plataforma_nombre', 'genero', 'genero_nombre',
                  'precio', 'stock', 'disponible', 'anio_lanzamiento', 'clasificacion',
                  'descripcion', 'fecha_registro', 'creado_por']
        read_only_fields = ['fecha_registro']

    # ----- mismas validaciones que forms.py -----
    def validate_titulo(self, titulo):
        titulo = titulo.strip()
        if len(titulo) < 2:
            raise serializers.ValidationError('El título debe tener al menos 2 caracteres.')
        # Igual que en el formulario de editar: el título no se puede cambiar
        if self.instance is not None and titulo != self.instance.titulo:
            raise serializers.ValidationError('El título no se puede modificar.')
        return titulo

    def validate_precio(self, precio):
        if precio <= 0:
            raise serializers.ValidationError('El precio debe ser mayor que cero.')
        # (Punto 4) Al editar, solo el Administrador puede cambiar el precio
        usuario = self.context['request'].user
        if self.instance is not None and precio != self.instance.precio and not es_administrador(usuario):
            raise serializers.ValidationError('Solo un administrador puede cambiar el precio.')
        return precio

    def validate_anio_lanzamiento(self, anio):
        anio_actual = date.today().year
        if not (ANIO_MINIMO <= anio <= anio_actual):
            raise serializers.ValidationError(f'El año debe estar entre {ANIO_MINIMO} y {anio_actual}.')
        return anio

    def validate(self, datos):
        """No repetir el mismo juego en la misma plataforma."""
        titulo = datos.get('titulo', getattr(self.instance, 'titulo', None))
        plataforma = datos.get('plataforma', getattr(self.instance, 'plataforma', None))
        repetidos = Videojuego.objects.filter(titulo__iexact=titulo, plataforma=plataforma)
        if self.instance is not None:
            repetidos = repetidos.exclude(pk=self.instance.pk)
        if repetidos.exists():
            raise serializers.ValidationError('Ya existe este videojuego para esa plataforma.')
        return datos
