-- Evaluacion 3 - Programacion Backend - Plataforma de Noticias
-- Script 3 de 3: asignacion de permisos al usuario de la aplicacion.
-- Ejecutar como administrador (root) despues de los scripts 01 y 02.

-- Permisos solo sobre la base de la aplicacion (principio de minimo privilegio).
GRANT ALL PRIVILEGES ON noticias_db.* TO 'noticias_user'@'localhost';

-- Permite que "python manage.py test" cree y borre su base temporal de pruebas.
GRANT ALL PRIVILEGES ON `test\_noticias\_db`.* TO 'noticias_user'@'localhost';

FLUSH PRIVILEGES;

-- Verificacion (opcional):
-- SHOW GRANTS FOR 'noticias_user'@'localhost';
