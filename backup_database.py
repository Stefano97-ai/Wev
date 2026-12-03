"""Consistent local backup; no credentials in command arguments or output."""
import os
import subprocess
from datetime import datetime
from db import ROOT, settings

if __name__=='__main__':
    config=settings();directory=ROOT/'backups';directory.mkdir(exist_ok=True)
    path=directory/('sipra-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'.dump')
    environment=os.environ.copy();environment['PGPASSWORD']=config['SIPRA_DB_PASSWORD']
    subprocess.run([r'C:\Program Files\PostgreSQL\18\bin\pg_dump.exe',
       '-h',config['SIPRA_DB_HOST'],'-p',config['SIPRA_DB_PORT'],
       '-U',config['SIPRA_DB_USER'],'-d',config['SIPRA_DB_NAME'],'-Fc','-f',str(path)],
       env=environment,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    print('Respaldo creado: '+str(path))
