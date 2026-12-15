"""Inventario local de instalaciones y servidores MySQL/MariaDB, sin modificarlos."""
from dataclasses import dataclass
import os
from pathlib import Path
import re
import shutil
import socket

from scripts.database.configuration import parse_port

SERVER_NAMES = ("mysqld.exe", "mariadbd.exe")
CLIENT_NAMES = ("mysql.exe", "mariadb.exe")
DEFAULT_PORTS = (3306, 3307, 3308)


@dataclass(frozen=True)
class Installation:
    path: Path
    source: str
    kind: str


@dataclass(frozen=True)
class Endpoint:
    port: int
    status: str
    version: str = ""
    engine: str = ""


def installation_patterns(environment):
    """Rutas habituales; el PATH y los servicios cubren instalaciones personalizadas."""
    drive = environment.get("SystemDrive", "C:") + "/"
    roots = [Path(drive)]
    for name in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432"):
        if environment.get(name):
            roots.append(Path(environment[name]))
    patterns = (
        "MySQL/MySQL Server */bin", "MariaDB*/bin",
        "xampp/mysql/bin", "laragon/bin/mysql/*/bin",
        "laragon/bin/mariadb/*/bin", "wamp64/bin/mysql/*/bin",
        "wamp64/bin/mariadb/*/bin", "wamp/bin/mysql/*/bin",
        "wamp/bin/mariadb/*/bin",
    )
    for root in roots:
        for pattern in patterns:
            try:
                yield from root.glob(pattern)
            except OSError:
                continue


def service_executable(command):
    """Extrae solo la ruta del ejecutable, nunca ejecuta argumentos de un servicio."""
    command = os.path.expandvars(command or "").strip()
    match = re.match(r'^"([^"]+)"|^(.+?\.exe)(?:\s|$)', command, re.I)
    if not match:
        return None
    path = Path(match.group(1) or match.group(2))
    if path.name.lower() in SERVER_NAMES:
        return path
    return None


def registered_services():
    """Lee el registro de Windows, sin arrancar ni detener servicios."""
    if os.name != "nt":
        return
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"SYSTEM\CurrentControlSet\Services") as services:
            count = winreg.QueryInfoKey(services)[0]
            for index in range(count):
                try:
                    name = winreg.EnumKey(services, index)
                    with winreg.OpenKey(services, name) as entry:
                        command, _ = winreg.QueryValueEx(entry, "ImagePath")
                    binary = service_executable(command)
                    if binary:
                        yield name, binary
                except OSError:
                    continue
    except OSError:
        return


def discover_installations(environment=None):
    environment = os.environ if environment is None else environment
    found = {}

    def add(path, source):
        try:
            path = Path(path).resolve()
            if not path.is_file():
                return
        except OSError:
            return
        key = str(path).casefold()
        kind = "servidor" if path.name.lower() in SERVER_NAMES else "cliente"
        found.setdefault(key, Installation(path, source, kind))

    for name in SERVER_NAMES + CLIENT_NAMES:
        path = shutil.which(name, path=environment.get("PATH", ""))
        if path:
            add(path, "PATH")
    for name, path in registered_services():
        add(path, "servicio Windows: " + name)
    for folder in installation_patterns(environment):
        for name in SERVER_NAMES + CLIENT_NAMES:
            add(folder / name, "ruta habitual")
    return sorted(found.values(), key=lambda item: (item.kind != "servidor", str(item.path).casefold()))


def version_details(version):
    """Interpreta la versión anunciada; no prueba autenticación ni compatibilidad funcional."""
    engine = "mariadb" if "mariadb" in version.lower() else "mysql"
    candidate = version
    if engine == "mariadb" and version.startswith("5.5.5-"):
        candidate = version[6:]
    match = re.match(r"^(\d+)\.(\d+)\.(\d+)", candidate)
    if not match:
        return engine, None
    return engine, tuple(map(int, match.groups()))


def supported_version(version):
    engine, numbers = version_details(version)
    if numbers is None:
        return None
    minimum = (10, 5, 0) if engine == "mariadb" else (8, 0, 11)
    return numbers >= minimum


def read_exact(stream, size):
    result = bytearray()
    while len(result) < size:
        block = stream.recv(size - len(result))
        if not block:
            raise EOFError("Respuesta incompleta")
        result.extend(block)
    return bytes(result)


def handshake_version(stream):
    """Lee el saludo clásico del servidor; no envía usuario, contraseña ni consultas."""
    header = read_exact(stream, 4)
    length = int.from_bytes(header[:3], "little")
    if header[3] != 0 or not 20 <= length <= 4096:
        return None
    packet = read_exact(stream, length)
    if packet[0] != 10:
        return None
    end = packet.find(b"\0", 1)
    if end < 2 or end + 16 > len(packet) or packet[end + 13] != 0:
        return None
    try:
        version = packet[1:end].decode("ascii")
    except UnicodeDecodeError:
        return None
    if not version.isprintable() or version_details(version)[1] is None:
        return None
    return version


def probe_port(port, timeout=0.5):
    port = parse_port(port)
    try:
        stream = socket.create_connection(("127.0.0.1", port), timeout=timeout)
    except OSError:
        return Endpoint(port, "sin respuesta TCP")
    with stream:
        stream.settimeout(timeout)
        try:
            version = handshake_version(stream)
        except (OSError, EOFError):
            version = None
    if version is None:
        return Endpoint(port, "TCP abierto; motor no identificado")
    engine, _ = version_details(version)
    return Endpoint(port, "saludo compatible con MySQL", version, engine)


def discover_endpoints(extra_ports=()):
    """Sondea solo loopback y los puertos habituales o solicitados."""
    ports = dict.fromkeys((*DEFAULT_PORTS, *(parse_port(port) for port in extra_ports)))
    return [probe_port(port) for port in ports]
