"""Create a dedicated local cluster without changing the existing PostgreSQL service."""
import os
import secrets
import subprocess
from pathlib import Path
import psycopg
from psycopg import sql
from db import migrate

ROOT = Path(__file__).resolve().parent
BIN = Path(r'C:\Program Files\PostgreSQL\18\bin')
DATA = ROOT / 'data'
CLUSTER = DATA / 'postgres'
ENV = ROOT / '.env.local'

def run(*args):
    subprocess.run([str(x) for x in args], check=True, creationflags=subprocess.CREATE_NO_WINDOW)

if __name__ == '__main__':
    DATA.mkdir(exist_ok=True)
    if not (CLUSTER / 'PG_VERSION').exists():
        owner_password = secrets.token_urlsafe(32)
        password_file = DATA / 'init-password.txt'
        password_file.write_text(owner_password, encoding='ascii')
        try:
            run(BIN/'initdb.exe', '-D', CLUSTER, '-U', 'sipra_owner', '--encoding=UTF8', '--locale=C',
                '--auth=scram-sha-256', '--pwfile='+str(password_file))
        finally:
            password_file.unlink(missing_ok=True)
        (ROOT/'.env.database.local').write_text('SIPRA_OWNER_PASSWORD='+owner_password+'\n', encoding='utf-8')
    else:
        owner_password = (ROOT/'.env.database.local').read_text(encoding='utf-8').strip().split('=',1)[1]
    status = subprocess.run([str(BIN/'pg_ctl.exe'), '-D', str(CLUSTER), 'status'], capture_output=True,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    if status.returncode:
        run(BIN/'pg_ctl.exe', '-D', CLUSTER, '-l', DATA/'postgres.log', '-o', '-h 127.0.0.1 -p 5433', '-w', 'start')
    if not ENV.exists():
        app_password = secrets.token_urlsafe(32)
        with psycopg.connect(host='127.0.0.1', port=5433, dbname='postgres', user='sipra_owner',
                             password=owner_password, autocommit=True) as conn:
            conn.execute(sql.SQL('CREATE ROLE sipra_app LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE').format(sql.Literal(app_password)))
            conn.execute('CREATE DATABASE sipra_local OWNER sipra_app')
        ENV.write_text('SIPRA_DB_HOST=127.0.0.1\nSIPRA_DB_PORT=5433\nSIPRA_DB_NAME=sipra_local\nSIPRA_DB_USER=sipra_app\nSIPRA_DB_PASSWORD='+app_password+'\n',encoding='utf-8')
    migrate()
    print('SIPRA PostgreSQL disponible en 127.0.0.1:5433. Sin cambios en el servicio existente.')
