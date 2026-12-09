"""
PRUEBAS AUTOMÁTICAS.

Se ejecutan con:   python manage.py test videojuegos
(sin XAMPP:        USAR_SQLITE=1 python manage.py test videojuegos)

Django crea una base de datos de prueba vacía, corre cada prueba y la borra al final,
así que no toca los datos reales.
"""
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Videojuego


def crear_juego(**extra):
    datos = dict(titulo='Halo Infinite', plataforma='XBOX', genero='SHOOTER', precio=39990,
                 stock=5, anio_lanzamiento=2021, clasificacion='M')
    datos.update(extra)
    return Videojuego.objects.create(**datos)


DATOS_FORM = {'titulo': 'Celeste', 'plataforma': 'PC', 'genero': 'AVENTURA', 'precio': 9990,
              'stock': 3, 'anio_lanzamiento': 2018, 'clasificacion': 'E', 'descripcion': ''}


# ---------------------------------------------------------------
# Punto 1: login web y CRUD protegido
# ---------------------------------------------------------------
class LoginWebTests(TestCase):

    def setUp(self):
        self.usuario = User.objects.create_user('vendedor', password='clave1234')
        self.juego = crear_juego()

    def test_catalogo_y_detalle_son_publicos(self):
        self.assertEqual(self.client.get(reverse('videojuego_lista')).status_code, 200)
        self.assertEqual(self.client.get(reverse('videojuego_detalle', args=[self.juego.pk])).status_code, 200)

    def test_sin_sesion_crear_editar_eliminar_redirigen_al_login(self):
        for nombre, args in [('videojuego_crear', []),
                             ('videojuego_editar', [self.juego.pk]),
                             ('videojuego_eliminar', [self.juego.pk])]:
            respuesta = self.client.get(reverse(nombre, args=args))
            self.assertRedirects(respuesta, f"{reverse('login')}?next={reverse(nombre, args=args)}")

    def test_sin_sesion_no_se_puede_eliminar_por_post(self):
        self.client.post(reverse('videojuego_eliminar', args=[self.juego.pk]))
        self.assertTrue(Videojuego.objects.filter(pk=self.juego.pk).exists())

    def test_login_correcto_y_logout(self):
        respuesta = self.client.post(reverse('login'), {'username': 'vendedor', 'password': 'clave1234'})
        self.assertRedirects(respuesta, reverse('videojuego_lista'))
        self.assertEqual(self.client.get(reverse('videojuego_crear')).status_code, 200)

        self.client.post(reverse('logout'))
        self.assertEqual(self.client.get(reverse('videojuego_crear')).status_code, 302)

    def test_login_incorrecto_muestra_error(self):
        respuesta = self.client.post(reverse('login'), {'username': 'vendedor', 'password': 'mala'})
        self.assertContains(respuesta, 'Usuario o contraseña incorrectos')

    def test_con_sesion_se_puede_crear(self):
        self.client.login(username='vendedor', password='clave1234')
        self.client.post(reverse('videojuego_crear'), DATOS_FORM)
        self.assertTrue(Videojuego.objects.filter(titulo='Celeste').exists())
