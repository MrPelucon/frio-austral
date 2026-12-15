# Cierre de la refactorización de bases de datos

## Arquitectura y alcance

La refactorización conserva Django, React y mysqlclient. Ambos motores usan
django.db.backends.mysql. El punto de entrada es INICIAR.bat, que prepara un
entorno Python privado y delega en scripts/iniciar.py y launcher_menu.py.

| Fase | Módulos principales | Resultado de implementación |
|---|---|---|
| 1 | database/configuration.py, connection.py | Configuración compartida para MySQL/MariaDB |
| 2 | database/detector.py, discovery_cli.py | Inventario de instalaciones y detección TCP |
| 3 | database/provisioning.py, migration_cli.py | Adaptadores SQL, permisos dedicados y migraciones |
| 4 | database/errors.py, diagnostics.py, diagnostic_log.py | Códigos de error y diagnóstico sin mensajes SQL crudos |
| 5 | iniciar.py, launcher_menu.py, INICIAR.bat | Menú y asistente con modos explícitos |
| 6 | database/secret_storage.py, profiles.py, profile_cli.py | DPAPI, perfiles, restauración y bloqueo |
| 7 | database/compatibility_ci.py, database-compatibility.yml | Matriz de integración automatizada |
| 8 | Documentación de entrega y regresiones | Consolidación de las ocho fases |

Flujo del servidor existente:

~~~mermaid
flowchart TD
    A[INICIAR.bat] --> B[Menú Python]
    B --> C[Detectar servidor]
    C --> D[Configurar y preparar]
    D --> E[Adaptador MySQL o MariaDB]
    E --> F[Base y permisos dedicados]
    F --> G[Migraciones Django]
    G --> H[Inicialización opcional]
    H --> I[Django y React]
    B --> J[Demo aislada MySQL/MariaDB]
    B --> K[Diagnóstico y perfiles]
~~~

Las rutas de diagnóstico y perfiles no ejecutan migraciones. El usuario
selecciona el destino; no existe cambio automático de servidor por error.

## Evidencia y aceptación

El estado de las siete tareas de la ejecución de fase 7
[49424939829](https://github.com/MrPelucon/frio-austral/actions/runs/49424939829)
se consultó al comenzar la fase 8: todas figuraban en cola, sin conclusión.
Por tanto no se certifica la compatibilidad real de los cuatro motores,
Windows ni React con esta refactorización. El flujo se ejecuta también
en la rama de fase 8 y en main; consulte el resultado del commit que se
quiera entregar. Los resultados históricos de pruebas no sustituyen esa
verificación. Véase la [matriz](../qa/compatibilidad_bases_datos.md).

Antes de dar por validada la entrega:

- [ ] MySQL 8.0 y 8.4: trabajos de integración satisfactorios.
- [ ] MariaDB 10.11 y 11.4: trabajos de integración satisfactorios.
- [ ] Windows y Ubuntu: pruebas unitarias, DPAPI y lanzador satisfactorios.
- [ ] React: pruebas y compilación satisfactorias.
- [ ] Primera instalación en una base de prueba desde el menú.
- [ ] Inicio de sesión y acceso según rol; pedidos, sensores, rutas e incidencias.
- [ ] Reinicio de la aplicación con datos conservados.
- [ ] Restauración de perfil y comprobación de conexión.
- [ ] Demo aislada en MySQL/MariaDB y cierre de servicios web con Enter.
- [ ] Registro de resultados, versión real de motor y entorno, sin secretos.

El usuario puede repetir el recorrido con Laragon, XAMPP, WampServer o
MySQL independiente. No utilice bases de producción para esta aceptación.

### Ejecución local de cierre

En Linux se ejecutaron las suites de perfiles, aislamiento de CI, errores
SQL, registro de diagnóstico y Windows: **69 aprobadas y 3 omitidas**
(las tres requieren Windows). Incluye tres nuevas regresiones que impiden
proteger asignaciones de contraseña multilínea o duplicadas. Se contrastaron
los hashes de profiles.py, secret_storage.py y test_database_profiles.py
con los blobs de GitHub. DPAPI fue simulado en Linux; no se ejecutaron
servidores SQL, la suite completa Django/React ni el lanzador Windows.
La interrupción del proceso ahora retorna 130 para evitar que el asistente
interprete una cancelación como éxito.

## Consolidación y entrega

La fase posterior fase-9-demo-multimotor sustituye el arranque de MySQL 8.4 privado por una base de demo exclusiva en un servidor compatible activo. Se incorporan pruebas específicas del nuevo modo; los resultados de fase 8 no certifican automáticamente esta modificación.

La rama fase-8-documentacion-final contiene los cambios acumulados desde
las fases 1 a 7. Su pull request contra main permite integrar las ocho
fases de una vez tras revisar resultados y conflictos. No es necesario
fusionar todos los pull requests intermedios si se integra esta rama
completa. No elimine las ramas anteriores hasta completar la revisión.

Para probar la versión consolidada sin fusionar:

~~~powershell
git fetch origin
git switch fase-8-documentacion-final
git pull --ff-only
.\INICIAR.bat --ayuda
.\INICIAR.bat --detectar
~~~

No se han cambiado bases o credenciales reales ni se han regenerado
informes PDF firmados; las evidencias académicas anteriores permanecen
como antecedentes. La documentación no reemplaza la validación de CI.

Consulte [el manual de comandos](manual_lanzador.md) y
[la guía de instalación](instalacion_windows.md).
