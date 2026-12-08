# IA-001 — Configuración base y seguridad
Herramienta: ChatGPT. Propósito: separar frontend/backend y cliente offline, configurar DRF, MySQL, variables de entorno y CORS sin perder el prototipo anterior.
Recomendaciones incorporadas: rama independiente, estructura modular inicial, Django 5.2 LTS, configuración por defecto MySQL, SQLite de demostración explícito, secretos obligatorios, permisos DRF cerrados por defecto y endpoint público de salud sin detalles sensibles. JWT se configura como mecanismo base; login, refresh, logout y RBAC se implementarán en fase 3.
Verificación propuesta: python manage.py check; python manage.py makemigrations --check --dry-run; python manage.py migrate; python manage.py test tracker api; python -m pytest -q tests; npm install y npm run build desde frontend; comprobar CORS y acceso a /api/v1/health/.
Resultados: pendientes de ejecución en ambiente con dependencias y MySQL 8.4. No se certifica funcionamiento ni se inventan evidencias.
Responsable humano: por completar por el integrante que revise y valide.
