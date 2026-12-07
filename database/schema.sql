-- PostgreSQL schema for REX Campus Guide.
-- The API currently serves backend/data/colleges.csv in memory; this schema
-- mirrors that data model for when a database is introduced.

CREATE TABLE IF NOT EXISTS colleges (
    id          SERIAL PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE,
    latitude    DOUBLE PRECISION NOT NULL,
    longitude   DOUBLE PRECISION NOT NULL,
    phone       TEXT,
    website     TEXT,
    location    TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_colleges_name_lower ON colleges (lower(name));

-- Load the sample data (run from the repository root with psql):
-- \copy colleges (name, latitude, longitude, phone, website, location) FROM 'backend/data/colleges.csv' WITH (FORMAT csv, HEADER true)
