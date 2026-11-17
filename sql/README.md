# Scripts DDL de la evaluación anterior

- `01_local_sqlite.sql`: definición del almacenamiento local SQLite del **prototipo Python original**. `friotrack/storage.py` administra estas tablas automáticamente.
- `02_cloud_postgresql.sql`: **modelo de referencia** para un futuro servidor Cloud PostgreSQL; no es el esquema que despliega Django localmente.
- El esquema **real del dashboard y API Django** se genera a partir de `tracker/models.py` mediante `python manage.py makemigrations tracker` y `python manage.py migrate`.

No ejecutar `02_cloud_postgresql.sql` sobre la base SQLite local de Django.
