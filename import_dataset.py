"""Idempotent import of the user's local Student Performance datasets."""
import argparse
import shutil
from pathlib import Path
import pandas as pd
from psycopg.types.json import Jsonb
from db import ROOT, connect, migrate
from modeling import digest, make_features, train

def ingest(original, clean):
    migrate()
    destination=ROOT/'data'/'datasets';destination.mkdir(parents=True,exist_ok=True)
    for key,source,description in [
      ('uci-original',original,'1044 observaciones históricas de Matemáticas y Portugués. No representan necesariamente personas únicas.'),
      ('uci-clean',clean,'Versión experimental filtrada por IQR (966 filas). Se conserva para trazabilidad, no para inflar las métricas de prueba.')]:
        frame=pd.read_csv(source,sep=';')
        make_features(frame.to_dict('records'),'E2')
        if frame.G3.isna().any() or not frame.G3.between(0,20).all(): raise ValueError('G3 inválido.')
        checksum=digest(source); dest=destination/(key+'-'+checksum[:12]+'.csv')
        if not dest.exists(): shutil.copyfile(source,dest)
        with connect() as conn:
            existing=conn.execute('SELECT sha256 FROM datasets WHERE id=%s',(key,)).fetchone()
            if existing and existing['sha256']!=checksum: raise ValueError('Existe otra versión con el mismo identificador. No se sobrescribió.')
            conn.execute('INSERT INTO datasets(id,name,sha256,row_count,source,filename,description) VALUES(%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING',
              (key,'Student Performance '+('original' if key=='uci-original' else 'limpio'),checksum,len(frame),str(source),str(dest.relative_to(ROOT)),description))
            if key!='uci-original': continue
            conn.execute("INSERT INTO periods(code,name,status) VALUES('UCI-HIST','Histórico Student Performance','Finalizado') ON CONFLICT DO NOTHING")
            for index,row in enumerate(frame.to_dict('records')):
                identifier=f'UCI-{index+1:04d}'; subject=row.pop('asignatura','General'); final=int(row.pop('G3'))
                conn.execute('INSERT INTO students(id,name,source) VALUES(%s,%s,%s) ON CONFLICT DO NOTHING',
                    (identifier,'Registro anónimo '+identifier,'UCI Student Performance'))
                conn.execute('INSERT INTO records(id,student_id,period,subject,features,g3,dataset_id,source_row) VALUES(%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING',
                    (identifier,identifier,'UCI-HIST',subject,Jsonb(row),final,key,index+1))
    print('Datasets importados sin duplicados. Originales conservados.')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--original',type=Path,required=True);parser.add_argument('--clean',type=Path,required=True)
    args=parser.parse_args();ingest(args.original,args.clean)
    for stage in ['E0','E1','E2']:
        with connect() as conn:
            exists=conn.execute('SELECT 1 FROM model_versions WHERE stage=%s AND active',(stage,)).fetchone()
        if not exists:
            model_id,metrics=train(stage,activate=True)
            print(f'{model_id}: accuracy medida {metrics["accuracy"]:.2%}, prueba {metrics["test_rows"]} filas; no equivale al 86.75% histórico.')
