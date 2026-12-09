"""
URLs de la app: conectan cada dirección con su vista.
<int:pk> captura un número de la URL (el id del videojuego) y se lo pasa a la vista.
name='...' permite usar {% url 'nombre' %} en los templates y redirect('nombre') en las vistas.
"""
from django.contrib.auth import views as auth_views
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import api_views, views

# El router crea solo las URLs del CRUD de la API: /api/videojuegos/ y /api/videojuegos/<id>/
router = DefaultRouter()
router.register('videojuegos', api_views.VideojuegoViewSet, basename='api_videojuego')

urlpatterns = [ #conecta cada URL con su vista correspondiente
    # Login y logout web: usamos las vistas que ya trae Django, solo les damos nuestro template
    path('login/', auth_views.LoginView.as_view(
        template_name='videojuegos/login.html', redirect_authenticated_user=True), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    path('', views.inicio, name='inicio'),
    path('videojuegos/', views.videojuego_lista, name='videojuego_lista'),
    path('videojuegos/nuevo/', views.videojuego_crear, name='videojuego_crear'),
    path('videojuegos/<int:pk>/', views.videojuego_detalle, name='videojuego_detalle'),
    path('videojuegos/<int:pk>/editar/', views.videojuego_editar, name='videojuego_editar'),
    path('videojuegos/<int:pk>/eliminar/', views.videojuego_eliminar, name='videojuego_eliminar'),

    # ---------- API REST (Punto 2) ----------
    path('api/auth/login/', api_views.LoginAPIView.as_view(), name='api_login'),
    path('api/auth/logout/', api_views.LogoutAPIView.as_view(), name='api_logout'),
    path('api/', include(router.urls)),
]
