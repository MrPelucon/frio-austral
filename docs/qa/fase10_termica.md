# Fase 10 — reglas de negocio térmicas

## Verificación ejecutada (Linux aislado)
- `python -m pytest -q tests/test_phase10_thermal.py tests/test_live_simulation.py`: 27 aprobadas en 0.07 s (14 de nuevas reglas y 13 del simulador).
- `node --test test/dashboardLinks.test.js` desde frontend: 9 aprobadas, 0 fallos.
- Se verificaron los hashes de los archivos ejecutados contra los blobs de GitHub:
  - friotrack/thermal_rules.py: 06f116913255633e9759870eceea57a081171d3d
  - tests/test_phase10_thermal.py: fb86e497a58b12e6a49e87f07222b98e82c2f58c
  - friotrack/live_simulation.py: d27e4692e5eedf38c74d1cc411df700153749137
  - tests/test_live_simulation.py: 42d550a18c2f15225faa0295e9ffbe6c1d75a6da
  - frontend/src/dashboardLinks.js: cdd56cb24147ed258f27d192a940e9f9b031fcad
  - frontend/test/dashboardLinks.test.js: e6b1e26bba771dd0c6ea34b11a511910586f9510
Los tests puros verifican límites, frescura, recuperación multisensor, recepción tardía dentro de ventana, perfiles simulados a 15/300 s y enlaces. No ejecutan Django, MySQL, React completo ni Windows.

## Aceptación pendiente
| ID | Caso | Resultado esperado |
|---|---|---|
| F10-01 | Ingesta nueva sin asignación | 400; sin lectura; UUID LEGACY existente exacto mantiene ACK |
| F10-02 | Sensor desactivado o fuera de intervalo | Rechazo por servicio transaccional |
| F10-03 | Temperatura > -15 con dato vigente | Aviso preventivo, sonido opcional del monitor; sin KPI crítico, correo ni incidencia |
| F10-04 | 4 lecturas cada 5 min > -15 | Exactamente 15 min no confirma |
| F10-05 | Quinta lectura > -15 | Alerta confirmada, push interno crítico; una incidencia activa |
| F10-06 | > -12 sostenido >15 min | Escalación a riesgo de ruptura |
| F10-07 | Pérdida de señal >10 min | Sin monitoreo; no crea alertas; conserva alerta confirmada previa |
| F10-08 | Intento de resolver con normal antiguo o sensor faltante | Rechazo |
| F10-09 | Normal vigente de todos los sensores y acción correctiva | Permite resolución desde EN_ATENCION |
| F10-10 | Lectura tardía tras resolución | Historial y evento de auditoría; no reabre automáticamente |
| F10-11 | KPI y listado current/missing | Partición de flota activa; filtros correspondientes |
| F10-12 | Instalación demo nueva | 35 mediciones iniciales SIMULADA, ninguna LEGACY nueva |

Ejecutar VERIFICAR.bat en MySQL de laboratorio y validar interfaz. Las regresiones Django agregadas/adaptadas no se han ejecutado en esta sesión. No cambiar la BD real para forzar errores.

## Límites de esta entrega
Lectura de estado actual y recuperación consulta última muestra por asignación y alertas persistidas, no el historial completo. La evaluación en escritura aún recorre la ventana abierta; falta diseño incremental con checkpoint duradero, pruebas de concurrencia y carga. La reconstrucción de periodos administrativos cerrados no se automatiza; se audita para revisión. La capa ORM conserva compatibilidad LEGACY para datos históricos/pruebas, las vías de ingesta y seed demo ya no crean registros LEGACY nuevos. Identificación del sensor en almacenamiento offline, correo real y seguridad temporal se completan en fases posteriores. No se ha comprobado la instalación de Fase 9 en Windows/MySQL.
