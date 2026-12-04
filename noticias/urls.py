from django.contrib.auth import views as auth_views
from django.urls import include, path
from rest_framework import routers

from . import views, views_fbv
from .views_cbv import VISTAS

app_name = "noticias"

# El router crea solo las rutas de lista/detalle de cada ViewSet (API REST).
enrutador = routers.DefaultRouter()
enrutador.register(r'paises', views.PaisViewSet)
enrutador.register(r'roles', views.RolViewSet)
enrutador.register(r'estados', views.EstadoViewSet)
enrutador.register(r'categorias', views.CategoriaViewSet)
enrutador.register(r'etiquetas', views.EtiquetaViewSet)
enrutador.register(r'usuarios', views.UsuarioViewSet)
enrutador.register(r'perfiles', views.PerfilViewSet)
enrutador.register(r'autores', views.AutorViewSet)
enrutador.register(r'articulos', views.ArticuloViewSet)
enrutador.register(r'historial-estados', views.HistorialEstadoViewSet)
enrutador.register(r'comentarios', views.ComentarioViewSet)
enrutador.register(r'lecturas', views.LecturaViewSet)
enrutador.register(r'favoritos', views.FavoritoViewSet)

# Vistas basadas en clases (CBV) con respuesta JSON: /cbv/<entidad>/...
rutas_cbv = []
for ruta, vistas in VISTAS.items():
    rutas_cbv += [
        path(f'{ruta}/', vistas['lista'].as_view(), name=f'{ruta}-lista'),
        path(f'{ruta}/crear/', vistas['crear'].as_view(), name=f'{ruta}-crear'),
        path(f'{ruta}/<int:pk>/', vistas['detalle'].as_view(), name=f'{ruta}-detalle'),
        path(f'{ruta}/<int:pk>/editar/', vistas['editar'].as_view(), name=f'{ruta}-editar'),
        path(f'{ruta}/<int:pk>/eliminar/', vistas['eliminar'].as_view(), name=f'{ruta}-eliminar'),
    ]

urlpatterns = [
    path('', views.bienvenida, name='bienvenida'),
    # Autenticacion y vistas protegidas
    path('login/', auth_views.LoginView.as_view(template_name='noticias/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),
    path('dashboard/administracion/', views.AdministracionView.as_view(), name='administracion'),
    # API REST y CBV JSON
    path('api/', include(enrutador.urls)),
    path('api-auth/', include('rest_framework.urls')),  # login/logout de la API navegable
    path('cbv/', include(rutas_cbv)),
    # Vistas basadas en funciones (FBV) con JSON: /fbv/<entidad>/ y /fbv/<entidad>/<pk>/
    path('fbv/<str:entidad>/', views_fbv.coleccion_fbv, name='fbv-coleccion'),
    path('fbv/<str:entidad>/<int:pk>/', views_fbv.objeto_fbv, name='fbv-objeto'),
]
