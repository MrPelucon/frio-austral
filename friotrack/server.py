"""Servidor lógico de laboratorio: RBAC, recepción idempotente y SMTP simulado."""
from datetime import datetime
from .security import require_route, validate_temperature


class IngestService:
    def __init__(self, cloud_store, token_signer, ops_email="operaciones@example.invalid"):
        self.db = cloud_store.db
        self.signer = token_signer
        self.ops_email = ops_email

    def ingest_reading(self, item, token):
        claims = self.signer.verify(token)
        require_route(claims, item["route_id"], item["driver_id"])
        validate_temperature(item["temperature_c"])
        datetime.fromisoformat(item["timestamp_utc"])
        # A03: parámetros '?' ; UUID PK asegura reintento idempotente.
        with self.db:
            self.db.execute("""INSERT OR IGNORE INTO received_readings
                (id,route_id,driver_id,truck_id,timestamp_utc,temperature_c,gps_encrypted)
                VALUES (?,?,?,?,?,?,?)""",
                (item["id"],item["route_id"],item["driver_id"],item["truck_id"],
                 item["timestamp_utc"],item["temperature_c"],item["gps_encrypted"]))
        return {"ack": item["id"]}

    def ingest_alert(self, item, token):
        claims = self.signer.verify(token)
        require_route(claims, item["route_id"], item["driver_id"])
        if item["type"] not in ("ALERTA_CRITICA", "RUPTURA_CADENA"):
            raise ValueError("Tipo de alerta no permitido")
        with self.db:
            cur = self.db.execute("""INSERT OR IGNORE INTO received_alerts
                 (id,route_id,driver_id,type,started_at,detected_at)
                 VALUES(?,?,?,?,?,?)""",
                 (item["id"],item["route_id"],item["driver_id"],item["type"],
                  item["started_at"],item["detected_at"]))
            if cur.rowcount:
                self.db.execute("""INSERT OR IGNORE INTO simulated_email
                    (alert_id,destination,subject) VALUES (?,?,?)""",
                    (item["id"],self.ops_email,f"Emergencia térmica: {item['type']}"))
        return {"ack": item["id"], "smtp": "SIMULADO"}

    def list_dashboard(self, token, route_id=None):
        """Consulta lógica RBAC: gerente ve toda la flota; conductor solo ruta asignada."""
        claims = self.signer.verify(token)
        if claims.get("role") in ("gerente", "operador_logistico"):
            if route_id:
                rows = self.db.execute(
                    "SELECT * FROM received_readings WHERE route_id=? ORDER BY timestamp_utc",
                    (route_id,)).fetchall()
            else:
                rows = self.db.execute(
                    "SELECT * FROM received_readings ORDER BY timestamp_utc").fetchall()
        elif claims.get("role") == "conductor":
            if not route_id or route_id not in claims.get("routes", []):
                from .security import Forbidden
                raise Forbidden("El conductor solo consulta sus rutas asignadas")
            rows = self.db.execute(
                "SELECT * FROM received_readings WHERE route_id=? AND driver_id=? ORDER BY timestamp_utc",
                (route_id, claims["sub"])).fetchall()
        else:
            from .security import Forbidden
            raise Forbidden("Rol no autorizado al dashboard")
        return [dict(r) for r in rows]
