"""PostgreSQL persistence. Credentials stay in ignored .env.local."""
import os
from pathlib import Path
import psycopg
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parent

def settings():
    path = ROOT / '.env.local'
    values = {}
    if path.exists():
        for line in path.read_text(encoding='utf-8').splitlines():
            if '=' in line and not line.startswith('#'):
                key, value = line.split('=', 1)
                values[key] = value
    return {key: os.getenv(key, value) for key, value in values.items()}

def connect():
    conf = settings()
    return psycopg.connect(host=conf.get('SIPRA_DB_HOST', '127.0.0.1'),
        port=int(conf.get('SIPRA_DB_PORT', '5432')), dbname=conf.get('SIPRA_DB_NAME', 'sipra_local'),
        user=conf.get('SIPRA_DB_USER', 'sipra_app'), password=conf.get('SIPRA_DB_PASSWORD', ''),
        row_factory=dict_row, connect_timeout=5)

SCHEMA = '''
CREATE TABLE IF NOT EXISTS periods (
 code text PRIMARY KEY, name text NOT NULL, start_date date, end_date date,
 status text NOT NULL CHECK(status IN ('Activo','Planificado','Finalizado')),
 CHECK(end_date IS NULL OR start_date IS NULL OR end_date >= start_date));
CREATE TABLE IF NOT EXISTS datasets (
 id text PRIMARY KEY, name text NOT NULL, sha256 text UNIQUE NOT NULL,
 row_count integer NOT NULL, source text NOT NULL, filename text NOT NULL,
 description text NOT NULL, created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS students (
 id text PRIMARY KEY, name text NOT NULL, active boolean NOT NULL DEFAULT true,
 source text NOT NULL DEFAULT 'Manual', created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS records (
 id text PRIMARY KEY, student_id text NOT NULL REFERENCES students(id),
 period text NOT NULL REFERENCES periods(code), subject text NOT NULL DEFAULT 'General',
 features jsonb NOT NULL, g3 integer CHECK(g3 BETWEEN 0 AND 20),
 dataset_id text REFERENCES datasets(id), source_row integer,
 updated_at timestamptz NOT NULL DEFAULT now(), version integer NOT NULL DEFAULT 1,
 UNIQUE(dataset_id, source_row));
CREATE TABLE IF NOT EXISTS model_versions (
 id text PRIMARY KEY, name text NOT NULL, stage text NOT NULL DEFAULT 'E2',
 artifact text NOT NULL, artifact_sha256 text NOT NULL, metadata jsonb NOT NULL,
 active boolean NOT NULL DEFAULT false, created_at timestamptz NOT NULL DEFAULT now());
CREATE UNIQUE INDEX IF NOT EXISTS one_active_model ON model_versions(stage) WHERE active;
CREATE TABLE IF NOT EXISTS predictions (
 id bigserial PRIMARY KEY, request_id text NOT NULL, record_id text REFERENCES records(id),
 model_id text NOT NULL REFERENCES model_versions(id), level text NOT NULL,
 probabilities jsonb NOT NULL, inputs jsonb NOT NULL, record_version integer,
 created_at timestamptz NOT NULL DEFAULT now(), UNIQUE(request_id, record_id));
CREATE INDEX IF NOT EXISTS predictions_record ON predictions(record_id, id DESC);
CREATE TABLE IF NOT EXISTS followups (
 id bigserial PRIMARY KEY, record_id text NOT NULL REFERENCES records(id),
 note text NOT NULL, action text NOT NULL, created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS audit_log (
 id bigserial PRIMARY KEY, entity text NOT NULL, entity_id text NOT NULL,
 before_data jsonb, after_data jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS configuration (
 id integer PRIMARY KEY CHECK(id=1), value jsonb NOT NULL);
INSERT INTO configuration VALUES (1, '{"days":7,"min":100}') ON CONFLICT DO NOTHING;
CREATE TABLE IF NOT EXISTS training_jobs (
 id text PRIMARY KEY, status text NOT NULL, model_id text REFERENCES model_versions(id),
 detail text NOT NULL DEFAULT '', created_at timestamptz NOT NULL DEFAULT now(), finished_at timestamptz);
'''

def migrate():
    with connect() as conn:
        conn.execute(SCHEMA)
