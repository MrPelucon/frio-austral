"""CLI offline (SQLite + AES-GCM), independiente de Django en campo.

Uso:
  python offline_client.py demo-offline
  python offline_client.py capturar --temperatura -19.8
  python offline_client.py sincronizar --url http://127.0.0.1:8000 --dev-http
  python offline_client.py vigilar --url http://127.0.0.1:8000 --dev-http --intervalo 5
Requiere FRIOTRACK_DEVICE_TOKEN al sincronizar.
"""
import argparse
import base64
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
from friotrack.security import CryptoBox
from friotrack.storage import LocalStore
from friotrack.thermal import ThermalMonitor
from friotrack.sync import SyncManager, watch_and_sync
from friotrack.http_bridge import DjangoTransport


def load_key(filename):
    path = Path(filename)
    if path.exists():
        raw = path.read_bytes()
    else:
        raw = os.urandom(32)
        path.parent.mkdir(parents=True, exist_ok=True)
        # 0o600 en Unix. En Windows ajustar permisos NTFS; no sincronizar la clave al repositorio.
        fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as fh: fh.write(raw)
    if len(raw) != 32: raise ValueError("Archivo de clave local AES-256 inválido")
    return raw


def main():
    ap = argparse.ArgumentParser(description="Frío-Austral Track: terminal móvil offline/online")
    ap.add_argument("action", choices=["capturar", "demo-offline", "sincronizar", "vigilar", "estado"])
    ap.add_argument("--db", default="datos_locales/movil.sqlite")
    ap.add_argument("--key-file", default="datos_locales/clave_local.key")
    ap.add_argument("--ruta", default="RUTA-12")
    ap.add_argument("--conductor", default="hernan")
    ap.add_argument("--camion", default="CAM-12")
    ap.add_argument("--sensor", help="Código del sensor instalado. Para el camión demo CAM-12 se usa S-DEMO-12.")
    ap.add_argument("--temperatura", type=float, default=-19.8)
    ap.add_argument("--latitud", type=float, default=-42.4801)
    ap.add_argument("--longitud", type=float, default=-73.7624)
    ap.add_argument("--url", default="http://127.0.0.1:8000")
    ap.add_argument("--dev-http", action="store_true", help="Permitir HTTP solo con localhost y únicamente en demo")
    ap.add_argument("--intervalo", type=int, default=5, help="Segundos entre sondeos de red cuando usa vigilar (mínimo 2)")
    args = ap.parse_args()
    if args.action in ("capturar", "demo-offline") and not args.sensor:
        if args.camion != "CAM-12":
            ap.error("Indique --sensor con el código asignado al camión.")
        args.sensor = "S-DEMO-12"
    local = LocalStore(args.db, CryptoBox(load_key(args.key_file)))
    monitor = ThermalMonitor(local)
    if args.action == "capturar":
        local.add_reading(args.ruta, args.conductor, args.camion,
                          datetime.now(timezone.utc), args.temperatura, args.latitud, args.longitud, sensor_code=args.sensor)
        result = monitor.evaluate(args.ruta)
        print("Lectura guardada en SQLite local; estado:", result["state"])
        if result["events"]: print("\aALERTA local: evento crítico; correo pendiente hasta sincronizar")
    elif args.action == "demo-offline":
        # 0, 5, 10, 15, 20, 25 min => 25 min; alarma solo con >15 min de exceso.
        origin = datetime.now(timezone.utc) - timedelta(minutes=25)
        for i, temp in enumerate([-20, -14, -14, -14, -14, -14]):
            local.add_reading(args.ruta, args.conductor, args.camion,
                              origin+timedelta(minutes=i*5), temp, args.latitud, args.longitud, sensor_code=args.sensor)
            result = monitor.evaluate(args.ruta)
            print(f"Minuto {5*i:02d}: {temp} °C → {result['state']}")
            if result["events"]: print("\aALERTA VISUAL/SONORA SIMULADA (correos pendientes)")
        print("No se ha enviado nada; registros siguen PENDIENTES en", args.db)
    elif args.action == "estado":
        print("Lecturas pendientes:", len(local.pending_readings()))
        print("Alertas pendientes:", len(local.pending_alerts()))
    else:
        token = os.environ.get("FRIOTRACK_DEVICE_TOKEN", "")
        if not token: ap.error("Defina FRIOTRACK_DEVICE_TOKEN en el entorno (token del conductor)")
        transport = DjangoTransport(args.url, allow_http_local=args.dev_http)
        manager = SyncManager(local, transport, token)
        if args.action == "vigilar":
            print("Vigilando red y sincronizando automáticamente; Ctrl+C para detener")
            try:
                watch_and_sync(manager, interval_sec=args.intervalo)
            except KeyboardInterrupt:
                print("Vigilancia detenida; registros no confirmados continúan PENDIENTES")
        else:
            result = manager.sync_once()
            print("Resultado de la sincronización:", result)
            print("Sin ACK del servidor, los registros continúan PENDIENTES")


if __name__ == "__main__": main()
