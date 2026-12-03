from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from django.views.generic import TemplateView
from rest_framework import viewsets
from rest_framework.permissions import IsAdminUser, IsAuthenticated

from .models import (
    Articulo, Autor, Categoria, Comentario, Estado, Etiqueta, Favorito,
    HistorialEstado, Lectura, Pais, Perfil, Rol,
)
from .permissions import LecturaPublicaEscrituraAutenticada
from .serializers import (
    ArticuloSerializer, AutorSerializer, CategoriaSerializer, ComentarioSerializer,
    EstadoSerializer, EtiquetaSerializer, FavoritoSerializer, HistorialEstadoSerializer,
    LecturaSerializer, PaisSerializer, PerfilSerializer, RolSerializer, UsuarioSerializer,
)


# --------------------------------------------------------- Pagina de inicio

def bienvenida(request):
    return render(request, 'noticias/bienvenida.html')


# ------------------------------------------- Vistas protegidas (autenticacion)

class DashboardView(LoginRequiredMixin, TemplateView):
    """Panel para usuarios con sesion iniciada; sin sesion redirige a /login/."""
    template_name = 'noticias/dashboard.html'

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto.update({
            'total_articulos': Articulo.objects.count(),
            'total_categorias': Categoria.objects.count(),
            'total_autores': Autor.objects.count(),
            'total_comentarios': Comentario.objects.count(),
        })
        return contexto


class AdministracionView(LoginRequiredMixin, UserPassesTestMixin, TemplateView):
    """Zona solo para staff: sin sesion va a /login/; usuario normal recibe 403."""
    template_name = 'noticias/administracion.html'

    def test_func(self):
        return self.request.user.is_staff

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            raise PermissionDenied('Esta zona es solo para el personal del medio.')
        return super().handle_no_permission()


# ------------------------------------------------------ API REST (CRUD completo)
# Cada ModelViewSet entrega list, retrieve, create, update (PUT),
# partial_update (PATCH) y destroy (DELETE) sin escribir cada metodo a mano.

class PaisViewSet(viewsets.ModelViewSet):
    queryset = Pais.objects.all()
    serializer_class = PaisSerializer


class RolViewSet(viewsets.ModelViewSet):
    queryset = Rol.objects.all()
    serializer_class = RolSerializer


class EstadoViewSet(viewsets.ModelViewSet):
    queryset = Estado.objects.all()
    serializer_class = EstadoSerializer


class CategoriaViewSet(viewsets.ModelViewSet):
    queryset = Categoria.objects.all()
    serializer_class = CategoriaSerializer


class EtiquetaViewSet(viewsets.ModelViewSet):
    queryset = Etiqueta.objects.all()
    serializer_class = EtiquetaSerializer


class UsuarioViewSet(viewsets.ModelViewSet):
    # Datos personales: solo el staff puede listar, crear o modificar usuarios.
    permission_classes = [IsAdminUser]
    queryset = User.objects.order_by('id')
    serializer_class = UsuarioSerializer


class PerfilViewSet(viewsets.ModelViewSet):
    # Incluye telefono (dato privado): requiere sesion; borrar solo staff.
    permission_classes = [IsAuthenticated, LecturaPublicaEscrituraAutenticada]
    queryset = Perfil.objects.select_related('usuario', 'rol', 'pais')
    serializer_class = PerfilSerializer


class AutorViewSet(viewsets.ModelViewSet):
    queryset = Autor.objects.select_related('perfil__usuario')
    serializer_class = AutorSerializer


class ArticuloViewSet(viewsets.ModelViewSet):
    queryset = Articulo.objects.select_related('autor', 'categoria', 'estado').prefetch_related('etiquetas')
    serializer_class = ArticuloSerializer
    # La auditoria en HistorialEstado se registra dentro de ArticuloSerializer.


class HistorialEstadoViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, LecturaPublicaEscrituraAutenticada]
    queryset = HistorialEstado.objects.all()
    serializer_class = HistorialEstadoSerializer


class ComentarioViewSet(viewsets.ModelViewSet):
    queryset = Comentario.objects.all()
    serializer_class = ComentarioSerializer


class LecturaViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, LecturaPublicaEscrituraAutenticada]
    queryset = Lectura.objects.all()
    serializer_class = LecturaSerializer


class FavoritoViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, LecturaPublicaEscrituraAutenticada]
    queryset = Favorito.objects.all()
    serializer_class = FavoritoSerializer
