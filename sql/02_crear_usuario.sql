-- Evaluacion 3 - Programacion Backend - Plataforma de Noticias
-- Script 2 de 3: creacion del usuario de la aplicacion.
-- Ejecutar como administrador (root) despues del script 01.
-- La clave debe ser la misma que DB_PASSWORD en el archivo .env

CREATE USER IF NOT EXISTS 'noticias_user'@'localhost' IDENTIFIED BY 'javiergeoffroy123';
