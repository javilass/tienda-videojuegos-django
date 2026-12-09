"""
(Punto 4) Migración de DATOS: no cambia tablas, crea el grupo "Administrador".
Así, al correr "python manage.py migrate", el grupo ya existe en cualquier PC.
"""
from django.db import migrations


def crear_grupo(apps, schema_editor):
    Group = apps.get_model('auth', 'Group')
    Group.objects.get_or_create(name='Administrador')


def borrar_grupo(apps, schema_editor):
    Group = apps.get_model('auth', 'Group')
    Group.objects.filter(name='Administrador').delete()


class Migration(migrations.Migration):

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
        ('videojuegos', '0002_videojuego_creado_por'),
    ]

    operations = [
        migrations.RunPython(crear_grupo, borrar_grupo),
    ]
