-- Modelo móvil de demostración. Geolocalización cifrada en aplicación con AES-256-GCM.
CREATE TABLE IF NOT EXISTS readings (
  id TEXT PRIMARY KEY, route_id TEXT NOT NULL, driver_id TEXT NOT NULL,
  truck_id TEXT NOT NULL, sensor_code TEXT, timestamp_utc TEXT NOT NULL,
  temperature_c REAL NOT NULL CHECK (temperature_c BETWEEN -100 AND 80),
  gps_encrypted TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'PENDIENTE'
  CHECK (status IN ('PENDIENTE', 'SINCRONIZADO'))
);
CREATE INDEX IF NOT EXISTS ix_readings_pending ON readings(status, timestamp_utc);
CREATE TABLE IF NOT EXISTS local_alerts (
  id TEXT PRIMARY KEY, route_id TEXT NOT NULL, driver_id TEXT NOT NULL,
  type TEXT NOT NULL, started_at TEXT NOT NULL, detected_at TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'PENDIENTE' CHECK(status IN ('PENDIENTE', 'SINCRONIZADO')),
  UNIQUE(route_id, type, started_at)
);
