"""
VISTAS DE LA API (Punto 2). Responden JSON en vez de HTML.

Endpoints:
  POST   /api/auth/login/          -> recibe usuario y contraseña, devuelve un TOKEN
  POST   /api/auth/logout/         -> borra el token (cierra la sesión de la API)
  GET    /api/videojuegos/         -> lista (público).  Filtros: ?q=texto  ?plataforma=PS5
  POST   /api/videojuegos/         -> crea      (requiere token)
  GET    /api/videojuegos/<id>/    -> detalle   (público)
  PUT    /api/videojuegos/<id>/    -> modifica todo         (requiere token)
  PATCH  /api/videojuegos/<id>/    -> modifica algunos campos (requiere token)
  DELETE /api/videojuegos/<id>/    -> elimina   (requiere token)

El token se envía en la cabecera:   Authorization: Token <clave>

Roles (Punto 4): POST y DELETE solo Administrador (responde 403 al Trabajador).
El Trabajador puede PUT/PATCH, pero si intenta cambiar el precio recibe 400.
"""
from django.db.models import Q
from rest_framework import status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Videojuego
from .permisos import SoloAdminCreaYElimina, es_administrador
from .serializers import LoginSerializer, VideojuegoSerializer


class LoginAPIView(APIView):
    """Login por API: si los datos son correctos, entrega un token."""
    permission_classes = [AllowAny]       # cualquiera puede intentar iniciar sesión
    authentication_classes = []           # no exige CSRF ni token para entrar aquí

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)     # si falla responde 400 con el error
        usuario = serializer.validated_data['usuario']
        # get_or_create: si el usuario ya tenía token, se reutiliza; si no, se crea uno
        token, _ = Token.objects.get_or_create(user=usuario)
        return Response({
            'mensaje': 'Inicio de sesión exitoso.',
            'token': token.key,
            'usuario': {'id': usuario.id, 'username': usuario.username,
                        'rol': 'Administrador' if es_administrador(usuario) else 'Trabajador'},
        })


class LogoutAPIView(APIView):
    """Logout por API: borra el token, así ya no sirve para nada."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response({'mensaje': 'Sesión cerrada correctamente.'})


class VideojuegoViewSet(viewsets.ModelViewSet):
    """
    CRUD completo de videojuegos por API.
    Un ModelViewSet arma solo las 5 acciones: list, create, retrieve, update, destroy.
    Permisos (settings.py): leer es público; crear/modificar/eliminar requiere token.
    """
    serializer_class = VideojuegoSerializer
    # Se revisan los dos permisos: 1) identificado para modificar  2) rol para crear/eliminar
    permission_classes = [IsAuthenticatedOrReadOnly, SoloAdminCreaYElimina]

    def get_queryset(self):
        # Mismos filtros que el buscador de la web
        juegos = Videojuego.objects.all()
        busqueda = self.request.query_params.get('q', '').strip()
        plataforma = self.request.query_params.get('plataforma', '')
        if busqueda:
            juegos = juegos.filter(Q(titulo__icontains=busqueda) | Q(descripcion__icontains=busqueda))
        if plataforma:
            juegos = juegos.filter(plataforma=plataforma)
        return juegos

    def perform_create(self, serializer):
        # (Punto 3) El creador es el usuario dueño del token, no se puede mandar en el JSON
        serializer.save(creado_por=self.request.user)

    def destroy(self, request, *args, **kwargs):
        juego = self.get_object()
        titulo = juego.titulo
        juego.delete()
        return Response({'mensaje': f'"{titulo}" se eliminó del catálogo.'}, status=status.HTTP_200_OK)
