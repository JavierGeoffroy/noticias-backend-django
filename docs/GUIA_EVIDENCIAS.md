# Guía de evidencias - Evaluación 3

Documento único (Word o PDF) con todas las capturas. **Cada captura debe mostrar a la vez**
la barra de direcciones del navegador y, en una segunda imagen, la terminal de Django con la
línea del registro correspondiente. Sin ambas no se considera válida.

Preparación: `python manage.py runserver --insecure` y dejar la terminal visible.
Crear un superusuario (`python manage.py createsuperuser`) y un usuario normal desde `/admin/`.

## 1. API REST (navegador: `http://127.0.0.1:8000/api/...`)

| # | Qué hacer | URL en la barra | Terminal esperada |
|---|-----------|-----------------|-------------------|
| 1 | Listar categorías | `/api/categorias/` | `"GET /api/categorias/ HTTP/1.1" 200` |
| 2 | Crear categoría (formulario inferior, botón POST) | `/api/categorias/` | `"POST /api/categorias/ HTTP/1.1" 201` |
| 3 | Obtener por id | `/api/categorias/1/` | `"GET /api/categorias/1/ HTTP/1.1" 200` |
| 4 | Actualizar (PUT) | `/api/categorias/1/` | `"PUT /api/categorias/1/ HTTP/1.1" 200` |
| 5 | Actualizar parcial (PATCH) | `/api/categorias/1/` | `"PATCH /api/categorias/1/ HTTP/1.1" 200` |
| 6 | Eliminar (botón DELETE; como staff) | `/api/categorias/<id>/` | `"DELETE /api/categorias/<id>/ HTTP/1.1" 204` |

Repetir lo mismo con `/api/articulos/` (crear antes un país, rol, estado, usuario, perfil y autor).
Para poder usar POST/PUT/DELETE inicie sesión en `/api-auth/login/`.

## 2. CBV con JSON (navegador: `/cbv/...`)

| Operación | URL | Terminal esperada |
|-----------|-----|-------------------|
| ListView | `/cbv/articulos/` | `GET /cbv/articulos/ ... 200` |
| DetailView | `/cbv/articulos/1/` | `GET /cbv/articulos/1/ ... 200` |
| CreateView | `/cbv/categorias/crear/` (GET muestra los campos) | `GET ... 200` |
| POST / PUT / PATCH / DELETE | usar Postman o la consola del navegador con `X-CSRFToken` | `POST ... 201`, `PUT ... 200`, `DELETE ... 204` |

Ejemplo desde la consola del navegador (F12) estando logueado en `/login/`:

```js
const csrf = document.cookie.match(/csrftoken=([^;]+)/)[1];
fetch('/cbv/categorias/crear/', {method:'POST', headers:{'Content-Type':'application/json','X-CSRFToken':csrf}, body: JSON.stringify({nombre:'Ciencia'})}).then(r => r.json()).then(console.log);
```

## 2b. FBV con JSON (vistas basadas en funciones)

| Operación | URL | Terminal esperada |
|-----------|-----|-------------------|
| Listar | `/fbv/categorias/` | `GET /fbv/categorias/ ... 200` |
| Detalle | `/fbv/categorias/1/` | `GET /fbv/categorias/1/ ... 200` |
| POST / PUT / PATCH / DELETE | consola del navegador con `X-CSRFToken` (igual que las CBV, cambiando la URL) | `201`, `200`, `204` |

## 3. Autenticación y acceso (criterio 3.4)

| # | Captura | URL | Terminal esperada |
|---|---------|-----|-------------------|
| 1 | Formulario de login | `/login/` | `GET /login/ 200` |
| 2 | Login correcto | `/login/` | `POST /login/ 302` y luego `GET /dashboard/ 200` |
| 3 | Dashboard con sesión | `/dashboard/` | `GET /dashboard/ 200` |
| 4 | Sin sesión, redirige | `/dashboard/` | `GET /dashboard/ 302` |
| 5 | Usuario normal en zona staff | `/dashboard/administracion/` | `GET /dashboard/administracion/ 403` |
| 6 | Staff en zona staff | `/dashboard/administracion/` | `GET ... 200` |
| 7 | Usuario normal intenta DELETE | `/api/categorias/<id>/` | `DELETE ... 403` |
| 8 | POST sin sesión | `/api/categorias/` | `POST ... 403` (o 401) |

## 4. GitHub y configuración (criterios 4.1 y 4.2)

- Repositorio con historial de commits visible (captura de `Commits`).
- Archivos `sql/01_...`, `02_...`, `03_...` y `.env` en el repositorio (el `.env` debe tener DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT, SECRET_KEY y DEBUG).
- `settings.py` no contiene credenciales: todo se lee con `config(...)`.
