"""Migración explícita de una instalación local existente, sin cargar datos demo."""
import subprocess
import sys

from scripts.database.provisioning import check_migration_target, checked_configuration
from scripts.local_policy import validate_local
from scripts.local_setup import ROOT, effective_backend_config, yes


def run():
    config = effective_backend_config()
    validate_local(config)
    config = checked_configuration(config)
    engine, version = check_migration_target(config)
    print(f"Destino: {config['DB_HOST']}:{config['DB_PORT']} / {config['DB_NAME']}")
    print(f"Motor: {engine} {version}")
    print("Las migraciones pueden modificar tablas existentes. Conserve una copia de seguridad.")
    if not yes("¿Aplicar las migraciones Django pendientes en esta base?"):
        print("Migración cancelada sin aplicar cambios.")
        return 1
    # Usa el mismo entorno y archivo .env; no ejecuta el modo demo.
    subprocess.run([sys.executable, "manage.py", "migrate", "--noinput"],
                   cwd=ROOT, check=True)
    print("Migraciones completadas. Ejecute INICIAR.bat --existente.")
    return 0


def main():
    import MySQLdb
    try:
        return run()
    except (KeyboardInterrupt, EOFError):
        print("Migración cancelada.")
    except MySQLdb.Error as exc:
        code = exc.args[0] if exc.args and isinstance(exc.args[0], int) else "desconocido"
        print(f"No se pudo verificar el destino SQL (código {code}).")
    except ValueError as exc:
        print(str(exc))
    except subprocess.CalledProcessError:
        print("Falló una migración. Revise el error anterior; no se eliminarán tablas automáticamente.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
