"""Persistencia local SQLite y almacenamiento de servidor simulado."""
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import uuid
from .security import validate_temperature


def connect(path):
    path = str(path)
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


LOCAL_SCHEMA = """
CREATE TABLE IF NOT EXISTS readings (
 id TEXT PRIMARY KEY, route_id TEXT NOT NULL, driver_id TEXT NOT NULL,
 truck_id TEXT NOT NULL, sensor_code TEXT, timestamp_utc TEXT NOT NULL,
 temperature_c REAL NOT NULL CHECK (temperature_c BETWEEN -100 AND 80),
 gps_encrypted TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'PENDIENTE' CHECK(status IN ('PENDIENTE','SINCRONIZADO'))
);
CREATE INDEX IF NOT EXISTS ix_readings_pending ON readings(status, timestamp_utc);
CREATE INDEX IF NOT EXISTS ix_readings_route ON readings(route_id, timestamp_utc);
CREATE TABLE IF NOT EXISTS local_alerts (
 id TEXT PRIMARY KEY, route_id TEXT NOT NULL, driver_id TEXT NOT NULL,
 type TEXT NOT NULL, started_at TEXT NOT NULL, detected_at TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'PENDIENTE' CHECK(status IN ('PENDIENTE','SINCRONIZADO')),
 UNIQUE(route_id,type,started_at)
);
"""

CLOUD_SCHEMA = """
CREATE TABLE IF NOT EXISTS received_readings (
 id TEXT PRIMARY KEY, route_id TEXT NOT NULL, driver_id TEXT NOT NULL,
 truck_id TEXT NOT NULL, timestamp_utc TEXT NOT NULL,
 temperature_c REAL NOT NULL CHECK (temperature_c BETWEEN -100 AND 80),
 gps_encrypted TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS received_alerts (
 id TEXT PRIMARY KEY, route_id TEXT NOT NULL, driver_id TEXT NOT NULL,
 type TEXT NOT NULL, started_at TEXT NOT NULL, detected_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS simulated_email (
 alert_id TEXT PRIMARY KEY, destination TEXT NOT NULL, subject TEXT NOT NULL
);
"""


class LocalStore:
    def __init__(self, path, crypto):
        self.db = connect(path)
        self.db.executescript(LOCAL_SCHEMA)
        # Conserva las colas existentes, incluso si otro proceso abre el cliente al mismo tiempo.
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            columns = {row["name"] for row in self.db.execute("PRAGMA table_info(readings)")}
            if "sensor_code" not in columns:
                self.db.execute("ALTER TABLE readings ADD COLUMN sensor_code TEXT")
        self.crypto = crypto

    def add_reading(self, route_id, driver_id, truck_id, at, temp, lat, lon, reading_id=None, *, sensor_code=None):
        if at.tzinfo is None or at.utcoffset() is None:
            raise ValueError("Timestamp debe incluir zona horaria")
        if not -90 <= lat <= 90 or not -180 <= lon <= 180:
            raise ValueError("GPS fuera de rango")
        if sensor_code is not None and (not isinstance(sensor_code, str) or not sensor_code.strip() or len(sensor_code) > 40):
            raise ValueError("El código del sensor debe contener de 1 a 40 caracteres.")
        ts = at.astimezone(timezone.utc).isoformat(timespec="seconds")
        rid = reading_id or str(uuid.uuid4())
        gps = self.crypto.encrypt(f"{lat:.6f},{lon:.6f}")
        with self.db:
            self.db.execute("""INSERT INTO readings
                (id,route_id,driver_id,truck_id,timestamp_utc,temperature_c,gps_encrypted,sensor_code)
                VALUES(?,?,?,?,?,?,?,?)""",
                (rid,route_id,driver_id,truck_id,ts,validate_temperature(temp),gps,sensor_code))
        return rid

    def for_route(self, route_id):
        return self.db.execute("SELECT * FROM readings WHERE route_id=? ORDER BY timestamp_utc, id", (route_id,)).fetchall()

    def pending_readings(self):
        return self.db.execute("SELECT * FROM readings WHERE status='PENDIENTE' ORDER BY timestamp_utc,id").fetchall()

    def pending_alerts(self):
        return self.db.execute("SELECT * FROM local_alerts WHERE status='PENDIENTE' ORDER BY detected_at,id").fetchall()

    def register_alert(self, route_id, driver_id, typ, started_at, detected_at):
        aid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{route_id}:{typ}:{started_at}"))
        with self.db:
            row = self.db.execute("SELECT id FROM local_alerts WHERE id=?", (aid,)).fetchone()
            if row: return None
            self.db.execute("""INSERT INTO local_alerts(id,route_id,driver_id,type,started_at,detected_at)
                               VALUES(?,?,?,?,?,?)""", (aid,route_id,driver_id,typ,started_at,detected_at))
        return aid

    def mark(self, table, item_id):
        if table not in ("readings", "local_alerts"):
            raise ValueError("Tabla inválida")
        with self.db:
            self.db.execute(f"UPDATE {table} SET status='SINCRONIZADO' WHERE id=?", (item_id,))


class CloudStore:
    """Persistencia SQLite usada SOLAMENTE por la simulación local."""
    def __init__(self, path):
        self.db = connect(path)
        self.db.executescript(CLOUD_SCHEMA)

    def count(self, table):
        if table not in ("received_readings", "received_alerts", "simulated_email"):
            raise ValueError("Tabla inválida")
        return self.db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
