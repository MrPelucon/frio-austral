-- Ejecutar como administrador de MySQL 8.4.
-- Crear el usuario de aplicación con una contraseña propia, fuera de este script.
CREATE DATABASE IF NOT EXISTS frio_austral CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
-- Conceder permisos solo sobre frio_austral.* al usuario de aplicación.
-- Las tablas se crean mediante python manage.py migrate.
