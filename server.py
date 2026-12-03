"""Local SIPRA prototype UI and adapter for the existing trained predictor."""
import argparse
import os
import json
import math
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import psycopg
import services
from db import migrate, connect

ROOT = Path(__file__).resolve().parent
WEB = ROOT / 'web'

# Same inputs, bounds and options as the original Streamlit application.
NUMERIC = {
    'G1': (0, 20), 'G2': (0, 20), 'absences': (0, 100),
    'failures': (0, 3), 'studytime': (1, 4), 'age': (15, 22),
    'traveltime': (1, 4), 'health': (1, 5), 'Medu': (0, 4),
    'Fedu': (0, 4), 'famrel': (1, 5), 'freetime': (1, 5),
    'goout': (1, 5), 'Dalc': (1, 5), 'Walc': (1, 5),
}
CATEGORICAL = {
    'asignatura': ['Matematicas', 'Portugues'], 'school': ['GP', 'MS'],
    'sex': ['F', 'M'], 'address': ['U', 'R'], 'higher': ['yes', 'no'],
    'internet': ['yes', 'no'], 'romantic': ['no', 'yes'],
    'famsize': ['GT3', 'LE3'], 'Pstatus': ['T', 'A'],
    'guardian': ['mother', 'father', 'other'],
    'Mjob': ['at_home', 'health', 'services', 'teacher', 'other'],
    'Fjob': ['at_home', 'health', 'services', 'teacher', 'other'],
    'reason': ['course', 'home', 'reputation', 'other'],
    'schoolsup': ['no', 'yes'], 'famsup': ['yes', 'no'],
    'paid': ['no', 'yes'], 'activities': ['no', 'yes'],
    'nursery': ['yes', 'no'],
}

def validate(data):
    if not isinstance(data, dict) or set(data) != set(NUMERIC) | set(CATEGORICAL):
        raise ValueError('Completa todos los campos del formulario.')
    for key, (low, high) in NUMERIC.items():
        value = data[key]
        if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high or value != int(value):
            raise ValueError(f'{key}: ingresa un entero entre {low} y {high}.')
    for key, options in CATEGORICAL.items():
        if data[key] not in options:
            raise ValueError(f'{key}: selecciona una opción válida.')
    return data

@lru_cache(maxsize=1)
def load_model():
    import joblib
    return joblib.load(ROOT / 'modelo_rendimiento.joblib')

def predict(data):
    import pandas as pd
    model = load_model()
    frame = pd.DataFrame([validate(data)])
    return {
        'level': str(model.predict(frame)[0]),
        'probabilities': {str(k): float(v) for k, v in zip(model.classes_, model.predict_proba(frame)[0])},
        'model': 'modelo_rendimiento.joblib', 'source': 'Modelo real',
    }

