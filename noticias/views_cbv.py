"""Vistas basadas en clases (CBV) que responden en formato JSON.

Usan las vistas genericas de Django (ListView, DetailView, CreateView,
UpdateView y DeleteView) para las 13 entidades del sistema. Reutilizan los
serializers de la API para validar y convertir a JSON, de modo que ambas
interfaces aplican las mismas reglas de negocio.

Acceso:
  * GET: segun la entidad ('publico', 'autenticado' o 'staff').
  * POST, PUT, PATCH: usuario autenticado (401 si no hay sesion).
  * DELETE: solo staff (403 si no lo es).
"""
import json

from django.db.models import ProtectedError
from django.http import Http404, JsonResponse, QueryDict
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from . import serializers as ser
from .models import (
    Articulo, Autor, Categoria, Comentario, Estado, Etiqueta, Favorito,
    HistorialEstado, Lectura, Pais, Perfil, Rol, User,
)

METODOS_ESCRITURA = ('POST', 'PUT', 'PATCH', 'DELETE')


class JSONMixin:
    """Comportamiento comun: control de acceso, errores en JSON y serializacion."""
    serializer_class = None
    acceso_lectura = 'publico'  # 'publico' | 'autenticado' | 'staff'

    def dispatch(self, request, *args, **kwargs):
        usuario = request.user
        if request.method in METODOS_ESCRITURA:
            if not usuario.is_authenticated:
                return JsonResponse({'detail': 'Debe iniciar sesión.'}, status=401)
            if (request.method == 'DELETE' or self.acceso_lectura == 'staff') and not usuario.is_staff:
                return JsonResponse({'detail': 'Permiso denegado: se requiere ser staff.'}, status=403)
        else:
            if self.acceso_lectura != 'publico' and not usuario.is_authenticated:
                return JsonResponse({'detail': 'Debe iniciar sesión.'}, status=401)
            if self.acceso_lectura == 'staff' and not usuario.is_staff:
                return JsonResponse({'detail': 'Permiso denegado: se requiere ser staff.'}, status=403)
        try:
            return super().dispatch(request, *args, **kwargs)
        except Http404:
            return JsonResponse({'detail': 'No encontrado.'}, status=404)

    def serializar(self, instancia=None, **kwargs):
        return self.serializer_class(instancia, context={'request': self.request}, **kwargs)

    def leer_datos(self):
        """Acepta cuerpo JSON o formulario (x-www-form-urlencoded / multipart)."""
        tipo = self.request.content_type or ''
        if tipo.startswith('application/json'):
            try:
                datos = json.loads(self.request.body or b'{}')
            except json.JSONDecodeError:
                return None
            return datos if isinstance(datos, dict) else None
        if self.request.method == 'POST':
            return self.request.POST
        return QueryDict(self.request.body)

    @staticmethod
    def json_invalido():
        return JsonResponse({'detail': 'El cuerpo de la solicitud no es un JSON válido.'}, status=400)


class ListaJSON(JSONMixin, ListView):
    """GET /cbv/<entidad>/ -> coleccion paginada."""
    paginate_by = 20

    def get_queryset(self):
        consulta = super().get_queryset()
        return consulta if consulta.ordered else consulta.order_by('pk')

    def get(self, request, *args, **kwargs):
        pagina = self.paginate_queryset(self.get_queryset(), self.paginate_by)[1]
        datos = self.serializar(pagina.object_list, many=True).data
        return JsonResponse({
            'count': pagina.paginator.count,
            'page': pagina.number,
            'num_pages': pagina.paginator.num_pages,
            'results': datos,
        })


class DetalleJSON(JSONMixin, DetailView):
    """GET /cbv/<entidad>/<pk>/ -> un objeto por identificador."""

    def get(self, request, *args, **kwargs):
        return JsonResponse(self.serializar(self.get_object()).data)


