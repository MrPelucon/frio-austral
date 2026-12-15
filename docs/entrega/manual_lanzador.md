# Manual definitivo del lanzador Frío-Austral Track

## Elegir un modo

El doble clic en INICIAR.bat abre el menú. El modo existente utiliza un servidor
local previamente iniciado; la demo automática crea un esquema exclusivo en un servidor local compatible ya iniciado. No se cambia de modo automáticamente si
una conexión falla. Workbench, HeidiSQL y phpMyAdmin son clientes de
administración, no sustitutos del servidor SQL.

Requisitos recomendados: Python 3.12, Node.js 22.12+ con npm y Windows.
Django 5.2 exige MySQL 8.0.11+ o MariaDB 10.5+; se recomienda una versión
LTS mantenida. El mínimo de versión no es una certificación de las funciones
del proyecto. La [matriz de pruebas](../qa/compatibilidad_bases_datos.md)
explica qué se ha comprobado.

## Instalación según el entorno

| Entorno | Antes del asistente |
|---|---|
| MySQL Community Server | Inicie el servicio de Windows y confirme el puerto real. |
| MySQL Workbench | Conecte Workbench al servidor local, no solo abra la aplicación. |
| Laragon | Inicie MySQL o MariaDB desde Laragon; confirme el motor y puerto. |
| XAMPP | Inicie MySQL desde el panel. Si incluye MariaDB 10.4, actualice a un motor compatible o utilice otro servidor. |
| MariaDB independiente | Inicie su servicio y compruebe la versión. |
| WampServer | Seleccione e inicie el motor compatible; confirme el puerto. |
| Docker local | Publique el puerto clásico del contenedor en loopback; use el puerto publicado. |

No hace falta instalar MySQL 8.4 adicionalmente. Ambos modos admiten MySQL/MariaDB compatible. No ejecute simultáneamente
dos servidores que intenten escuchar en el mismo puerto.

En el cliente SQL, puede consultar:

~~~sql
SELECT VERSION(), @@port;
~~~

Desde PowerShell, en la raíz del proyecto:

~~~powershell
.\INICIAR.bat --detectar
.\INICIAR.bat --detectar --puerto 3310
~~~

Elija el puerto real; 3306 es solo el valor habitual. El saludo TCP no
confirma las credenciales. El asistente no inicia servicios externos.

## Primera instalación y acceso

Seleccione la opción 3 del menú o ejecute, comprobando el éxito de cada etapa:

~~~powershell
.\INICIAR.bat --preparar
.\INICIAR.bat --migrar
.\INICIAR.bat --inicializar
.\INICIAR.bat --existente
~~~

En --preparar indique motor, base dedicada, usuario SQL no root y puerto.
Si necesita crear la cuenta, elija una clave nueva de al menos 12 caracteres
o permita que se genere; para una cuenta existente introduzca su clave
actual. El instalador no restablece contraseñas. Cuando se solicite autorización
administrativa, utilice una cuenta con permisos suficientes sobre el servidor;
la clave administrativa no se guarda. Una clave administrativa vacía solo
funciona si esa cuenta realmente la acepta. No deje una cuenta administrativa
sin contraseña fuera de un entorno local aislado.

--migrar aplica el esquema previa confirmación; respalde una base existente.
--inicializar es opcional y está destinado a bases nuevas: permite crear el
administrador de negocio y los roles, con datos de demostración opcionales.
La contraseña SQL no es la contraseña de inicio de sesión de la web.

En ejecuciones posteriores elija 1 o --existente. La web escucha en
http://127.0.0.1:5173/ y la API en http://127.0.0.1:8000/. Mantenga abierta la
consola y presione Enter para detener el sistema. En el menú, 0 sale.

## Demo automática sin MySQL 8.4 obligatorio

Inicie su servidor compatible y ejecute `.\INICIAR.bat --demo` (opción 7).
Si usa un puerto distinto, indique `--demo --puerto 3310` con su puerto real.
En el primer inicio se pide autorización, CA TLS si procede y credenciales administrativas SQL.
Se generan una base y cuenta SQL exclusivas, un perfil DPAPI y tres cuentas web:
administrador, gerencia y hernan, con la contraseña inicial **DemoSegura123!**.
La consola las muestra después del arranque. Esta clave conocida solo se usa
en la base ficticia local. No se restablecen contraseñas modificadas.
En siguientes arranques se reutiliza el perfil y no se pide la clave administrativa.

El perfil vive en %LOCALAPPDATA%\FrioAustralTrack\demo-v2. La demo antigua
demo-v1 se conserva, pero no se migra automáticamente. Si hubo una creación
parcial, conserve el perfil y los datos, y consulte --diagnosticar demo.
No se usa ni se modifica backend/.env.

## Referencia de comandos

Todos se ejecutan como argumentos de INICIAR.bat.

