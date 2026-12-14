# DDL y migraciones
- 00_mysql_database.sql: crea la BD MySQL 8.4; usuario dedicado se aprovisiona aparte.
- 03_mysql_migrations.sql: DDL de referencia generado el 11 de diciembre de 2026 a partir de las migraciones en MySQL 8.4.13.
- 01_local_sqlite.sql: esquema del cliente offline.
- 02_cloud_postgresql.sql: referencia histórica del diseño Cloud, no ejecutar en MySQL.
- El esquema MySQL real tiene como fuente de verdad todas las migraciones Django de fleet, monitoring, tracker, incidents, accounts, auth y blacklist. No ejecutar un DDL manual adicional sobre una BD migrada.

Para obtener el DDL exacto con el backend MySQL configurado, ejecutar desde raíz:
```powershell
python manage.py showmigrations --plan
python manage.py export_mysql_schema --output sql/03_mysql_migrations_nuevo.sql
```
El comando exporta las operaciones SQL que Django puede representar en modo collect_sql, en orden de dependencias para una instalación limpia. No ejecuta migraciones ni modifica datos; RunPython y otras operaciones no SQL se señalan como comentarios. El archivo es evidencia técnica, no sustituto de migrate; revisar cualquier operación que requiera estado previo de la BD. Se recomienda generarlo contra una BD de pruebas con todas las migraciones aplicadas para resolver la introspección de claves foráneas, con la misma versión MySQL. No exporta contraseñas ni datos reales. `python manage.py migrate` sigue siendo el procedimiento oficial.