class Handler(BaseHTTPRequestHandler):
    def send(self, status, data, content_type='application/json; charset=utf-8'):
        payload = json.dumps(data, ensure_ascii=False, default=str).encode() if isinstance(data, dict) else data
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if not self.local_host():
            return self.send(403, {'error': 'Acceso local requerido.'})
        path = urlsplit(self.path).path
        if path in ('/health', '/_stcore/health'):
            try:
                with connect() as conn: conn.execute('SELECT 1')
                return self.send(200, {'status': 'ok', 'application': 'SIPRA', 'database': 'PostgreSQL'})
            except psycopg.Error:
                return self.send(503, {'status': 'database_unavailable'})
        try:
            if path=='/api/state': return self.send(200, services.state())
            if path=='/api/report.csv': return self.send(200, services.report_csv(), 'text/csv; charset=utf-8')
            if path=='/api/dataset.csv':
                identifier=parse_qs(urlsplit(self.path).query).get('id',[''])[0]
                with connect() as conn:
                    dataset=conn.execute('SELECT filename FROM datasets WHERE id=%s',(identifier,)).fetchone()
                if not dataset:return self.send(404, {'error':'Dataset no encontrado.'})
                return self.send(200, (ROOT/dataset['filename']).read_bytes(),'text/csv; charset=utf-8')
        except psycopg.Error:
            return self.send(503, {'error':'No se pudo acceder a PostgreSQL. Inicia la base de datos y vuelve a intentar.'})
        files = {'/': ('index.html', 'text/html'), '/style.css': ('style.css', 'text/css'), '/app.js': ('app.js', 'text/javascript')}
        if path not in files:
            return self.send(404, {'error': 'Página no encontrada.'})
        filename, content_type = files[path]
        self.send(200, (WEB / filename).read_bytes(), content_type + '; charset=utf-8')

    def allowed_tunnel_host(self, host):
        name = (host or '').split(':')[0].lower()
        return name.endswith(('.devtunnels.ms', '.github.dev', '.app.github.dev'))

    def local_host(self):
        host = self.headers.get('Host', '')
        return host in (f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}', '127.0.0.1', 'localhost') or self.allowed_tunnel_host(host)

    def allowed_origin(self):
        origin = self.headers.get('Origin')
        if not origin:
            return True
        if origin in (f'http://127.0.0.1:{self.server.server_port}', f'http://localhost:{self.server.server_port}'):
            return True
        parsed = urlsplit(origin)
        if parsed.scheme != 'https' or not self.allowed_tunnel_host(parsed.netloc):
            return False
        forwarded = (self.headers.get('X-Forwarded-Host') or self.headers.get('Host') or '').split(',')[0].strip()
        return not forwarded or parsed.netloc.lower() == forwarded.split(':')[0].lower() or forwarded.startswith(('127.0.0.1', 'localhost'))

    def do_POST(self):
        routes={'/api/students':services.save_student, '/api/periods':services.save_period,
          '/api/predictions':services.predict_records, '/api/followups':services.followup,
          '/api/config':services.configure, '/api/models/activate':services.activate_model,
          '/api/training':services.start_training, '/api/datasets/import':services.import_csv}
        if self.path not in routes:
            return self.send(404, {'error': 'Ruta no encontrada.'})
        if not self.local_host(): return self.send(403, {'error':'Acceso local requerido.'})
        if not self.allowed_origin():
            return self.send(403, {'error': 'Origen no permitido.'})
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if self.headers.get('Content-Type','').split(';')[0]!='application/json':
                raise ValueError('Se requiere contenido JSON.')
            if not 0 < length <= 4_000_000:
                raise ValueError('El formulario está vacío o excede el tamaño permitido.')
            data = json.loads(self.rfile.read(length))
            if not isinstance(data,dict):raise ValueError('Solicitud inválida.')
            self.send(200, routes[self.path](data))
        except (ValueError, TypeError, UnicodeDecodeError) as error:
            self.send(400, {'error': str(error)})
        except psycopg.IntegrityError:
            self.send(409, {'error':'El registro ya existe o tiene una referencia inválida. Actualiza la página.'})
        except psycopg.Error:
            self.send(503, {'error':'No se pudo guardar en PostgreSQL. Verifica la conexión y vuelve a intentar.'})
        except Exception:
            self.send(500, {'error': 'No se pudo completar la operación. Revisa el servicio y los archivos del modelo.'})

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8501)
    args = parser.parse_args()
    migrate()
    with connect() as conn:
        conn.execute("UPDATE training_jobs SET status='Interrumpido',detail='El servicio se reinició antes de completar el entrenamiento.',finished_at=now() WHERE status='En ejecución'")
    server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    pid_file=ROOT/'.venv'/'sipra.pid'
    pid_file.write_text(str(os.getpid()),encoding='ascii')
    print(f'SIPRA disponible en http://127.0.0.1:{args.port}', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        if pid_file.exists() and pid_file.read_text().strip()==str(os.getpid()):
            pid_file.unlink()
