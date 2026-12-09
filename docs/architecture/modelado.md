# Modelo de datos — Fase 2

Se adopta el Anexo B provisionalmente. No se reescribe tracker/0001_initial ni se cambian tablas existentes. Las apps nuevas son fleet, monitoring e incidents; tracker conserva sus entidades históricas con módulos Python separados para flota, logística, telemetría y seguridad.

## Relaciones
- Branch 1:N Truck (sede opcional temporalmente; city continúa siendo posición actual).
- Sensor 1:N SensorAssignment; Truck 1:N SensorAssignment.
- Route vincula un conductor Django y un vehículo; las fechas precisas son opcionales para rutas anteriores.
- SensorAssignment 1:N TemperatureReading; cada lectura nueva del servicio requiere sensor activo, asignación vigente, ruta y vehículo coherentes.
- Route 1:N Incident; Incident 1:N CorrectiveAction y ThermalAlert.
- Usuarios: se mantiene auth.User para evitar migrar claves foráneas; JWT y permisos se completan en fase 3.

## Integridad
Se usan PROTECT, UUID de lectura/alerta, CHECK, UNIQUE e índices. MySQL no soporta índices únicos parciales como PostgreSQL; active_slot=1 para filas abiertas y NULL para cerradas, más restricción CHECK, proporciona unicidad de sensor activo y de incidencia activa. Los servicios bloquean la fila de sensor/ruta con select_for_update para serializar altas. Las fechas de asignación se comparan como intervalos [inicio, fin). Una incidencia requiere transición pendiente → en atención → resuelta, última medición normal posterior al inicio y acción correctiva. Los modelos de historial impiden modificaciones masivas mediante su manager y el admin se limita a consulta; no representan protección frente a SQL privilegiado.

## Compatibilidad y límites
Los registros existentes quedan LEGACY y sin sensor, los camiones sin sede quedan sin sede hasta que se configure, y las fechas created_at/updated_at incorporadas reflejan la migración, no fechas históricas desconocidas. TemperatureReading conserva received_at como fecha de recepción; no necesita updated_at porque es inmutable. CorrectiveAction también es inmutable. Las alertas previas no se atribuyen retroactivamente a incidencias; el vínculo se usará en fase 4. Las rutas y entregas existentes se mantienen. El API heredado y los comandos de demo aún generan lecturas LEGACY: la fase 4 sustituirá esa ruta por ingesta con sensores y conectará las alertas a incidencias. La resolución actual se basa en la última medición de la ruta; la evaluación consolidada de varios sensores y la conciliación de lecturas fuera de orden se completarán en fase 4. La frecuencia de cinco minutos, deduplicación temporal robusta, simulación completa y autorización por recurso corresponden a las fases 3–4. No habilitar estos servicios como API antes de aplicar permisos.

## Migraciones y revisión
Antes de migrate, respaldar MySQL y revisar temperaturas históricas fuera de [-100, 80] y alertas con detección anterior o igual al inicio. La migración tracker 0002 ejecuta una comprobación antes de alterar sus tablas. Si existen, preservar evidencia y corregir mediante procedimiento explícito; no eliminar registros para hacer pasar migraciones. Ejecutar:
- python manage.py migrate --plan
- python manage.py migrate
- python manage.py makemigrations --check --dry-run
- python manage.py test tracker api monitoring incidents

Las migraciones Django son la fuente de verdad del esquema MySQL. Usar sqlmigrate para obtener DDL del motor configurado: fleet 0001, monitoring 0001, tracker 0002, incidents 0001, tracker 0003.
