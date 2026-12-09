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


# ---------------------------------------------------------------
# Punto 2: API REST con token
# ---------------------------------------------------------------
class ApiTests(TestCase):

    def setUp(self):
        self.usuario = User.objects.create_user('vendedor', password='clave1234')
        self.juego = crear_juego()

    def obtener_token(self):
        respuesta = self.client.post('/api/auth/login/', {'username': 'vendedor', 'password': 'clave1234'})
        return respuesta.json()['token']

    def cabecera(self, token):
        return {'HTTP_AUTHORIZATION': f'Token {token}'}

    def test_login_api_entrega_token(self):
        respuesta = self.client.post('/api/auth/login/', {'username': 'vendedor', 'password': 'clave1234'})
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn('token', respuesta.json())

    def test_login_api_incorrecto(self):
        respuesta = self.client.post('/api/auth/login/', {'username': 'vendedor', 'password': 'mala'})
        self.assertEqual(respuesta.status_code, 400)
        self.assertNotIn('token', respuesta.json())

    def test_listar_y_detalle_son_publicos(self):
        respuesta = self.client.get('/api/videojuegos/')
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json()[0]['titulo'], 'Halo Infinite')
        self.assertEqual(self.client.get(f'/api/videojuegos/{self.juego.pk}/').status_code, 200)

    def test_crear_sin_token_es_rechazado(self):
        respuesta = self.client.post('/api/videojuegos/', DATOS_FORM)
        self.assertEqual(respuesta.status_code, 401)
        self.assertFalse(Videojuego.objects.filter(titulo='Celeste').exists())

    def test_patch_no_esta_permitido(self):
        cab = self.cabecera(self.obtener_token())
        respuesta = self.client.patch(f'/api/videojuegos/{self.juego.pk}/', {'stock': 1},
                                      content_type='application/json', **cab)
        self.assertEqual(respuesta.status_code, 405)

    def test_id_inexistente_responde_404(self):
        self.assertEqual(self.client.get('/api/videojuegos/9999/').status_code, 404)

    def test_crud_con_token(self):
        cab = self.cabecera(self.obtener_token())
        # Crear
        respuesta = self.client.post('/api/videojuegos/', DATOS_FORM, **cab)
        self.assertEqual(respuesta.status_code, 201)
        nuevo_id = respuesta.json()['id']
        # Modificar (PUT: se envían todos los campos)
        respuesta = self.client.put(f'/api/videojuegos/{nuevo_id}/', dict(DATOS_FORM, stock=0),
                                    content_type='application/json', **cab)
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(respuesta.json()['disponible'])
        # Eliminar
        respuesta = self.client.delete(f'/api/videojuegos/{nuevo_id}/', **cab)
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(Videojuego.objects.filter(pk=nuevo_id).exists())

    def test_api_aplica_las_validaciones(self):
        cab = self.cabecera(self.obtener_token())
        malos = dict(DATOS_FORM, precio=0, anio_lanzamiento=1960)
        respuesta = self.client.post('/api/videojuegos/', malos, **cab)
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('precio', respuesta.json())
        self.assertIn('anio_lanzamiento', respuesta.json())
        # Juego repetido en la misma plataforma
        repetido = dict(DATOS_FORM, titulo='halo infinite', plataforma='XBOX')
        self.assertEqual(self.client.post('/api/videojuegos/', repetido, **cab).status_code, 400)

    def test_titulo_no_se_puede_modificar(self):
        cab = self.cabecera(self.obtener_token())
        datos = dict(DATOS_FORM, titulo='Otro', plataforma='XBOX')
        respuesta = self.client.put(f'/api/videojuegos/{self.juego.pk}/', datos,
                                    content_type='application/json', **cab)
        self.assertEqual(respuesta.status_code, 400)

    def test_logout_api_invalida_el_token(self):
        token = self.obtener_token()
        self.assertEqual(self.client.post('/api/auth/logout/', **self.cabecera(token)).status_code, 200)
        respuesta = self.client.post('/api/videojuegos/', DATOS_FORM, **self.cabecera(token))
        self.assertEqual(respuesta.status_code, 401)


# ---------------------------------------------------------------
# Punto 3: usuario creador
# ---------------------------------------------------------------
class CreadoPorTests(TestCase):

    def setUp(self):
        self.usuario = User.objects.create_user('vendedor', password='clave1234')

    def test_web_guarda_el_creador(self):
        self.client.login(username='vendedor', password='clave1234')
        self.client.post(reverse('videojuego_crear'), DATOS_FORM)
        self.assertEqual(Videojuego.objects.get(titulo='Celeste').creado_por, self.usuario)

    def test_api_guarda_el_creador_y_no_se_puede_falsificar(self):
        otro = User.objects.create_user('otro', password='clave1234')
        token = self.client.post('/api/auth/login/', {'username': 'vendedor', 'password': 'clave1234'}).json()['token']
        respuesta = self.client.post('/api/videojuegos/', dict(DATOS_FORM, creado_por=otro.pk),
                                     HTTP_AUTHORIZATION=f'Token {token}')
        self.assertEqual(respuesta.json()['creado_por'], 'vendedor')
        self.assertEqual(Videojuego.objects.get(titulo='Celeste').creado_por, self.usuario)

    def test_borrar_usuario_no_borra_sus_juegos(self):
        juego = crear_juego(creado_por=self.usuario)
        self.usuario.delete()
        juego.refresh_from_db()
        self.assertIsNone(juego.creado_por)
