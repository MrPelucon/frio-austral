"""Operaciones explícitas sobre perfiles locales; no ejecuta SQL."""
from io import StringIO
from pathlib import Path

from scripts.database.profiles import (
    atomic_write, list_profiles, private_home, protect_env_password,
    restore_profile, save_profile,
)
from scripts.local_policy import validate_local


def parse_env(data):
    from dotenv import dotenv_values
    return dotenv_values(stream=StringIO(data.decode("utf-8")), interpolate=False)


def validate_snapshot(data):
    config = parse_env(data)
    validate_local(config)
    for key in ("FRIOTRACK_CERTIFICATE_SIGNING_KEY_FILE", "DB_SSL_CA"):
        if config.get(key) and not Path(config[key]).is_file():
            raise ValueError(f"No está disponible el archivo de {key}; recupérelo antes de restaurar.")


def run(root, args, read=input):
    root = Path(root)
    home = private_home(root)
    env = root / "backend" / ".env"
    if not args:
        print("Perfiles: 1. Listar | 2. Guardar | 3. Restaurar | 4. Proteger contraseña SQL | 0. Volver")
        action = read("Seleccione: ").strip()
        if action == "0":
            return 0
        if action not in {"1", "2", "3", "4"}:
            raise ValueError("Opción de perfiles inválida.")
        args = [{"1": "listar", "2": "guardar", "3": "restaurar", "4": "proteger"}[action]]
        if action in {"2", "3"}:
            args.append(read("Nombre del perfil: ").strip())
    action = args[0]
    if action == "listar" and len(args) == 1:
        names = list_profiles(home)
        print("Perfiles cifrados de esta copia:", ", ".join(names) or "(ninguno)")
    elif action == "guardar" and len(args) == 2:
        if not env.is_file():
            raise ValueError("Falta backend/.env; ejecute --preparar.")
        data = env.read_bytes()
        validate_snapshot(data)
        save_profile(home, args[1], data)
        print("Perfil cifrado guardado. No se guardaron contraseñas administrativas.")
    elif action == "restaurar" and len(args) == 2:
        print("Se reemplazará backend/.env; se respaldará la configuración actual de forma cifrada.")
        if read("¿Restaurar el perfil elegido? [s/N]: ").strip().lower() not in {"s", "si", "sí"}:
            print("Restauración cancelada.")
            return 1
        backup = restore_profile(home, args[1], env, validate_snapshot)
        print("Perfil restaurado. Compruebe la conexión con --diagnosticar existente antes de iniciar.")
        if backup:
            print("Perfil anterior guardado como:", backup)
    elif action == "proteger" and len(args) == 1:
        if not env.is_file():
            raise ValueError("Falta backend/.env; ejecute --preparar.")
        data = env.read_bytes()
        validate_snapshot(data)
        updated = protect_env_password(data, parse_env)
        if updated == data:
            print("La contraseña SQL ya está protegida.")
            return 0
        if read("¿Proteger la contraseña SQL con DPAPI de esta cuenta Windows? [s/N]: ").strip().lower() not in {"s", "si", "sí"}:
            return 1
        atomic_write(env, updated, replace=True)
        print("Contraseña SQL protegida. Las demás variables permanecen sin cambios.")
    else:
        raise ValueError("Uso: --perfiles listar | guardar NOMBRE | restaurar NOMBRE | proteger")
    return 0
