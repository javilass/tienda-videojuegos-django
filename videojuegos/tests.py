"""
PRUEBAS AUTOMÁTICAS.

Se ejecutan con:   python manage.py test videojuegos
(sin XAMPP:        USAR_SQLITE=1 python manage.py test videojuegos)

Django crea una base de datos de prueba vacía, corre cada prueba y la borra al final,
así que no toca los datos reales.
"""
from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from .models import Videojuego


def crear_juego(**extra):
    datos = dict(titulo='Halo Infinite', plataforma='XBOX', genero='SHOOTER', precio=39990,
                 stock=5, anio_lanzamiento=2021, clasificacion='M')
    datos.update(extra)
    return Videojuego.objects.create(**datos)


def crear_usuario(nombre, admin=False):
    """Crea un usuario. Con admin=True lo agrega al grupo Administrador (Punto 4)."""
    usuario = User.objects.create_user(nombre, password='clave1234')
    if admin:
        usuario.groups.add(Group.objects.get(name='Administrador'))
    return usuario


DATOS_FORM = {'titulo': 'Celeste', 'plataforma': 'PC', 'genero': 'AVENTURA', 'precio': 9990,
              'stock': 3, 'anio_lanzamiento': 2018, 'clasificacion': 'E', 'descripcion': ''}


# ---------------------------------------------------------------
# Punto 1: login web y CRUD protegido
# ---------------------------------------------------------------
class LoginWebTests(TestCase):

    def setUp(self):
        self.usuario = crear_usuario('vendedor', admin=True)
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
        self.usuario = crear_usuario('vendedor', admin=True)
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

    def test_filtro_por_plataforma(self):
        crear_juego(titulo='Mario Kart 8', plataforma='SWITCH', genero='CARRERAS', clasificacion='E')
        datos = self.client.get('/api/videojuegos/?plataforma=SWITCH').json()
        self.assertEqual([j['titulo'] for j in datos], ['Mario Kart 8'])

    def test_crear_sin_token_es_rechazado(self):
        respuesta = self.client.post('/api/videojuegos/', DATOS_FORM)
        self.assertEqual(respuesta.status_code, 401)
        self.assertFalse(Videojuego.objects.filter(titulo='Celeste').exists())

    def test_crud_con_token(self):
        cab = self.cabecera(self.obtener_token())
        # Crear
        respuesta = self.client.post('/api/videojuegos/', DATOS_FORM, **cab)
        self.assertEqual(respuesta.status_code, 201)
        nuevo_id = respuesta.json()['id']
        # Modificar solo el stock (PATCH)
        respuesta = self.client.patch(f'/api/videojuegos/{nuevo_id}/', {'stock': 0},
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
        respuesta = self.client.patch(f'/api/videojuegos/{self.juego.pk}/', {'titulo': 'Otro'},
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
        self.usuario = crear_usuario('vendedor', admin=True)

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


# ---------------------------------------------------------------
# Punto 4: roles Administrador / Trabajador
# ---------------------------------------------------------------
class RolesTests(TestCase):

    def setUp(self):
        self.admin = crear_usuario('jefa', admin=True)
        self.trabajador = crear_usuario('cajero')
        self.juego = crear_juego()

    def token(self, nombre):
        return self.client.post('/api/auth/login/', {'username': nombre, 'password': 'clave1234'}).json()['token']

    # ----- web -----
    def test_trabajador_no_puede_crear_ni_eliminar_en_la_web(self):
        self.client.login(username='cajero', password='clave1234')
        self.assertRedirects(self.client.get(reverse('videojuego_crear')), reverse('videojuego_lista'))
        self.client.post(reverse('videojuego_crear'), DATOS_FORM)
        self.assertFalse(Videojuego.objects.filter(titulo='Celeste').exists())
        self.client.post(reverse('videojuego_eliminar', args=[self.juego.pk]))
        self.assertTrue(Videojuego.objects.filter(pk=self.juego.pk).exists())

    def test_trabajador_edita_stock_pero_no_precio(self):
        self.client.login(username='cajero', password='clave1234')
        datos = dict(DATOS_FORM, titulo=self.juego.titulo, plataforma='XBOX', genero='SHOOTER',
                     anio_lanzamiento=2021, clasificacion='M', precio=1, stock=99)
        self.client.post(reverse('videojuego_editar', args=[self.juego.pk]), datos)
        self.juego.refresh_from_db()
        self.assertEqual(self.juego.stock, 99)        # el stock sí cambió
        self.assertEqual(self.juego.precio, 39990)    # el precio se mantuvo

    def test_admin_puede_eliminar_en_la_web(self):
        self.client.login(username='jefa', password='clave1234')
        self.client.post(reverse('videojuego_eliminar', args=[self.juego.pk]))
        self.assertFalse(Videojuego.objects.filter(pk=self.juego.pk).exists())

    def test_superusuario_cuenta_como_admin(self):
        User.objects.create_superuser('root', password='clave1234')
        self.client.login(username='root', password='clave1234')
        self.assertEqual(self.client.get(reverse('videojuego_crear')).status_code, 200)

    # ----- API -----
    def test_login_api_informa_el_rol(self):
        datos = self.client.post('/api/auth/login/', {'username': 'cajero', 'password': 'clave1234'}).json()
        self.assertEqual(datos['usuario']['rol'], 'Trabajador')

    def test_trabajador_api_no_crea_ni_elimina(self):
        cab = {'HTTP_AUTHORIZATION': f"Token {self.token('cajero')}"}
        self.assertEqual(self.client.post('/api/videojuegos/', DATOS_FORM, **cab).status_code, 403)
        self.assertEqual(self.client.delete(f'/api/videojuegos/{self.juego.pk}/', **cab).status_code, 403)

    def test_trabajador_api_cambia_stock_pero_no_precio(self):
        cab = {'HTTP_AUTHORIZATION': f"Token {self.token('cajero')}", 'content_type': 'application/json'}
        url = f'/api/videojuegos/{self.juego.pk}/'
        self.assertEqual(self.client.patch(url, {'stock': 50}, **cab).status_code, 200)
        respuesta = self.client.patch(url, {'precio': 1}, **cab)
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('precio', respuesta.json())

    def test_admin_api_cambia_precio(self):
        cab = {'HTTP_AUTHORIZATION': f"Token {self.token('jefa')}", 'content_type': 'application/json'}
        respuesta = self.client.patch(f'/api/videojuegos/{self.juego.pk}/', {'precio': 29990}, **cab)
        self.assertEqual(respuesta.status_code, 200)