class CrearJSON(JSONMixin, CreateView):
    """POST /cbv/<entidad>/crear/ -> crea un objeto (201)."""

    def get(self, request, *args, **kwargs):
        campos = {n: type(c).__name__ for n, c in self.serializar().fields.items() if not c.read_only}
        return JsonResponse({'detail': 'Envíe estos campos por POST.', 'campos': campos})

    def post(self, request, *args, **kwargs):
        datos = self.leer_datos()
        if datos is None:
            return self.json_invalido()
        serializador = self.serializar(data=datos)
        if not serializador.is_valid():
            return JsonResponse(serializador.errors, status=400)
        serializador.save()
        return JsonResponse(serializador.data, status=201)


class EditarJSON(JSONMixin, UpdateView):
    """PUT (reemplazo completo) y PATCH (parcial) en /cbv/<entidad>/<pk>/editar/."""

    def get(self, request, *args, **kwargs):
        return JsonResponse(self.serializar(self.get_object()).data)

    def _actualizar(self, parcial):
        datos = self.leer_datos()
        if datos is None:
            return self.json_invalido()
        serializador = self.serializar(self.get_object(), data=datos, partial=parcial)
        if not serializador.is_valid():
            return JsonResponse(serializador.errors, status=400)
        serializador.save()
        return JsonResponse(serializador.data)

    def put(self, request, *args, **kwargs):
        return self._actualizar(parcial=False)

    def patch(self, request, *args, **kwargs):
        return self._actualizar(parcial=True)

    post = put  # permite enviar el cambio tambien desde un formulario


class EliminarJSON(JSONMixin, DeleteView):
    """DELETE /cbv/<entidad>/<pk>/eliminar/ -> 204 sin contenido."""

    def get(self, request, *args, **kwargs):
        return JsonResponse({'detail': 'Use el método DELETE para eliminar este objeto.'})

    def delete(self, request, *args, **kwargs):
        objeto = self.get_object()
        try:
            objeto.delete()
        except ProtectedError:
            return JsonResponse(
                {'detail': 'No se puede eliminar: otros registros dependen de este objeto.'}, status=409,
            )
        return JsonResponse({}, status=204)

    post = delete


def crear_vistas(modelo, serializador, acceso_lectura='publico'):
    """Crea las 5 CBV de una entidad a partir de su modelo y su serializer."""
    nombre = modelo.__name__
    atributos = {'model': modelo, 'serializer_class': serializador, 'acceso_lectura': acceso_lectura}
    return {
        'lista': type(f'{nombre}ListView', (ListaJSON,), atributos),
        'detalle': type(f'{nombre}DetailView', (DetalleJSON,), atributos),
        'crear': type(f'{nombre}CreateView', (CrearJSON,), atributos),
        'editar': type(f'{nombre}UpdateView', (EditarJSON,), atributos),
        'eliminar': type(f'{nombre}DeleteView', (EliminarJSON,), atributos),
    }


# ruta -> (modelo, serializer, quien puede leer)
ENTIDADES = {
    'paises': (Pais, ser.PaisSerializer, 'publico'),
    'roles': (Rol, ser.RolSerializer, 'publico'),
    'estados': (Estado, ser.EstadoSerializer, 'publico'),
    'categorias': (Categoria, ser.CategoriaSerializer, 'publico'),
    'etiquetas': (Etiqueta, ser.EtiquetaSerializer, 'publico'),
    'usuarios': (User, ser.UsuarioSerializer, 'staff'),            # datos personales
    'perfiles': (Perfil, ser.PerfilSerializer, 'autenticado'),     # incluye telefono
    'autores': (Autor, ser.AutorSerializer, 'publico'),
    'articulos': (Articulo, ser.ArticuloSerializer, 'publico'),
    'historial-estados': (HistorialEstado, ser.HistorialEstadoSerializer, 'autenticado'),
    'comentarios': (Comentario, ser.ComentarioSerializer, 'publico'),
    'lecturas': (Lectura, ser.LecturaSerializer, 'autenticado'),
    'favoritos': (Favorito, ser.FavoritoSerializer, 'autenticado'),
}

VISTAS = {ruta: crear_vistas(m, s, a) for ruta, (m, s, a) in ENTIDADES.items()}
