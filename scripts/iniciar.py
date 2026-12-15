"""Punto de entrada del único lanzador de instalación, demo y verificación."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "frontend"


def install_if_changed(stamp, inputs, command, cwd, version, ready):
    hashed = hashlib.sha256(version.encode())
    for path in inputs:
        hashed.update(path.read_bytes())
    expected = hashed.hexdigest()
    if ready and stamp.is_file() and stamp.read_text(encoding="ascii") == expected:
        return
    subprocess.run(command, cwd=cwd, check=True)
    stamp.write_text(expected, encoding="ascii")

def install_python_dependencies():
    if sys.version_info < (3, 10):
        raise RuntimeError("Se requiere Python 3.10 o posterior. Se recomienda Python 3.12.")
    requirements = ROOT / "backend/requirements.txt"
    install_if_changed(Path(sys.prefix) / ".frio-python", [requirements],
                       [sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
                        "-r", str(requirements)], ROOT, sys.version, True)


def install_dependencies():
    if sys.version_info < (3, 10):
        raise RuntimeError("Se requiere Python 3.10 o posterior. Se recomienda Python 3.12.")
    npm = shutil.which("npm.cmd")
    if not npm or not shutil.which("node"):
        raise RuntimeError("Instale Node.js con npm y vuelva a abrir INICIAR.bat.")
    version = subprocess.check_output(["node", "-p", "process.versions.node"], text=True).strip()
    if tuple(map(int, version.split(".")[:2])) < (22, 12):
        raise RuntimeError("Se requiere Node.js 22.12 o posterior.")

    install_python_dependencies()
    node_modules = WEB / "node_modules"
    install_if_changed(node_modules / ".frio-node", [WEB / "package.json", WEB / "package-lock.json"],
                       [npm, "ci", "--no-audit", "--no-fund", "--loglevel=error"], WEB, version,
                       (node_modules / "vite/bin/vite.js").is_file())


def credentials_banner(profile):
    from django.contrib.auth import get_user_model
    from scripts.demo_profile import USERS
    users = get_user_model().objects.in_bulk(USERS, field_name="username")
    print("\nCredenciales de demostración\n")
    print("Recuperación: usuario@demo.invalid. Buzón local de prueba:", os.environ["FRIOTRACK_MAILBOX"])
    print(f"  {'Rol':<15} {'Usuario':<16} Contraseña")
    for username, role in USERS.items():
        user = users.get(username)
        password = profile["users"][username]
        if not user or not user.is_active:
            note = "cuenta no disponible"
        elif not user.check_password(password):
            note = "usa la contraseña actualizada de esta cuenta"
        else:
            note = password
        print(f"  {role:<15} {username:<16} {note}")


def verify():
    from django.db import connection
    # El esquema de pruebas queda reservado al verificador. Nunca reutilizar una BD ya presente.
    with connection.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM information_schema.schemata WHERE schema_name=%s",
                    ["test_" + connection.settings_dict["NAME"]])
        if cur.fetchone()[0]:
            raise RuntimeError("El esquema temporal de pruebas ya existe. Revíselo antes de verificar.")
    for args in (["manage.py", "check"], ["manage.py", "makemigrations", "--check", "--dry-run"],
                 ["manage.py", "test", "tracker", "api", "monitoring", "incidents", "accounts", "--noinput"],
                 ["-m", "pytest", "-q", "tests"]):
        subprocess.run([sys.executable, *args], cwd=ROOT, check=True)
    for name in ("dashboard.js", "driver.js"):
        subprocess.run(["node", "--check", str(ROOT / "backend/static/js" / name)], check=True)
    npm = shutil.which("npm.cmd")
    subprocess.run([npm, "test"], cwd=WEB, check=True)
    subprocess.run([npm, "run", "build"], cwd=WEB, check=True)
    if (ROOT / "informe").is_dir():
        fingerprint = "f03794f344c743be977a89f56ffeefed5ea82b89f025dce72c0b82f02fcf57bb"
        proof = "docs/qa/evidencias/"
        documents = [
            (["informe/Informe Frio-Austral Track.pdf"], "informe-final.pdf.sig"),
            ([proof + "certificado-ruta-qa.pdf", proof + "manifiesto-ruta-qa.json"], "certificado-ruta-qa.pdf.sig"),
        ]
        for inputs, signature in documents:
            subprocess.run([sys.executable, "-m", "qa.verificar_certificado", *inputs, "--huella", fingerprint,
                            "--firma-exacta", proof + signature], cwd=ROOT, check=True)


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--perfiles", nargs="*", metavar="ACCION", help="Administrar perfiles cifrados de conexión local.")
    mode.add_argument("--menu", action="store_true", help="Abrir el menú interactivo de inicio.")
    mode.add_argument("--demo", action="store_true", help="Iniciar la demo automática en MySQL/MariaDB local.")
    mode.add_argument("--inicializar", action="store_true", help="Inicializar roles y cuentas en una base local nueva.")
    mode.add_argument("--diagnosticar", nargs="?", const="demo", choices=("demo", "existente"),
                      help="Diagnóstico de solo lectura de la demo o del servidor local configurado.")
    mode.add_argument("--preparar", "--configurar", action="store_true", help="Configurar y aprovisionar una base MySQL/MariaDB local.")
    mode.add_argument("--migrar", action="store_true", help="Aplicar migraciones en la base local configurada, previa confirmación.")
    mode.add_argument("--detectar", action="store_true", help="Detectar instalaciones y servidores locales sin modificarlos.")
    mode.add_argument("--verificar", action="store_true", help="Ejecutar las pruebas y compilar React.")
    mode.add_argument("--simular", action="store_true", help="Iniciar con simulación de la flota.")
    mode.add_argument("--existente", action="store_true", help="Iniciar usando los .env de la instalación anterior.")
    mode.add_argument("--django", nargs=argparse.REMAINDER, metavar="COMANDO", help="Ejecutar manage.py en la demo.")
    mode.add_argument("--offline", nargs=argparse.REMAINDER, metavar="COMANDO", help="Usar el cliente de campo.")
    parser.add_argument("--sin-navegador", action="store_true", help="Iniciar sin abrir otra pestaña.")
    parser.add_argument("--puerto", action="append", default=[], metavar="PUERTO", help="Puerto TCP adicional para --detectar o --demo; se puede repetir.")
    parser.add_argument("--comprobar-configuracion", action="store_true", help="Con --detectar, probar las credenciales del backend/.env local.")
    parser.add_argument("--ayuda", action="help", help="Mostrar ayuda.")
    args = parser.parse_args()
    if args.menu and (args.sin_navegador or args.puerto or args.comprobar_configuracion):
        parser.error("--menu no admite modificadores de otras opciones.")
    if args.menu or len(sys.argv) == 1:
        if not sys.stdin.isatty():
            parser.error("El menú requiere una consola interactiva. Use --existente o --demo explícitamente.")
        from scripts.launcher_menu import run_menu
        sys.exit(run_menu(ROOT))
    if args.comprobar_configuracion and not args.detectar:
        parser.error("--comprobar-configuracion requiere --detectar.")
    if args.puerto and not (args.detectar or args.demo):
        parser.error("--puerto requiere --detectar o --demo.")
    if args.diagnosticar:
        from scripts.database.diagnostics import report
        sys.exit(report(ROOT, args.diagnosticar))
    if args.detectar:
        from scripts.database.configuration import parse_port
        from scripts.database.discovery_cli import report
        try:
            ports = [parse_port(port) for port in args.puerto]
        except ValueError as exc:
            parser.error(str(exc))
        sys.exit(report(ROOT, ports, args.comprobar_configuracion))
    if os.name != "nt":
        raise RuntimeError("INICIAR.bat está diseñado para Windows.")
    if args.offline is not None:
        if not (Path(sys.prefix) / ".frio-python").is_file():
            raise RuntimeError("Complete el primer inicio de la demo antes de usar el cliente de campo.")
        subprocess.run([sys.executable, "-m", "offline_client", *args.offline], cwd=ROOT, check=True)
        return
    def interrupt(signum, frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGBREAK, interrupt)
    print("FRÍO-AUSTRAL TRACK  |  Monitoreo de cadena de frío\n[1/3] Preparando componentes…", flush=True)

    from contextlib import nullcontext
    from io import StringIO
    from scripts.demo_profile import exclusive
    from scripts.database.demo_external import demo_directory, prepare_demo, configure_django
    from scripts.database.configuration import parse_port
    from scripts.local_start import serve
    directory = demo_directory()
    if directory.is_relative_to(ROOT):
        raise RuntimeError("El directorio privado de la demo debe estar fuera del proyecto.")
    from scripts.database.profiles import private_home
    # Bloqueo por copia del proyecto, independiente de FRIOTRACK_DEMO_HOME.
    with exclusive(private_home(ROOT)), exclusive(directory):
        if args.perfiles is not None:
            install_python_dependencies()
            from scripts.database.profile_cli import run as profile_command
            sys.exit(profile_command(ROOT, args.perfiles))
        if args.preparar or args.migrar:
            install_python_dependencies()
            module = "scripts.local_setup" if args.preparar else "scripts.database.migration_cli"
            sys.exit(subprocess.run([sys.executable, "-m", module], cwd=ROOT).returncode)
        if args.inicializar:
            install_python_dependencies()
        else:
            install_dependencies()
        import django
        from django.core.management import call_command
        print("[2/3] Preparando base MySQL/MariaDB…", flush=True)
        if args.existente or args.inicializar:
            from scripts.local_setup import effective_backend_config, check_frontend
            from scripts.local_policy import validate_local
            os.environ.pop("FRIOTRACK_DEMO_MODE", None)
            validate_local(effective_backend_config())
            check_frontend()
            database = nullcontext()
        else:
            profile = prepare_demo(directory, [parse_port(port) for port in args.puerto])
            configure_django(directory, profile)
            database = nullcontext()
        with database:
            sys.path.insert(0, str(ROOT / "backend"))
            os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
            django.setup()
            if args.existente or args.inicializar:
                try:
                    call_command("migrate", check_unapplied=True, interactive=False, verbosity=0)
                except SystemExit as exc:
                    if exc.code:
                        raise RuntimeError("Hay migraciones pendientes. Ejecute INICIAR.bat --migrar antes de iniciar o inicializar.") from exc
                    raise
                if args.inicializar:
                    from django.core.management.base import CommandError
                    try:
                        call_command("bootstrap_local")
                    except CommandError as exc:
                        raise RuntimeError(str(exc)) from exc
                    return
                banner = lambda: print("Instalación existente: ingresa con tus credenciales habituales.")
            else:
                from accounts.management.commands.bootstrap_local import is_empty, initialize_accounts
                from contextlib import redirect_stdout
                call_command("migrate", interactive=False, verbosity=0)
                if is_empty():
                    with redirect_stdout(StringIO()):
                        users = profile["users"]
                        initialize_accounts(users["administrador"], users["gerencia"], users["hernan"])
                from tracker.demo_manifest import complete_demo_manifest, ensure_driver_demo_today
                marker = directory / "manifiesto-demo-v2"
                if not marker.exists():
                    complete_demo_manifest()
                    marker.touch()
                ensure_driver_demo_today()
                banner = lambda: credentials_banner(profile)
            if args.verificar:
                print("[3/3] Verificando el proyecto…", flush=True)
                verify()
            elif args.django is not None:
                if not args.django:
                    parser.error("Indique el comando después de --django.")
                subprocess.run([sys.executable, "manage.py", *args.django], cwd=ROOT, check=True)
            else:
                print("[3/3] Iniciando Django y React…", flush=True)
                serve(directory, args.simular, not args.sin_navegador, banner)


if __name__ == "__main__":
    try:
        run()
    except KeyboardInterrupt:
        print("\nOperación interrumpida.")
        sys.exit(130)
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError) as error:
        print(f"No se pudo completar el inicio: {error}", file=sys.stderr)
        print("Ejecute INICIAR.bat --diagnosticar demo o --diagnosticar existente.", file=sys.stderr)
        sys.exit(1)
    except Exception as error:
        from scripts.database.errors import format_sql_error, sql_code
        if type(error).__module__ in {"MySQLdb._exceptions", "django.db.utils"}:
            print(format_sql_error(sql_code(error)), file=sys.stderr)
        else:
            print("No se pudo completar el inicio (" + type(error).__name__ + ").", file=sys.stderr)
        print("Ejecute INICIAR.bat --diagnosticar demo o --diagnosticar existente.", file=sys.stderr)
        sys.exit(1)
