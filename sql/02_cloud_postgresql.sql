-- Modelo de referencia PostgreSQL (NO desplegado en este prototipo)
CREATE TABLE conductores (id TEXT PRIMARY KEY, nombre TEXT NOT NULL);
CREATE TABLE camiones (id TEXT PRIMARY KEY, patente VARCHAR(10) NOT NULL UNIQUE);
CREATE TABLE rutas (
  id TEXT PRIMARY KEY, camion_id TEXT NOT NULL REFERENCES camiones(id),
  conductor_id TEXT NOT NULL REFERENCES conductores(id), fecha DATE NOT NULL
);
CREATE TABLE telemetria (
  id UUID PRIMARY KEY, ruta_id TEXT NOT NULL REFERENCES rutas(id),
  conductor_id TEXT NOT NULL REFERENCES conductores(id),
  camion_id TEXT NOT NULL REFERENCES camiones(id),
  timestamp_utc TIMESTAMPTZ NOT NULL, temperatura_c NUMERIC(5,2) NOT NULL,
  gps_ciphertext BYTEA NOT NULL,
  recibido_en TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT rango_temperatura CHECK (temperatura_c BETWEEN -100 AND 80)
);
CREATE INDEX idx_telemetria_ruta_fecha ON telemetria(ruta_id,timestamp_utc);
CREATE TABLE alertas (
  id UUID PRIMARY KEY, ruta_id TEXT NOT NULL REFERENCES rutas(id),
  tipo VARCHAR(30) NOT NULL CHECK (tipo IN ('ALERTA_CRITICA','RUPTURA_CADENA')),
  comienzo TIMESTAMPTZ NOT NULL, deteccion TIMESTAMPTZ NOT NULL,
  UNIQUE(ruta_id,tipo,comienzo)
);
CREATE TABLE notificaciones (
  alerta_id UUID PRIMARY KEY REFERENCES alertas(id),
  canal VARCHAR(10) NOT NULL, estado VARCHAR(15) NOT NULL,
  intentos SMALLINT NOT NULL DEFAULT 0
);
-- En producción: RLS/política por usuario, particionado temporal, secretos en gestor KMS,
-- cifrado de volumen Cloud SQL, backups y permisos mínimos de cuenta de servicio.
