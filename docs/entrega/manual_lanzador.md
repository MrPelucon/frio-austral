# Referencia del lanzador

[Índice general](../../README.md) · [Instalación](instalacion_windows.md)

Ejecute desde PowerShell en la raíz del proyecto. En una consola interactiva, INICIAR.bat sin argumentos abre el menú. Los modos principales son excluyentes.

## Menú

| Opción | Acción |
|---|---|
| 1 | Iniciar sistema con servidor existente |
| 2 | Detectar servidores locales |
| 3 | Asistente de instalación MySQL/MariaDB |
| 4 | Preparar base de datos y permisos |
| 5 | Aplicar migraciones |
| 6 | Diagnosticar errores (existente o demo) |
| 7 | Iniciar demo automática MySQL/MariaDB |
| 8 | Ejecutar pruebas de la demo |
| 9 | Inicializar usuarios y roles de una base nueva |
| 10 | Simular flota en la demo |
| 11 | Administrar perfiles de conexión protegidos |
| 0 | Salir |

## Referencia

Cada argumento se añade después de .\INICIAR.bat.

| Argumento | Destino y efecto |
|---|---|
| --menu | Menú interactivo |
| --ayuda / --help | Ayuda |
| --detectar | Inventario y sondeo SQL local, sin modificar servidores |
| --detectar --puerto 3310 | Añade un puerto; puede repetirse |
| --detectar --comprobar-configuracion | Prueba autenticación de backend/.env, requiere dependencias |
| --preparar / --configurar | Configuración local y aprovisionamiento autorizado |
| --migrar | Migración confirmada de la base existente |
| --inicializar | Roles y administrador de base de trabajo vacía |
| --existente | Iniciar base de trabajo; sin migrar ni sembrar automáticamente |
| --demo | Iniciar o preparar demo aislada con datos ficticios |
| --demo --puerto 3310 | Seleccionar puerto específico en la creación; no cambia un perfil ya guardado |
| --diagnosticar demo | Diagnóstico de demo, perfil e identidad sin escritura SQL |
| --diagnosticar existente | Diagnóstico de configuración local, autenticación y lectura de historial de migraciones |
| --diagnosticar | Equivale a --diagnosticar demo |
| --perfiles | Submenú de configuración cifrada |
| --perfiles listar | Lista perfiles de esta copia |
| --perfiles guardar NOMBRE | Guarda backend/.env cifrado, sin sobrescribir otro perfil |
| --perfiles restaurar NOMBRE | Recupera perfil con confirmación y respaldo previo |
| --perfiles proteger | Protege DB_PASSWORD del archivo activo mediante DPAPI |
| --simular | Inicia demo con simulación térmica y movimiento |
| --verificar | Ejecuta verificaciones en el esquema de demo y pruebas temporales, y compila React |
| --django COMANDO | Ejecuta comandos manage.py dentro de la demo, no en la base de trabajo |
| --offline COMANDO | Cliente de campo, requiere entorno Python preparado |
| --existente --sin-navegador | Inicia sin abrir navegador |
| --demo --sin-navegador | Inicia demo sin abrir navegador |

No use --django para intervenir una base de trabajo. No use --verificar sobre una instalación productiva. El verificador rechaza un esquema de pruebas preexistente. El modo --offline se puede ejecutar en una terminal adicional. --puerto acompaña a --detectar o --demo; --comprobar-configuracion solo a --detectar. Use explícitamente --existente o --demo para automatizar; el menú requiere entrada interactiva.

## Ejemplos

~~~powershell
.\INICIAR.bat --ayuda
.\INICIAR.bat --detectar
.\INICIAR.bat --diagnosticar existente
.\INICIAR.bat --existente
~~~

Simulación y verificación, con el sistema detenido:

~~~powershell
.\INICIAR.bat --simular
.\INICIAR.bat --verificar
.\INICIAR.bat --django check
~~~

El comando --django puede modificar la demo según el subcomando utilizado. Consulte su ayuda y no ejecute comandos destructivos. Para el cliente de campo consulte [operación](manual_usuario.md). Código de salida 0 indica que el proceso terminó normalmente, 1 indica fallo, 130 interrupción; una inicialización omitida por decisión del usuario puede terminar normalmente sin crear cuentas. Compruebe el mensaje y el resultado real.
