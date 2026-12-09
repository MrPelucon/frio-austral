# Fase 9 — verificación de instalación y reinstalación

## Evidencia ejecutada

En entorno Linux aislado sin Django ni MySQL, se ejecutó `python -m pytest -q tests/test_mysql_guard.py`: **14 aprobadas en 0.06 s**. Los blobs de los archivos usados coinciden con GitHub:
- scripts/local_policy.py: 9d49891f3c92ffe4e72d2b5271cb19d8781be3a1
- scripts/mysql_guard.py: e31fd3bca8d98e609bfa5a4a3ad1237029bf6373
- tests/test_mysql_guard.py: 4917518d7de6e177e930425b82720f3826aca412

Estas pruebas verifican identidad de cuenta, UUID, nombre seguro de la base de pruebas, rechazo de esquema preexistente y ambigüedad de cuentas. No son pruebas de conexión real. Las regresiones de aprovisionamiento con mocks y Django bootstrap permanecen pendientes de ejecución; tampoco se ha ejecutado SETUP/VERIFICAR en Windows.

## Criterios de aceptación restantes

| Caso | Procedimiento | Resultado esperado | Estado |
|---|---|---|---|
| F09-01 instalación nueva | Clon limpio, MySQL 8.4 local, nombre de esquema dedicado nuevo; SETUP | Crea entorno, .env, esquema y cuenta, aplica migraciones y compila | Pendiente |
| F09-02 reinstalación | Respaldo previo; repetir SETUP en la misma base | No cambia contraseñas sin consentimiento, no recrea flota ni modifica .env | Pendiente |
| F09-03 1045 | Cuenta de laboratorio con clave distinta; negar recuperación y luego autorizarla | No cambia sin confirmación; autentica antes de GRANT | Pendiente en MySQL |
| F09-04 1410/permisos | Cuenta administrativa limitada en servidor de laboratorio | Advertencia y opción de continuar sin permisos de pruebas | Pendiente en MySQL |
| F09-05 diagnóstico | DIAGNOSTICO y comparación UUID en Workbench | Misma instancia y cuenta; sin secretos | Pendiente |
| F09-06 credenciales demo | Aceptar demo; validar TXT y login React de gerencia y hernan | Clave solicitada, roles correctos, admin separado | Pendiente |
| F09-07 migraciones | SETUP y VERIFICAR con base de pruebas ausente | Django crea y destruye su propia BD temporal; sin cambios pendientes | Pendiente |
| F09-08 base de pruebas previa | Base de laboratorio con nombre test_ y registro de respaldo | VERIFICAR rechaza esquema visible preexistente sin borrarlo | Pendiente real; guarda unitaria aprobada |

No usar un esquema existente con datos reales para los casos de error. Conservar salida de cada etapa y ocultar credenciales. La fase no queda aceptada hasta verificar los casos en Windows/MySQL.
