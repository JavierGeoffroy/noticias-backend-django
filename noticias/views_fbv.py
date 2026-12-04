"""Vistas basadas en funciones (FBV) con respuesta JSON.

Ofrecen el CRUD completo de las mismas 13 entidades que las CBV de
`views_cbv.py`, pero escrito con funciones. Dos funciones atienden todo:

  /fbv/<entidad>/        -> coleccion_fbv:  GET (listar) y POST (crear)
  /fbv/<entidad>/<pk>/   -> objeto_fbv:     GET, PUT, PATCH y DELETE

Acceso (igual que en las CBV):
  * GET: segun la entidad ('publico', 'autenticado' o 'staff').
  * POST, PUT, PATCH: usuario autenticado (401 si no hay sesion).
  * DELETE: solo staff (403 si no lo es).
"""
import json

from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db.models import ProtectedError
from django.http import JsonResponse, QueryDict

from .views_cbv import ENTIDADES, METODOS_ESCRITURA

POR_PAGINA = 20


def _respuesta(detalle, estado):
    return JsonResponse({'detail': detalle}, status=estado)


def _metodo_no_permitido(permitidos):
    respuesta = _respuesta(f'Método no permitido. Use: {", ".join(permitidos)}.', 405)
    respuesta['Allow'] = ', '.join(permitidos)
    return respuesta


def _verificar_acceso(request, acceso_lectura):
    """Devuelve una respuesta de error si el usuario no tiene acceso; si lo tiene, None."""
    usuario = request.user
    if request.method in METODOS_ESCRITURA:
        if not usuario.is_authenticated:
            return _respuesta('Debe iniciar sesión.', 401)
        if (request.method == 'DELETE' or acceso_lectura == 'staff') and not usuario.is_staff:
            return _respuesta('Permiso denegado: se requiere ser staff.', 403)
    else:
        if acceso_lectura != 'publico' and not usuario.is_authenticated:
            return _respuesta('Debe iniciar sesión.', 401)
        if acceso_lectura == 'staff' and not usuario.is_staff:
            return _respuesta('Permiso denegado: se requiere ser staff.', 403)
    return None


def _leer_datos(request):
    """Acepta cuerpo JSON o formulario. Devuelve None si el JSON es invalido."""
    tipo = request.content_type or ''
    if tipo.startswith('application/json'):
        try:
            datos = json.loads(request.body or b'{}')
        except json.JSONDecodeError:
            return None
        return datos if isinstance(datos, dict) else None
    if request.method == 'POST':
        return request.POST
    return QueryDict(request.body)


def _serializador(clase, request, *args, **kwargs):
    return clase(*args, context={'request': request}, **kwargs)


def coleccion_fbv(request, entidad):
    """GET /fbv/<entidad>/ lista (paginada). POST /fbv/<entidad>/ crea (201)."""
    configuracion = ENTIDADES.get(entidad)
    if configuracion is None:
        return _respuesta('Entidad no encontrada.', 404)
    modelo, clase_serializer, acceso = configuracion

    if request.method not in ('GET', 'POST'):
        return _metodo_no_permitido(['GET', 'POST'])
    error = _verificar_acceso(request, acceso)
    if error:
        return error

    if request.method == 'GET':
        consulta = modelo.objects.all()
        if not consulta.ordered:
            consulta = consulta.order_by('pk')
        paginador = Paginator(consulta, POR_PAGINA)
        try:
            pagina = paginador.page(request.GET.get('page', 1))
        except (PageNotAnInteger, EmptyPage):
            return _respuesta('Página no encontrada.', 404)
        datos = _serializador(clase_serializer, request, pagina.object_list, many=True).data
        return JsonResponse({
            'count': paginador.count,
            'page': pagina.number,
            'num_pages': paginador.num_pages,
            'results': datos,
        })

    # POST: crear
    datos = _leer_datos(request)
    if datos is None:
        return _respuesta('El cuerpo de la solicitud no es un JSON válido.', 400)
    serializador = _serializador(clase_serializer, request, data=datos)
    if not serializador.is_valid():
        return JsonResponse(serializador.errors, status=400)
    serializador.save()
    return JsonResponse(serializador.data, status=201)


def objeto_fbv(request, entidad, pk):
    """GET detalle, PUT (reemplazo), PATCH (parcial) y DELETE de /fbv/<entidad>/<pk>/."""
    configuracion = ENTIDADES.get(entidad)
    if configuracion is None:
        return _respuesta('Entidad no encontrada.', 404)
    modelo, clase_serializer, acceso = configuracion

    if request.method not in ('GET', 'PUT', 'PATCH', 'DELETE'):
        return _metodo_no_permitido(['GET', 'PUT', 'PATCH', 'DELETE'])
    error = _verificar_acceso(request, acceso)
    if error:
        return error

    objeto = modelo.objects.filter(pk=pk).first()
    if objeto is None:
        return _respuesta('No encontrado.', 404)

    if request.method == 'GET':
        return JsonResponse(_serializador(clase_serializer, request, objeto).data)

    if request.method == 'DELETE':
        try:
            objeto.delete()
        except ProtectedError:
            return _respuesta('No se puede eliminar: otros registros dependen de este objeto.', 409)
        return JsonResponse({}, status=204)

    # PUT / PATCH: actualizar
    datos = _leer_datos(request)
    if datos is None:
        return _respuesta('El cuerpo de la solicitud no es un JSON válido.', 400)
    serializador = _serializador(clase_serializer, request, objeto, data=datos,
                                 partial=(request.method == 'PATCH'))
    if not serializador.is_valid():
        return JsonResponse(serializador.errors, status=400)
    serializador.save()
    return JsonResponse(serializador.data)
