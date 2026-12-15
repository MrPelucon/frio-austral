"""Resumen de registros históricos y persistencia del último diagnóstico."""
from datetime import datetime, timezone
import os
from pathlib import Path
import re
import tempfile

LOG_PATTERNS = (
    (r"address already in use|bind on tcp/ip port|10048", "Puerto de la demo posiblemente ocupado. Cierre la instancia anterior y revise --detectar."),
    (r"access denied|authentication failed", "El registro contiene un rechazo de autenticación. Revise el perfil de la demo; no borre sus datos."),
    (r"permission denied|access is denied|operating system error number 5", "Posible falta de permisos de Windows sobre la carpeta privada."),
    (r"data dictionary initialization failed|unable to lock|innodb.*corrupt", "Posible problema de archivos InnoDB o del directorio de datos. Conserve una copia y revise el registro original."),
    (r"unknown variable|unknown option", "Opciones de arranque no reconocidas. Revise la versión y configuración del servidor SQL."),
)


def summarize_log(path):
    """Lee únicamente el final; nunca devuelve ni imprime líneas originales."""
    if not path.is_file():
        return []
    with path.open("rb") as source:
        source.seek(0, os.SEEK_END)
        source.seek(max(0, source.tell() - 65536))
        text = source.read(65536).decode("utf-8", errors="replace")
    return [message for pattern, message in LOG_PATTERNS if re.search(pattern, text, re.I)]


def diagnostic_home():
    return Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "FrioAustralTrack" / "diagnostico"


def save_report(checks):
    """Sobrescribe atómicamente el último diagnóstico, sin crecimiento ilimitado."""
    directory = diagnostic_home()
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "ultimo.log"
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory,
                                         prefix="diagnostico-", delete=False) as stream:
            temp = Path(stream.name)
            stream.write(datetime.now(timezone.utc).isoformat() + "\n")
            for check in checks:
                stream.write(f"[{check.level}] {check.message}\n")
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
    return path
