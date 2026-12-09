# Protocolo de entrega y aceptación
## Preparar entorno de evaluación
1. Preparar la versión entregable o ZIP sin .env, .venv, node_modules, datos locales, claves privadas ni evidencias personales. Confirmar acceso docente al repositorio privado. `frontend/package-lock.json` está versionado y debe conservarse.
2. Python 3.12 recomendado, Node 22.12+ o 24 LTS, MySQL 8.4. Crear BD y usuario dedicado; generar SECRET_KEY de mínimo 50 caracteres. Configurar ejemplos sin sobrescribir archivos existentes. Instalar dependencias.
3. `python manage.py migrate`, `python manage.py seed_roles` SOLO instalación nueva. `python manage.py seed_demo --password "CONTRASENA_DEMO_ELEGIDA"`, `python manage.py seed_monitoring --demo` SOLO entorno de datos ficticios nuevo. seed_demo modifica contraseñas y rutas existentes. Cuentas gerencia y hernan usan la contraseña elegida; los demás conductores demo nuevos tienen contraseña inutilizable.
4. Crear cuenta normal administrador mediante shell con get_user_model().objects.create_user(username="administrador", password=getpass("Contraseña: ")); después `python manage.py grant_access_admin --username administrador --confirm`. No se concede staff ni superuser. Para cuentas existentes, no repetir altas; `python manage.py changepassword USUARIO` si es necesario.
5. Django 127.0.0.1:8000, React 127.0.0.1:5173. CORS/CSRF explícitos; usar mismo hostname. `npm ci` si lockfile versionado, de lo contrario `npm install`; `npm run build`, `npm run dev`.
## Guion de demostración
| Paso | Acción | Resultado esperado |
|---|---|---|
| 1 | Login administrador y dashboard | KPI persistidos, menú según permisos |
| 2 | Crear sede/camión/ruta y sensor/asignación | 201 y cambios visibles; segunda asignación simultánea rechazada |
| 3 | Ejecutar simulate_thermal --new-demo --driver hernan --pattern critica --samples 5 --demo | nueva ruta ficticia, cinco muestras y alerta crítica tras 20 min |
| 4 | Entrar como gerencia, atender incidencia, registrar acción correctiva | transición válida, actor y fecha |
| 5 | Registrar lectura normal posterior en la ruta demo, resolver | alerta recuperada, incidencia resuelta; historial no editable |
| 6 | Entrar como hernan, consultar ruta propia y probar URL ajena / #roles | solo recursos autorizados, API 403/404 |
| 7 | Filtrar lecturas por sensor, estado, fecha y sede; ver gráfico | resultados persistidos, paginación, no valores estáticos |
| 8 | Expirar token o sesión de prueba, recargar y cerrar sesión | refresh controlado, logout revoca; no JWT en storage |
| 9 | Capturar offline y reconectar en demo | PENDIENTE → SINCRONIZADO solo con ACK UUID |
| 10 | Ejecutar todas las suites y exportar DDL | registrar resultados y código de salida |
No se afirma ejecución de estos pasos en navegador. 
## Evidencias
- Capturas propias de login, dashboard, CRUD, simulación, resolución, roles y filtros sin revelar contraseñas ni tokens.
- Resultados de `VERIFICAR.bat` en `docs/qa/resultados.md`: 136 pruebas Django, 73 pytest, 34 pruebas frontend y build de Vite exitoso, con salida 0. La ejecución fue SQLite aislada; falta repetir en MySQL 8.4.
- La ejecución local de `VERIFICAR.bat` produjo salida 0: Vite 8.3.8 transformó 100 módulos y generó el build. La evidencia completa y sus límites están en `docs/qa/resultados.md`.
- `python manage.py export_mysql_schema --output sql/03_mysql_migrations.sql` (nuevo comando, ejecución MySQL pendiente); no copiar datos reales. Alternativa por migración: `python manage.py sqlmigrate tracker 0005`, repetir según showmigrations.
- [Informe técnico PDF y fuente editable TI3043](informe_tecnico_TI3043.pdf). Completar la contribución individual y añadir capturas propias si forman parte de la entrega docente. Entrega no implica despliegue Cloud real.