| Argumento | Función / destino |
|---|---|
| Sin argumentos / --menu | Menú interactivo |
| --ayuda / --help | Ayuda del lanzador |
| --existente | Inicia la instalación local configurada; no migra ni carga datos automáticamente |
| --demo | Demo aislada con datos ficticios en MySQL/MariaDB local |
| --demo --puerto 3310 | Selecciona un puerto específico para crear la demo |
| --detectar | Inventario local sin iniciar servicios |
| --detectar --puerto 3310 | Añade un puerto de sondeo; se puede repetir |
| --detectar --comprobar-configuracion | Prueba las credenciales locales; requiere dependencias |
| --preparar / --configurar | Configura una instalación local y prepara permisos con autorización |
| --migrar | Aplica migraciones de la instalación existente con confirmación |
| --inicializar | Inicializa cuentas y roles de una base nueva migrada |
| --diagnosticar demo | Diagnóstico histórico y archivos de la demo |
| --diagnosticar existente | Prueba de lectura y autenticación de la instalación local |
| --diagnosticar | Equivale a diagnosticar demo |
| --perfiles | Submenú de perfiles cifrados |
| --perfiles listar | Lista nombres de perfiles de esta copia |
| --perfiles guardar NOMBRE | Guarda una copia cifrada del backend/.env |
| --perfiles restaurar NOMBRE | Recupera un perfil con respaldo previo y confirmación |
| --perfiles proteger | Cifra DB_PASSWORD del .env activo |
| --verificar | Ejecuta las pruebas en la demo aislada, no en la base externa |
| --simular | Inicia la simulación de la demo aislada |
| --django COMANDO | Ejecuta manage.py dentro de la demo aislada |
| --offline COMANDO | Cliente de campo; requiere entorno Python preparado |
| --existente --sin-navegador | Inicia la instalación existente sin abrir pestaña |
| --demo --sin-navegador | Inicia la demo sin abrir pestaña |

--sin-navegador sin otro modo conserva el comportamiento histórico de la
demo. Para automatizar, indique explícitamente --existente o --demo. Los
modos principales son excluyentes; --puerto acompaña a --detectar o --demo; --comprobar-configuracion solo acompaña a --detectar. Una interrupción del proceso de inicio devuelve
130; una salida normal del menú devuelve 0. No trate una operación interrumpida
como una instalación completada.

## Diagnóstico rápido

~~~powershell
.\INICIAR.bat --diagnosticar existente
Get-Content "$env:LOCALAPPDATA\FrioAustralTrack\diagnostico\ultimo.log"
~~~

Para la demo sustituya existente por demo. El diagnóstico no modifica la
base, no comprueba todos los permisos DDL ni todas las migraciones, y
no inicia MySQL. El registro original de MySQL puede contener secretos;
revíselo antes de compartirlo.

| Síntoma | Acción |
|---|---|
| 2002 / 2003 | Compruebe servicio, host y puerto; use --detectar |
| 1045 / 1698 | Compruebe cuenta, clave y host autorizado |
| 1044 / 1142 | Revise permisos de la cuenta dedicada |
| 1049 | Compruebe DB_NAME; prepare un esquema dedicado si procede |
| 1273 / 1193 | Compruebe versión y compatibilidad SQL |
| 2026 / 3159 | Compruebe TLS y CA; no desactive la validación |
| Historial Django ausente | Compruebe el destino y aplique --migrar |
| Servidor compatible no localizado | Inicie MySQL/MariaDB y confirme el puerto con --detectar |
| Puerto 8000 / 5173 ocupado | Detenga la instancia anterior; no finalice procesos desconocidos |
| DPAPI no descifra | Use la cuenta Windows original o configure la clave SQL de forma segura |

La [guía de instalación](instalacion_windows.md) incluye más detalles.

## Perfiles, cambio de instalación y recuperación

Guarde primero la configuración funcional con --perfiles guardar NOMBRE.
Si necesita configurar otra base, detenga la aplicación y prepare un
backend/.env distinto con sus propias claves de Django, MFA y firma;
el configurador conserva un .env existente y no lo sobrescribe. Diagnostique
la nueva conexión antes de guardar su perfil. Para volver, restaure el perfil
anterior y vuelva a diagnosticar. No copie un valor DPAPI a otra cuenta
o equipo; use las credenciales SQL válidas para esa instalación.

La contraseña SQL de configuraciones nuevas se protege con DPAPI. Los demás
secretos del .env activo no se cifran automáticamente. El perfil respaldado
sí se cifra completo. Respalde aparte la base SQL, las claves PEM, los archivos
CA, frontend/.env y los datos de la aplicación. Un perfil no es un respaldo
de datos ni permite recuperar una clave SQL perdida. No elimine el perfil ni el esquema de la demo para resolver errores de conexión.

## Límites de esta entrega

El lanzador está destinado a desarrollo local en Windows, no al
aprovisionamiento remoto de producción. La detección no explora redes.
Los contenedores de CI prueban motores SQL, no cada panel de administración.
La ejecución integral en Windows y las pruebas de integración deben
verificarse en los resultados de CI y mediante la lista de aceptación final.
