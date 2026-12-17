-- Esquema SQLite de Finanzas. Los montos se guardan en CENTAVOS (enteros)
-- para evitar errores de redondeo de punto flotante.
DROP TABLE IF EXISTS transacciones;
DROP TABLE IF EXISTS categorias;

CREATE TABLE categorias (
    id     INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    tipo   TEXT NOT NULL CHECK (tipo IN ('ingreso', 'gasto')),
    color  TEXT NOT NULL DEFAULT '#64748b'
);

CREATE TABLE transacciones (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    descripcion  TEXT    NOT NULL,
    monto_cent   INTEGER NOT NULL CHECK (monto_cent > 0),
    tipo         TEXT    NOT NULL CHECK (tipo IN ('ingreso', 'gasto')),
    categoria_id INTEGER NOT NULL REFERENCES categorias(id),
    fecha        TEXT    NOT NULL,              -- ISO 8601: YYYY-MM-DD
    creado_en    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_transacciones_fecha ON transacciones(fecha);

INSERT INTO categorias (nombre, tipo, color) VALUES
    ('Sueldo',          'ingreso', '#22c55e'),
    ('Freelance',       'ingreso', '#14b8a6'),
    ('Otros ingresos',  'ingreso', '#84cc16'),
    ('Alquiler',        'gasto',   '#ef4444'),
    ('Supermercado',    'gasto',   '#f97316'),
    ('Servicios',       'gasto',   '#eab308'),
    ('Transporte',      'gasto',   '#3b82f6'),
    ('Ocio',            'gasto',   '#a855f7'),
    ('Salud',           'gasto',   '#ec4899');
