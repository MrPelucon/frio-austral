"""Migración explícita de una instalación local existente, sin cargar datos demo."""
import os
import sys

from scripts.database.errors import format_sql_error, sql_code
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
    sys.path.insert(0, str(ROOT / "backend"))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
    import django
    from django.core.management import call_command
    django.setup()
    call_command("migrate", interactive=False)
    print("Migraciones completadas. Ejecute INICIAR.bat --existente.")
    return 0


def main():
    import MySQLdb
    from django.db import DatabaseError
    from django.core.management.base import CommandError
    try:
        return run()
    except (KeyboardInterrupt, EOFError):
        print("Migración cancelada.")
    except (MySQLdb.Error, DatabaseError) as exc:
        print(format_sql_error(sql_code(exc)))
    except ValueError as exc:
        print(str(exc))
    except CommandError:
        print("Django rechazó la migración. Revise la configuración y el historial; no se eliminarán tablas automáticamente.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
