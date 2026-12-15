# Seguridad, datos y operación

[Índice general](../../README.md) · [Solución de problemas](solucion_problemas.md)

## Credenciales y autorización

Distinga la cuenta administrativa SQL (solo aprovisionamiento), la cuenta SQL dedicada de Django y la cuenta web de cada usuario. No use root como cuenta de aplicación. No comparta claves en Git, capturas, tickets o mensajes de diagnóstico. La autorización utiliza permisos RBAC comprobados en el servidor; las restricciones de navegación de React no son un mecanismo suficiente de seguridad.

La configuración JWT declara acceso de 5 minutos y refresh de 7 días; los ajustes incluyen revocación, límites de autenticación, CORS explícito, CSRF y cookies HttpOnly. MFA TOTP y recuperación de contraseña son funciones independientes: recuperar una contraseña no desactiva MFA.

## Archivos de configuración y perfiles

| Ubicación | Contenido |
|---|---|
| backend/.env | Configuración de base de trabajo y secretos activos |
| frontend/.env | URL de API, no debe contener secretos |
| %LOCALAPPDATA%\FrioAustralTrack\demo-v2 | Perfil DPAPI, firma, buzón y registros de servicios |
| %LOCALAPPDATA%\FrioAustralTrack\instalaciones | Perfiles cifrados por copia del proyecto y bloqueos |
| %LOCALAPPDATA%\FrioAustralTrack\py | Entornos virtuales del lanzador |
| %LOCALAPPDATA%\FrioAustralTrack\diagnostico\ultimo.log | Último diagnóstico |
| datos_locales | Base SQLite y clave del cliente de campo |

FRIOTRACK_DEMO_HOME permite seleccionar otra carpeta privada fuera del repositorio. Los datos SQL de demo residen en el servidor, no en dicha carpeta. Una demo anterior puede conservar datos bajo demo-v1; no se migra automáticamente.

Para proteger una contraseña de trabajo existente, guardar y restaurar perfiles:

~~~powershell
.\INICIAR.bat --perfiles proteger
.\INICIAR.bat --perfiles guardar desarrollo
.\INICIAR.bat --perfiles listar
.\INICIAR.bat --perfiles restaurar desarrollo
.\INICIAR.bat --diagnosticar existente
~~~

Detenga la aplicación antes de restaurar. Se solicita confirmación, se valida el perfil y se respalda el archivo activo antes de reemplazarlo. No se sobrescribe un perfil existente por nombre. DPAPI depende de la cuenta y entorno Windows; no copie su texto cifrado a otro equipo. La protección de DB_PASSWORD no cifra las demás variables activas; el perfil completo respaldado sí se cifra. No garantiza borrado forense de copias antiguas. La clave administrativa SQL no se conserva.

## Copia de seguridad y recuperación

Realice una exportación de la base desde el cliente de administración elegido o la herramienta de volcado de su motor, con una cuenta autorizada y una ubicación privada. Respalde además backend/.env, frontend/.env, perfiles, certificados PEM, CA, archivos de evidencias y base/clave SQLite. El respaldo de perfiles no incluye datos SQL ni archivos de firma referenciados. Compruebe que puede restaurar en un entorno separado, con el mismo motor compatible y sin sobrescribir la instalación activa.

No elimine esquemas, perfiles, marcadores o claves como primer paso de resolución. Un fallo de DDL puede dejar una creación parcial; preserve los datos y solicite revisión. El bloqueo del lanzador no impide modificaciones desde herramientas externas.

## Producción

El lanzador es para desarrollo local y demostración, no para publicar la aplicación en Internet. En producción se necesita un despliegue separado con servidor WSGI/ASGI apropiado, frontend compilado, HTTPS, dominios y orígenes autorizados explícitos, base privada con TLS verificado mediante DB_SSL_CA, Redis rediss:// autenticado, SMTP autenticado con TLS, claves independientes y MFA obligatorio para administrador, gerente y encargado_operaciones. Configure DJANGO_DEBUG=0 y revise las condiciones de backend/core/settings.py. Use un proxy confiable solo si sustituye X-Forwarded-Proto y limita el tráfico de acceso. Gestione secretos en el entorno o almacén apropiado; no reutilice las claves de demo ni DPAPI de otra cuenta.

La propuesta AWS y los objetivos de disponibilidad, rendimiento y recuperación son diseños, no garantías medidas. Véase [arquitectura de nube](../architecture/cloud.md).
