"""Pruebas de la API REST, las CBV JSON y el control de acceso.

Ejecutar con:  python manage.py test
"""
import json

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Articulo, Autor, Categoria, Estado, HistorialEstado, Perfil, Rol


class BaseTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = User.objects.create_user('admin1', password='clave-segura-123', is_staff=True)
        cls.normal = User.objects.create_user('lector1', password='clave-segura-123')
        cls.rol_admin = Rol.objects.create(nombre='Administrador')
        cls.rol_autor = Rol.objects.create(nombre='Autor')
        cls.estado_borrador = Estado.objects.create(nombre='Borrador')
        cls.estado_publicado = Estado.objects.create(nombre='Publicado', visible_publicamente=True)
        cls.categoria = Categoria.objects.create(nombre='Política')
        perfil = Perfil.objects.create(usuario=cls.staff, rol=cls.rol_admin)
        cls.autor = Autor.objects.create(perfil=perfil, seudonimo='Redacción')
        cls.articulo = Articulo.objects.create(
            titulo='Primer artículo', contenido='Texto', autor=cls.autor,
            categoria=cls.categoria, estado=cls.estado_borrador,
        )

    def datos_articulo(self, **extra):
        datos = {'titulo': 'Nuevo', 'contenido': 'Cuerpo', 'autor': self.autor.pk,
                 'categoria': self.categoria.pk, 'estado': self.estado_borrador.pk}
        datos.update(extra)
        return datos


class ApiRestTests(BaseTest):
    def test_get_lista_es_publico(self):
        r = self.client.get('/api/articulos/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['count'], 1)

    def test_get_detalle(self):
        r = self.client.get(f'/api/articulos/{self.articulo.pk}/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['titulo'], 'Primer artículo')

    def test_post_sin_sesion_es_rechazado(self):
        r = self.client.post('/api/categorias/', {'nombre': 'Deportes'})
        self.assertIn(r.status_code, (401, 403))
        self.assertFalse(Categoria.objects.filter(nombre='Deportes').exists())

    def test_post_con_sesion_crea_201(self):
        self.client.force_login(self.normal)
        r = self.client.post('/api/categorias/', {'nombre': 'Deportes'})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()['slug'], 'deportes')

    def test_post_articulo_registra_historial(self):
        self.client.force_login(self.staff)
        r = self.client.post('/api/articulos/', self.datos_articulo(), content_type='application/json')
        self.assertEqual(r.status_code, 201)
        self.assertEqual(HistorialEstado.objects.filter(articulo_id=r.json()['id']).count(), 1)

    def test_put_y_patch(self):
        self.client.force_login(self.normal)
        url = f'/api/articulos/{self.articulo.pk}/'
        r = self.client.put(url, self.datos_articulo(titulo='Editado'), content_type='application/json')
        self.assertEqual(r.status_code, 200)
        r = self.client.patch(url, {'resumen': 'Breve'}, content_type='application/json')
        self.assertEqual(r.status_code, 200)
        self.articulo.refresh_from_db()
        self.assertEqual((self.articulo.titulo, self.articulo.resumen), ('Editado', 'Breve'))

    def test_patch_estado_registra_historial(self):
        self.client.force_login(self.staff)
        self.client.patch(f'/api/articulos/{self.articulo.pk}/', {'estado': self.estado_publicado.pk},
                          content_type='application/json')
        h = HistorialEstado.objects.get(articulo=self.articulo)
        self.assertEqual(h.usuario, self.staff)

    def test_delete_solo_staff(self):
        url = f'/api/categorias/{self.categoria.pk}/'
        self.assertIn(self.client.delete(url).status_code, (401, 403))
        self.client.force_login(self.normal)
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.client.force_login(self.staff)
        nueva = Categoria.objects.create(nombre='Temporal')
        self.assertEqual(self.client.delete(f'/api/categorias/{nueva.pk}/').status_code, 204)

    def test_usuarios_solo_staff(self):
        self.assertIn(self.client.get('/api/usuarios/').status_code, (401, 403))
        self.client.force_login(self.normal)
        self.assertEqual(self.client.get('/api/usuarios/').status_code, 403)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get('/api/usuarios/').status_code, 200)

    def test_basic_auth(self):
        import base64
        cred = base64.b64encode(b'lector1:clave-segura-123').decode()
        r = self.client.post('/api/categorias/', {'nombre': 'Cultura'}, HTTP_AUTHORIZATION=f'Basic {cred}')
        self.assertEqual(r.status_code, 201)


