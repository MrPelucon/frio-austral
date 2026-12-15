"""Perfiles cifrados de backend/.env, separados por copia del proyecto."""
import hashlib
import os
from pathlib import Path
import re
import tempfile
import uuid

from scripts.database.secret_storage import PREFIX, seal_password, windows_protect

NAME = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}\Z")


def project_key(root):
    identity = os.path.normcase(str(Path(root).resolve()))
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]


def private_home(root):
    return Path(os.environ["LOCALAPPDATA"]) / "FrioAustralTrack" / "instalaciones" / project_key(root)


def profile_path(home, name):
    if not NAME.fullmatch(name) or name.upper() in {"CON", "PRN", "AUX", "NUL"} or re.fullmatch(r"(COM|LPT)[1-9]", name.upper()):
        raise ValueError("Nombre de perfil inválido: use letras, números, guion o guion bajo.")
    return Path(home) / "perfiles" / (name.lower() + ".dpapi")


def atomic_write(path, data, *, replace):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not replace and path.exists():
        raise ValueError("El perfil ya existe; elija otro nombre.")
    pending = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            pending = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if replace:
            os.replace(pending, path)
        else:
            # Publicación exclusiva sin sobrescribir un nombre ya utilizado.
            os.link(pending, path)
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)


def list_profiles(home):
    return sorted(p.stem for p in (Path(home) / "perfiles").glob("*.dpapi") if p.is_file())


def save_profile(home, name, data, protect=windows_protect):
    path = profile_path(home, name)
    atomic_write(path, protect(data), replace=False)


def load_profile(home, name, protect=windows_protect):
    path = profile_path(home, name)
    if not path.is_file():
        raise ValueError("Perfil no encontrado.")
    try:
        return protect(path.read_bytes(), decrypt=True)
    except (OSError, ImportError, AttributeError) as exc:
        raise ValueError("Perfil ilegible. Use la cuenta de Windows original; no se modificó la configuración.") from exc


def restore_profile(home, name, env_path, validate, protect=windows_protect):
    """Valida antes de escribir y respalda el archivo activo sin sobrescribir perfiles."""
    data = load_profile(home, name, protect)
    validate(data)
    env_path = Path(env_path)
    backup = None
    if env_path.exists():
        backup = "respaldo-" + uuid.uuid4().hex
        save_profile(home, backup, env_path.read_bytes(), protect)
    atomic_write(env_path, data, replace=True)
    return backup


def protect_env_password(data, parse, protect=windows_protect):
    """Cambia únicamente una asignación simple y comprueba que el resto no varíe."""
    before = parse(data)
    password = before.get("DB_PASSWORD") or ""
    text = data.decode("utf-8")
    lines = text.splitlines(keepends=True)
    matches = [i for i, line in enumerate(lines) if re.match(r"^\s*(?:export\s+)?DB_PASSWORD\s*=", line)]
    if len(matches) != 1:
        raise ValueError("Se requiere exactamente una asignación DB_PASSWORD de una línea.")
    index = matches[0]
    # Una contraseña multilinea puede dejar restos en texto plano al reemplazar solo la primera línea.
    # Comprobar la asignación aislada evita también aceptar continuaciones ambiguas.
    if any(ch in password for ch in ("\r", "\n", "\0")) or parse(lines[index].encode("utf-8")).get("DB_PASSWORD") != password:
        raise ValueError("DB_PASSWORD debe estar en una sola línea válida; no se modificó el archivo.")
    if password.startswith(PREFIX):
        return data
    ending = "\r\n" if lines[index].endswith("\r\n") else "\n" if lines[index].endswith("\n") else ""
    encrypted = seal_password(password, protect)
    lines[index] = "DB_PASSWORD='" + encrypted + "'" + ending
    updated = "".join(lines).encode("utf-8")
    expected = dict(before, DB_PASSWORD=encrypted)
    if dict(parse(updated)) != expected:
        raise ValueError("Formato .env ambiguo; no se modificó el archivo.")
    return updated
