# Plataforma de Noticias

API REST en Django para la gestión de publicaciones periodísticas: artículos, categorías, autores, lectores, comentarios e indicadores de lectura.

## Tecnologías
- Python 3.14, Django 5.2 LTS y Django REST Framework
- MySQL 8.0 con el driver `mysqlclient`
- `python-decouple` para leer la configuración desde el archivo `.env`

## Instalación
1. `git clone https://github.com/JavierGeoffroy/noticias-backend-django.git`
2. `cd noticias-backend-django`
3. `py -m venv .venv`
4. `.venv\Scripts\Activate.ps1`
5. `pip install -r requirements.txt`
6. Ejecutar como administrador (root) en MySQL, **en orden**, los tres scripts de la carpeta `sql/` (por ejemplo desde MySQL Workbench):
   1. `sql/01_crear_base_datos.sql`: crea la base `noticias_db`.
   2. `sql/02_crear_usuario.sql`: crea el usuario `noticias_user`.
   3. `sql/03_asignar_permisos.sql`: asigna los permisos del usuario.
7. El archivo `.env` ya está incluido en el repositorio con la configuración de conexión y la `SECRET_KEY`.
8. `python manage.py migrate`
9. `python manage.py loaddata pais rol estado categoria etiqueta`
10. `python manage.py createsuperuser`
11. `python manage.py test` (opcional)
12. `python manage.py runserver --insecure`

`--insecure` hace que el admin y la API se vean con estilos aunque `DEBUG=False`.

## Rutas principales

| Ruta | Descripción | Acceso |
|------|-------------|--------|
| `/` | Página de bienvenida | Público |
| `/login/` | Inicio de sesión (POST correcto responde 302 a `/dashboard/`) | Público |
| `/logout/` | Cierre de sesión (POST) | Sesión |
| `/dashboard/` | Panel con indicadores | Requiere sesión (si no, redirige a `/login/`) |
| `/dashboard/administracion/` | Zona de administración | Solo staff (403 para otros usuarios) |
| `/api/` | API REST (DRF) con 13 endpoints: `paises`, `roles`, `estados`, `categorias`, `etiquetas`, `usuarios`, `perfiles`, `autores`, `articulos`, `historial-estados`, `comentarios`, `lecturas`, `favoritos` | Ver permisos |
| `/cbv/<entidad>/` | Vistas basadas en clases con respuesta JSON (mismas 13 entidades) | Ver permisos |
| `/fbv/<entidad>/` | Vistas basadas en funciones con respuesta JSON (mismas 13 entidades) | Ver permisos |
| `/admin/` | Administrador de Django | Staff |

Cualquier otra ruta muestra la página 404 personalizada.

## API REST

Cada endpoint `/api/<entidad>/` y `/api/<entidad>/<id>/` soporta:

| Método | Ruta | Acción | Respuesta |
|--------|------|--------|-----------|
| GET | `/api/articulos/` | Listar (paginado) | 200 |
| GET | `/api/articulos/1/` | Obtener por identificador | 200 / 404 |
| POST | `/api/articulos/` | Crear | 201 / 400 |
| PUT / PATCH | `/api/articulos/1/` | Actualizar completo / parcial | 200 / 400 |
| DELETE | `/api/articulos/1/` | Eliminar | 204 |

## Vistas basadas en clases (CBV) con JSON

Usan `ListView`, `DetailView`, `CreateView`, `UpdateView` y `DeleteView` de Django (`noticias/views_cbv.py`):

| Método | Ruta | Vista |
|--------|------|-------|
| GET | `/cbv/articulos/` | `ListView` |
| GET | `/cbv/articulos/1/` | `DetailView` |
| POST | `/cbv/articulos/crear/` | `CreateView` |
| PUT / PATCH | `/cbv/articulos/1/editar/` | `UpdateView` |
| DELETE | `/cbv/articulos/1/eliminar/` | `DeleteView` |

Las solicitudes de escritura desde un cliente externo (Postman, curl) con sesión requieren el encabezado `X-CSRFToken`. Para las pruebas en navegador, la forma más simple es la API navegable de `/api/`.

## Vistas basadas en funciones (FBV) con JSON

Dos funciones de `noticias/views_fbv.py` atienden el CRUD de las 13 entidades:

| Método | Ruta | Función |
|--------|------|---------|
| GET | `/fbv/articulos/` | `coleccion_fbv` (listar) |
| POST | `/fbv/articulos/` | `coleccion_fbv` (crear) |
| GET | `/fbv/articulos/1/` | `objeto_fbv` (detalle) |
| PUT / PATCH | `/fbv/articulos/1/` | `objeto_fbv` (actualizar) |
| DELETE | `/fbv/articulos/1/` | `objeto_fbv` (eliminar) |

Tienen las mismas reglas de acceso y los mismos códigos de respuesta que las CBV.

## Autenticación y control de acceso

- Leer (GET): público, salvo `usuarios` (solo staff), y `perfiles`, `historial-estados`, `lecturas` y `favoritos` (requieren sesión).
- Crear y modificar (POST, PUT, PATCH): usuario autenticado (401/403 si no hay sesión).
- Eliminar (DELETE): solo staff (403 para usuarios normales).
- Autenticación por sesión de Django (`/login/` o `/api-auth/login/`) y Basic Auth para Postman/curl.

## Pruebas

`python manage.py test` ejecuta 33 pruebas de la API, las CBV, las FBV y el control de acceso. El script `03_asignar_permisos.sql` ya da permiso para crear la base temporal de pruebas.

## Estructura
- `noticias_core/`: configuración del proyecto (settings y urls)
- `noticias/`: app con `models.py`, `serializers.py`, `views.py`, `views_cbv.py`, `views_fbv.py`, `permissions.py`, `urls.py`, `admin.py`, `fixtures/` y `migrations/`
- `sql/`: tres scripts (base de datos, usuario de la aplicación y permisos)
- `docs/GUIA_EVIDENCIAS.md`: guía para tomar las capturas de la evaluación