class CbvJsonTests(BaseTest):
    def test_list_view(self):
        r = self.client.get('/cbv/articulos/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r['Content-Type'], 'application/json')
        self.assertEqual(r.json()['results'][0]['titulo'], 'Primer artículo')

    def test_detail_view_y_404_json(self):
        self.assertEqual(self.client.get(f'/cbv/articulos/{self.articulo.pk}/').json()['id'], self.articulo.pk)
        r = self.client.get('/cbv/articulos/9999/')
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r['Content-Type'], 'application/json')

    def test_create_view(self):
        self.client.force_login(self.normal)
        r = self.client.post('/cbv/categorias/crear/', json.dumps({'nombre': 'Ciencia'}),
                             content_type='application/json')
        self.assertEqual(r.status_code, 201)
        self.assertTrue(Categoria.objects.filter(nombre='Ciencia').exists())

    def test_create_requiere_sesion_y_valida(self):
        r = self.client.post('/cbv/categorias/crear/', json.dumps({'nombre': 'X'}), content_type='application/json')
        self.assertEqual(r.status_code, 401)
        self.client.force_login(self.normal)
        r = self.client.post('/cbv/categorias/crear/', json.dumps({}), content_type='application/json')
        self.assertEqual(r.status_code, 400)
        r = self.client.post('/cbv/categorias/crear/', '{no es json', content_type='application/json')
        self.assertEqual(r.status_code, 400)

    def test_update_view_put_patch(self):
        self.client.force_login(self.normal)
        url = f'/cbv/articulos/{self.articulo.pk}/editar/'
        r = self.client.put(url, json.dumps(self.datos_articulo(titulo='Con PUT')), content_type='application/json')
        self.assertEqual(r.status_code, 200)
        r = self.client.patch(url, json.dumps({'resumen': 'Con PATCH'}), content_type='application/json')
        self.assertEqual(r.json()['resumen'], 'Con PATCH')

    def test_delete_view(self):
        nueva = Categoria.objects.create(nombre='Borrable')
        url = f'/cbv/categorias/{nueva.pk}/eliminar/'
        self.assertEqual(self.client.delete(url).status_code, 401)
        self.client.force_login(self.normal)
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertFalse(Categoria.objects.filter(pk=nueva.pk).exists())

    def test_delete_protegido_devuelve_409(self):
        self.client.force_login(self.staff)
        r = self.client.delete(f'/cbv/categorias/{self.categoria.pk}/eliminar/')
        self.assertEqual(r.status_code, 409)

    def test_entidades_privadas(self):
        self.assertEqual(self.client.get('/cbv/usuarios/').status_code, 401)
        self.client.force_login(self.normal)
        self.assertEqual(self.client.get('/cbv/usuarios/').status_code, 403)
        self.assertEqual(self.client.get('/cbv/perfiles/').status_code, 200)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get('/cbv/usuarios/').status_code, 200)

    def test_las_13_entidades_responden(self):
        self.client.force_login(self.staff)
        from .views_cbv import ENTIDADES
        self.assertEqual(len(ENTIDADES), 13)
        for ruta in ENTIDADES:
            self.assertEqual(self.client.get(f'/cbv/{ruta}/').status_code, 200, ruta)


