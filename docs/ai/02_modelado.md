# IA-002 — Modelado de datos y ORM

Herramienta: ChatGPT. Propósito: implementar la base de datos del escenario de monitoreo térmico (Anexo B, inferido del prototipo; confirmar asignación académica).
Cambios: aplicaciones fleet, monitoring e incidents; tracker dividido por dominios sin cambiar nombres de tabla. Sedes, sensores, asignaciones, incidencias y acciones. Restricciones de MySQL, historial protegido, validaciones y transacciones ORM. Las lecturas anteriores conservan su UUID y se etiquetan LEGACY sin inventar sensor. El motor térmico, la migración de la ingesta heredada a sensores, autenticación y APIs se completarán en fases 3 y 4.

Verificación: python manage.py check; python manage.py migrate; python manage.py makemigrations --check --dry-run; python manage.py test tracker api monitoring incidents; python -m pytest -q tests. Revisar índices y restricciones en MySQL. Resultados pendientes de ejecución; no se afirma que las pruebas hayan pasado. Responsable humano: por completar.
