# Matriz de trazabilidad — TI2041, Anexo B
Fuente: Evaluacion U3 - Programación Back End (2026TI2041), pp. 12–15. Escenario B de monitoreo térmico y gestión de alertas. Estado "implementado" significa presente en código, no aprobación integral.

| RF | Evidencia backend | Interfaz / verificación |
|---|---|---|
| B01 Gestión de camiones | fleet/views.py; accounts/route_views.py; Truck, Branch, Route | CatalogPage camiones/sedes/rutas; alta y conductor asignado |
| B02 Sensores | monitoring/models.py, services.py, views.py | sensores y asignaciones; cerrar y reasignar |
| B03 Lecturas | TemperatureReading, register_reading, simulate_samples | History: lectura individual y serie de 5 min |
| B04 Monitoreo | trucks/{id}/thermal/, current_route_state | Monitor y Dashboard |
| B05 Alertas | friotrack/thermal_rules.py, tracker/thermal.py | alertas automáticas, consulta de historial |
| B06 Incidencias | incidents/models.py, services.py, views.py | Incidents: atención, acciones, resolución |
| B07 Historial | api/filters.py, querysets de monitoring/incidents | HistoryFilters: fechas, camión, sensor, sede, estado |
| B08 Indicadores | api/dashboard.py; consultas MySQL | Dashboard, gráfico de lecturas, mapa |

| RN | Control | Verificación y riesgo residual |
|---|---|---|
| B01 | sensor.code UNIQUE; uq_sensor_active_slot; validación de intervalos | monitoring/tests.py; reasignar tras cierre |
| B02 | La ingesta y la API web verifican sensor activo y asignación válida al captar. SQLite guarda el código del sensor. | QA-I01, rechazo sin asignación y conservación de colas previas. |
| B03 | rango plausible -100..80, fecha con zona; simulación 5 min | QA-H01 y test_business; lectura individual no impone cadencia; prueba de lote |
| B04 | normal inclusivo [-22,-18] | motor puro, tests de frontera |
| B05 | >-15 y duración >900 s | test_strict_duration_and_critical |
| B06 | >-12 y >900 s, gravedad LOSS | test_escalation_same_incident |
| B07 | alerta por anomalía, recuperación y recaída | test_new_alert_after_recovery_before_administrative_resolution; reconciliación tardía anterior a cierre requiere revisión |
| B08 | PENDIENTE→EN_ATENCION→RESUELTA; recuperación + acción | test_incident_actions_and_resolution; QA de sensores faltantes |
| B09 | Lista y detalle limitan la consulta del conductor a sus rutas activas del día. Históricos protegidos y resincronización ligada al instante de captura. | Regresión de ruta de ayer, prueba de propietario y tests de inmutabilidad. |
| B10 | consultas y agregados persistidos; ningún KPI fijo en React | test_dashboard_uses_database; recorrido verificado en Edge y contrastado con MySQL |

## Evidencia técnica
Las ocho funciones del escenario se exponen a través de React y la API. Para evaluar la configuración, la base, la API, JSON, JWT y la integración, consultar [aceptación](aceptacion.md), [resultados](../qa/resultados.md) y [uso de IA](../ai/uso_de_ia.md). Los scripts MySQL y SQLite están en sql/.