class FbvJsonTests(BaseTest):
    def test_lista_y_detalle(self):
        r = self.client.get('/fbv/articulos/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r['Content-Type'], 'application/json')
        self.assertEqual(r.json()['count'], 1)
        r = self.client.get(f'/fbv/articulos/{self.articulo.pk}/')
        self.assertEqual(r.json()['titulo'], 'Primer artículo')

    def test_errores_404_json(self):
        self.assertEqual(self.client.get('/fbv/articulos/9999/').status_code, 404)
        self.assertEqual(self.client.get('/fbv/inexistente/').status_code, 404)
        self.assertEqual(self.client.get('/fbv/articulos/?page=99').status_code, 404)

    def test_post_requiere_sesion_y_crea(self):
        cuerpo = json.dumps({'nombre': 'Ciencia'})
        self.assertEqual(self.client.post('/fbv/categorias/', cuerpo, content_type='application/json').status_code, 401)
        self.client.force_login(self.normal)
        r = self.client.post('/fbv/categorias/', cuerpo, content_type='application/json')
        self.assertEqual(r.status_code, 201)
        self.assertEqual(self.client.post('/fbv/categorias/', '{mal', content_type='application/json').status_code, 400)
        self.assertEqual(self.client.post('/fbv/categorias/', '{}', content_type='application/json').status_code, 400)

    def test_put_y_patch(self):
        self.client.force_login(self.normal)
        url = f'/fbv/articulos/{self.articulo.pk}/'
        r = self.client.put(url, json.dumps(self.datos_articulo(titulo='Con PUT')), content_type='application/json')
        self.assertEqual(r.status_code, 200)
        r = self.client.patch(url, json.dumps({'resumen': 'Con PATCH'}), content_type='application/json')
        self.assertEqual(r.json()['resumen'], 'Con PATCH')

    def test_delete_solo_staff(self):
        nueva = Categoria.objects.create(nombre='Borrable')
        url = f'/fbv/categorias/{nueva.pk}/'
        self.assertEqual(self.client.delete(url).status_code, 401)
        self.client.force_login(self.normal)
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.delete(url).status_code, 204)

    def test_delete_protegido_409_y_metodo_no_permitido(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.delete(f'/fbv/categorias/{self.categoria.pk}/').status_code, 409)
        self.assertEqual(self.client.put('/fbv/categorias/', '{}', content_type='application/json').status_code, 405)

    def test_entidades_privadas(self):
        self.assertEqual(self.client.get('/fbv/usuarios/').status_code, 401)
        self.client.force_login(self.normal)
        self.assertEqual(self.client.get('/fbv/usuarios/').status_code, 403)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get('/fbv/usuarios/').status_code, 200)

    def test_las_13_entidades_responden(self):
        from .views_cbv import ENTIDADES
        self.client.force_login(self.staff)
        for ruta in ENTIDADES:
            self.assertEqual(self.client.get(f'/fbv/{ruta}/').status_code, 200, ruta)


class AutenticacionTests(BaseTest):
    def test_login_get_200(self):
        self.assertEqual(self.client.get('/login/').status_code, 200)

    def test_login_post_redirige_302_al_dashboard(self):
        r = self.client.post('/login/', {'username': 'lector1', 'password': 'clave-segura-123'})
        self.assertRedirects(r, '/dashboard/', fetch_redirect_response=False)

    def test_login_incorrecto(self):
        r = self.client.post('/login/', {'username': 'lector1', 'password': 'mala'})
        self.assertEqual(r.status_code, 200)

    def test_dashboard_protegido(self):
        r = self.client.get('/dashboard/')
        self.assertRedirects(r, '/login/?next=/dashboard/', fetch_redirect_response=False)
        self.client.force_login(self.normal)
        self.assertEqual(self.client.get('/dashboard/').status_code, 200)

    def test_administracion_solo_staff(self):
        self.assertEqual(self.client.get('/dashboard/administracion/').status_code, 302)
        self.client.force_login(self.normal)
        self.assertEqual(self.client.get('/dashboard/administracion/').status_code, 403)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get('/dashboard/administracion/').status_code, 200)

    def test_logout(self):
        self.client.force_login(self.normal)
        r = self.client.post('/logout/')
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.client.get('/dashboard/').status_code, 302)
