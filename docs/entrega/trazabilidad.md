# Matriz de trazabilidad — TI2041, Anexo B
Fuente: Evaluacion U3 - Programación Back End (2026TI2041), pp. 12–15. Escenario B adoptado por continuidad del código; el docente debe confirmar la asignación. Estado "implementado" significa presente en código, no aprobación integral.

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
| B02 | register_reading exige sensor activo y asignación; web no acepta LEGACY | pruebas Django; canal offline mantiene excepción LEGACY para vehículos sin catálogo, riesgo de alcance: restringir en entrega B si docente exige exclusividad absoluta |
| B03 | rango plausible -100..80, fecha con zona; simulación 5 min | QA-H01 y test_business; lectura individual no impone cadencia; prueba de lote |
| B04 | normal inclusivo [-22,-18] | motor puro, tests de frontera |
| B05 | >-15 y duración >900 s | test_strict_duration_and_critical |
| B06 | >-12 y >900 s, gravedad LOSS | test_escalation_same_incident |
| B07 | alerta por anomalía, recuperación y recaída | test_new_alert_after_recovery_before_administrative_resolution; reconciliación tardía anterior a cierre requiere revisión |
| B08 | PENDIENTE→EN_ATENCION→RESUELTA; recuperación + acción | test_incident_actions_and_resolution; QA de sensores faltantes |
| B09 | permissions.py y queryset por ruta; modelos append-only | test_qa_s01, pruebas de alcance; consulta histórica de rutas propias deliberada, operaciones limitadas al día; validar política exacta con docente |
| B10 | consultas y agregados persistidos; ningún KPI fijo en React | test_dashboard_uses_database; verificar en navegador y comparar BD |

## Rúbrica TI2041 (60 puntos máximos)
| Indicador | Máximo | Evidencia disponible | Pendiente |
|---|---:|---|---|
| 1 Cumplimiento funcional | 8 | RF/RN anteriores | aceptación de extremo a extremo |
| 2 Configuración y arquitectura | 4 | backend/.env.example, frontend/package.json, separación | instalación limpia en otro equipo |
| 3 BD, Models y migraciones | 4 | apps y migraciones, SQL inicial | migrate/check y DDL MySQL |
| 4 API RESTful y CRUD | 12 | docs/architecture/api.md, routers y serializers | ejecutar CRUD, errores 400/401/403/404/409 |
| 5 JSON | 4 | DRF JSON, Axios | comprobar contrato en navegador |
| 6 JWT y autorización | 8 | accounts, AuthContext, ProtectedRoute | expiración, CSRF, roles |
| 7 React e integración | 8 | 12 módulos, KPI y formularios | capturas y recorrido funcional |
| 8 Validaciones y seguridad | 4 | docs/qa/hallazgos.md | suite Django y revisión alcance |
| 9 Calidad y uso IA | 4 | docs/ai/01–07, separación de dominios | revisión individual |
| 10 Reproducibilidad y contribución | 4 | README, scripts, contribuciones | completar registro y lockfile |
No se asignan puntos ni se afirma nota máxima sin evaluación docente.

## Ingeniería de Software TI3043 (5 actividades, 20 puntos cada una)
1. Arquitectura Cloud: docs/architecture/cloud.md, dimensionamiento, costos relativos y SLO propuestos.
2. Despliegue UML: uml/despliegue.puml y despliegue_actual.puml; roles técnicos y Scrumban.
3. Prototipo seguro: friotrack/storage.py, sync.py, thermal_rules.py, tracker/thermal.py, accounts; TOTP, Redis compartido exigido en perfil productivo, TLS DB exigido por configuración, proteccion anti-replay y firma opcional Ed25519 del manifiesto. La propuesta BLE y controles de terreno están en docs/architecture/controles_fisicos_productivos.md. No se ha conectado hardware físico.
4. Ética y Ley 21.459: docs/architecture/cumplimiento_legal.md; se corrige la numeración legal y se distinguen guardas de configuración aplicadas de WAF, infraestructura privada, hardware/calibración y custodia operacional todavía no desplegados.
5. QA: docs/qa/plan_pruebas.md, hallazgos.md, resultados.md; `VERIFICAR.bat` completo aprobado con 136 Django, 73 pytest, 34 frontend y build exitoso en SQLite temporal. MySQL 8.4, navegador, BLE real y servicios productivos siguen sin validar.
