"""Control de acceso de la API REST.

Regla general:
  * Leer (GET, HEAD, OPTIONS): cualquier visitante.
  * Crear y modificar (POST, PUT, PATCH): usuario autenticado.
  * Eliminar (DELETE): solo personal del medio (is_staff).
"""
from rest_framework import permissions


class LecturaPublicaEscrituraAutenticada(permissions.BasePermission):
    message = 'Debe iniciar sesión para crear o modificar datos.'

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        if request.method == 'DELETE':
            self.message = 'Solo el personal del medio (staff) puede eliminar registros.'
            return bool(request.user and request.user.is_authenticated and request.user.is_staff)
        return bool(request.user and request.user.is_authenticated)
