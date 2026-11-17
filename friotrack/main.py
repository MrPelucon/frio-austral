"""Ejecutar: python -m friotrack.main --out ejemplos/salida"""
import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path
import secrets
from .security import CryptoBox, TokenSigner
from .storage import LocalStore, CloudStore
from .thermal import ThermalMonitor
from .sync import SyncManager, SimulatedTransport
from .server import IngestService
from .certificate import render_certificate


def demo(output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    crypto = CryptoBox(secrets.token_bytes(32))
    signer = TokenSigner(secrets.token_bytes(32))
    token = signer.mint("cond-01", "conductor", ["ruta-01"])
    local = LocalStore(output / "movil.sqlite", crypto)
    cloud = CloudStore(output / "cloud_simulado.sqlite")
    remote = IngestService(cloud, signer)
    network = SimulatedTransport(remote, online=False)
    sync = SyncManager(local, network, token)
    monitor = ThermalMonitor(local)
    origin = datetime(2026, 11, 17, 12, 0, tzinfo=timezone.utc)
    values = [-20, -14, -14, -14, -14, -14]
    print("=== Simulador: Carretera Austral sin cobertura ===")
    for i, value in enumerate(values):
        local.add_reading("ruta-01", "cond-01", "cam-01",
                          origin + timedelta(minutes=5*i), value, -41.47, -72.94)
        state = monitor.evaluate("ruta-01")
        print(f"Minuto {i*5:02d} | {value:>4} C | {state['state']}")
        for event in state["events"]:
            print("\a ALERTA VISUAL/SONORA LOCAL:", event["type"], "(correo pendiente)")
    print("Sin red:", sync.sync_once())
    network.online = True
    print("=== Recuperación de red 4G ===")
    print("Sincronización:", sync.sync_once())
    print("Reintento idempotente:", sync.sync_once())
    print("En Cloud simulado:", cloud.count("received_readings"), "lecturas,",
          cloud.count("received_alerts"), "alerta(s),",
          cloud.count("simulated_email"), "correo(s) simulados")
    pdf = output / "Certificado_demostracion.pdf"
    render_certificate(pdf, cloud.db.execute("SELECT * FROM received_readings").fetchall(), "ruta-01")
    print("PDF demostrativo:", pdf)


def cli():
    ap = argparse.ArgumentParser(description="Prototipo Frío-Austral Track")
    ap.add_argument("--out", default="ejemplos/salida", help="Directorio de resultados")
    args = ap.parse_args()
    demo(args.out)


if __name__ == "__main__":
    cli()
