"""Persistent SIPRA operations, transactions and model lifecycle."""
import csv
import io
import json
import math
import threading
import uuid
from datetime import date
from psycopg.types.json import Jsonb
from db import connect, ROOT
from modeling import FEATURES, LIMITS, LABELS, infer, train, digest

def text(value, label, limit=1000):
    if not isinstance(value,str) or not value.strip() or len(value.strip())>limit:
        raise ValueError(f'{label}: escribe un valor de 1 a {limit} caracteres.')
    return value.strip()

def integer(value,label,low,high,nullable=False):
    if value is None and nullable: return None
    if type(value) not in (int,float) or not math.isfinite(value) or value!=int(value) or not low<=value<=high:
        raise ValueError(f'{label}: ingresa un entero entre {low} y {high}.')
    return int(value)

def record_features(data):
    if not isinstance(data,dict): raise ValueError('Características inválidas.')
    result={}
    for key,(lo,hi) in LIMITS.items():
        result[key]=integer(data.get(key),key,lo,hi,nullable=key in ('G1','G2'))
    return result

def rows(conn):
    return conn.execute('''SELECT r.*,s.name,s.active,s.source FROM records r
       JOIN students s ON s.id=r.student_id ORDER BY r.id''').fetchall()

def serialize_record(r):
    f=r['features']
    return {'id':r['id'],'student_id':r['student_id'],'name':r['name'],'active':r['active'],
       'age':f.get('age'),'failures':f.get('failures'),'travel':f.get('traveltime'),
       'g1':f.get('G1'),'g2':f.get('G2'),'g3':r['g3'],'period':r['period'],
       'subject':r['subject'],'source':r['source'],'version':r['version'],'features':f}

def predictions(conn, latest=False):
    query='''SELECT p.*,s.name,r.period,m.name AS model_name,m.stage,m.metadata,
      r.version AS current_version FROM predictions p
      LEFT JOIN records r ON r.id=p.record_id LEFT JOIN students s ON s.id=r.student_id
      JOIN model_versions m ON m.id=p.model_id '''
    if latest:
        query='''SELECT * FROM (SELECT DISTINCT ON(p.record_id) p.*,s.name,r.period,m.name AS model_name,m.stage,m.metadata,
        r.version AS current_version FROM predictions p JOIN records r ON r.id=p.record_id
        JOIN students s ON s.id=r.student_id JOIN model_versions m ON m.id=p.model_id
        WHERE s.active ORDER BY p.record_id,p.id DESC) latest ORDER BY id DESC'''
    else: query+='ORDER BY p.id DESC LIMIT 2000'
    result=[]
    for p in conn.execute(query).fetchall():
        result.append({'id':str(p['id']),'student':p['record_id'],'name':p['name'] or 'Formulario individual',
          'period':p['period'],'stage':p['stage'],'level':p['level'],
          'p':[p['probabilities'].get(k,0)*100 for k in LABELS], 'model':p['model_name'],
          'model_id':p['model_id'],'date':p['created_at'].isoformat(),'source':'Modelo real',
          'stale':p['record_version'] is not None and p['record_version']!=p['current_version']})
    return result

def state():
    with connect() as conn:
        models=conn.execute('SELECT * FROM model_versions ORDER BY created_at DESC').fetchall()
        for m in models:
            m['version']=m['id'];m['status']='Activo' if m['active'] else 'Candidato'
            m['acc']=m['metadata'].get('accuracy',0)*100;m['f1']=m['metadata'].get('f1_macro',0)*100;m['rec']=m['metadata'].get('recall_bajo',0)*100
            # Keep split indices in the DB/artifact metadata, not in every UI refresh.
            m['metadata']={k:v for k,v in m['metadata'].items() if k not in ('train_indices','test_indices')}
            m.pop('artifact',None)
        periods=conn.execute('SELECT code,name,start_date AS start,end_date AS end,status FROM periods ORDER BY code').fetchall()
        datasets=conn.execute('SELECT id,name,row_count AS rows,description,sha256,created_at FROM datasets ORDER BY created_at').fetchall()
        return {'students':[serialize_record(r) for r in rows(conn)],'periods':periods,'models':models,
          'datasets':datasets,'history':predictions(conn),'latest':predictions(conn,True),
          'follow':conn.execute('SELECT id,record_id AS student,note,action,created_at AS date FROM followups ORDER BY id DESC').fetchall(),
          'jobs':conn.execute('SELECT * FROM training_jobs ORDER BY created_at DESC LIMIT 50').fetchall(),
          'config':conn.execute('SELECT value FROM configuration WHERE id=1').fetchone()['value'],
          'prediction_count':conn.execute('SELECT count(*) AS n FROM predictions').fetchone()['n']}

def save_student(data):
    name=text(data.get('name'),'Nombre',100); period=text(data.get('period'),'Periodo',40)
    feature=record_features(data.get('features'));g3=integer(data.get('g3'),'G3',0,20,True)
    active=data.get('active',True)
    if type(active) is not bool: raise ValueError('Estado inválido.')
    subject=text(data.get('subject','General'),'Asignatura',60)
    with connect() as conn:
        if not conn.execute('SELECT 1 FROM periods WHERE code=%s',(period,)).fetchone():raise ValueError('El periodo no existe.')
        identifier=data.get('id')
        if identifier:
            before=conn.execute('SELECT r.*,s.name,s.active FROM records r JOIN students s ON s.id=r.student_id WHERE r.id=%s FOR UPDATE OF r',(identifier,)).fetchone()
            if not before:raise ValueError('Registro no encontrado.')
            if data.get('version')!=before['version']:raise ValueError('El registro cambió en otra sesión. Actualiza la página antes de guardar.')
            combined={**before['features'],**feature}
            conn.execute('UPDATE students SET name=%s,active=%s WHERE id=%s',(name,active,before['student_id']))
            conn.execute('UPDATE records SET period=%s,subject=%s,features=%s,g3=%s,version=version+1,updated_at=now() WHERE id=%s',
               (period,subject,Jsonb(combined),g3,identifier))
            # Serialize datetimes in an audit snapshot explicitly.
            snapshot=json.loads(json.dumps(before,default=str))
        else:
            identifier='EST-'+uuid.uuid4().hex[:10];snapshot=None
            conn.execute('INSERT INTO students(id,name,active) VALUES(%s,%s,%s)',(identifier,name,active))
            conn.execute('INSERT INTO records(id,student_id,period,subject,features,g3) VALUES(%s,%s,%s,%s,%s,%s)',
              (identifier,identifier,period,subject,Jsonb(feature),g3))
        conn.execute('INSERT INTO audit_log(entity,entity_id,before_data,after_data) VALUES(%s,%s,%s,%s)',
          ('record',identifier,Jsonb(snapshot),Jsonb(data)))
    return {'id':identifier}

def save_period(data):
    code=text(data.get('code'),'Código',40);name=text(data.get('name'),'Nombre',100)
    status=data.get('status');start=data.get('start') or None;end=data.get('end') or None
    if status not in ('Planificado','Activo','Finalizado'):raise ValueError('Estado inválido.')
    if start:start=date.fromisoformat(start)
    if end:end=date.fromisoformat(end)
    if start and end and end<start:raise ValueError('La fecha final debe ser posterior al inicio.')
    with connect() as conn:
        if data.get('editing'):
            if not conn.execute('UPDATE periods SET name=%s,start_date=%s,end_date=%s,status=%s WHERE code=%s RETURNING code',(name,start,end,status,code)).fetchone():raise ValueError('Periodo no encontrado.')
        else:
            if conn.execute('SELECT 1 FROM periods WHERE code=%s',(code,)).fetchone():raise ValueError('Ya existe ese periodo.')
            conn.execute('INSERT INTO periods VALUES(%s,%s,%s,%s,%s)',(code,name,start,end,status))
    return {'code':code}

def predict_records(data):
    stage=data.get('stage','E2');identifiers=data.get('ids',[]);request=text(data.get('request_id'),'Identificador de solicitud',100)
    if stage not in FEATURES:raise ValueError('Etapa inválida.')
    if not isinstance(identifiers,list) or not all(isinstance(i,str) for i in identifiers) or len(identifiers)>2000:
        raise ValueError('Selecciona hasta 2000 registros.')
    identifiers=list(dict.fromkeys(identifiers))
    with connect() as conn:
        conn.execute('SELECT pg_advisory_xact_lock(hashtext(%s))',(request,))
        previous=conn.execute('SELECT id,level,probabilities,model_id FROM predictions WHERE request_id=%s ORDER BY id',(request,)).fetchall()
        if previous:return {'results':previous,'count':len(previous)}
        model=conn.execute('SELECT * FROM model_versions WHERE stage=%s AND active',(stage,)).fetchone()
        if not model:raise ValueError('No existe un modelo activo para esta etapa.')
        if identifiers:
            records=conn.execute('SELECT r.*,s.active FROM records r JOIN students s ON s.id=r.student_id WHERE r.id=ANY(%s) ORDER BY r.id FOR SHARE OF r,s',(identifiers,)).fetchall()
            if len(records)!=len(identifiers) or any(not r['active'] for r in records):raise ValueError('Hay registros inexistentes o inactivos.')
        else:
            if not data.get('inputs'):raise ValueError('Selecciona registros o completa el formulario.')
            records=[{'id':None,'features':data['inputs'],'version':None}]
        inputs=[r['features'] for r in records]
        results=infer(model,inputs)
        for record,result in zip(records,results):
            # Only actual model inputs, never G3 or names, are saved as input snapshot.
            raw_keys=['age','failures','traveltime']+([] if stage=='E0' else ['G1'])+(['G2'] if stage=='E2' else [])
            snapshot={k:record['features'][k] for k in raw_keys}
            row=conn.execute('''INSERT INTO predictions(request_id,record_id,model_id,level,probabilities,inputs,record_version)
             VALUES(%s,%s,%s,%s,%s,%s,%s) RETURNING id''',(request,record['id'],model['id'],result['level'],Jsonb(result['probabilities']),Jsonb(snapshot),record['version'])).fetchone()
            result.update(id=str(row['id']),record_id=record['id'],model_id=model['id'],stage=stage)
    return {'results':results,'count':len(results)}

def followup(data):
    identifier=text(data.get('id'),'Registro',60);note=text(data.get('note'),'Observación');action=text(data.get('action'),'Acción')
    with connect() as conn:
        if not conn.execute('SELECT 1 FROM records WHERE id=%s',(identifier,)).fetchone():raise ValueError('Registro no encontrado.')
        conn.execute('INSERT INTO followups(record_id,note,action) VALUES(%s,%s,%s)',(identifier,note,action))
    return {'saved':True}

def configure(data):
    value={'days':integer(data.get('days'),'Días',1,365),'min':integer(data.get('min'),'Mínimo',10,1000000)}
    with connect() as conn:conn.execute('UPDATE configuration SET value=%s WHERE id=1',(Jsonb(value),))
    return value

def activate_model(data):
    with connect() as conn:
        conn.execute('SELECT pg_advisory_xact_lock(8501001)')
        model=conn.execute('SELECT * FROM model_versions WHERE id=%s',(data.get('id'),)).fetchone()
        if not model:raise ValueError('Modelo no encontrado.')
        from modeling import artifact
        artifact(model['artifact'],model['artifact_sha256'])
        conn.execute('UPDATE model_versions SET active=false WHERE stage=%s',(model['stage'],))
        conn.execute('UPDATE model_versions SET active=true WHERE id=%s',(model['id'],))
    return {'active':model['id']}

def start_training(data):
    stage=data.get('stage')
    if stage not in FEATURES:raise ValueError('Etapa inválida.')
    identifier='TRAIN-'+uuid.uuid4().hex[:12]
    with connect() as conn:
        conn.execute('SELECT pg_advisory_xact_lock(8501002)')
        if conn.execute("SELECT 1 FROM training_jobs WHERE status='En ejecución'").fetchone():raise ValueError('Ya hay un entrenamiento en ejecución.')
        minimum=conn.execute('SELECT value FROM configuration WHERE id=1').fetchone()['value']['min']
        count=conn.execute("SELECT row_count FROM datasets WHERE id='uci-original'").fetchone()['row_count']
        if count<minimum:raise ValueError('El dataset no alcanza el mínimo de registros configurado.')
        conn.execute('INSERT INTO training_jobs(id,status,detail) VALUES(%s,%s,%s)',(identifier,'En ejecución','Regresión logística '+stage+' · dataset original, separación por grupos'))
    def worker():
        try:
            model_id,metrics=train(stage,False)
            with connect() as conn:conn.execute("UPDATE training_jobs SET status='Completado',model_id=%s,detail=%s,finished_at=now() WHERE id=%s",(model_id,f'Accuracy holdout: {metrics["accuracy"]:.2%}. Candidato; requiere activación.',identifier))
        except Exception:
            with connect() as conn:conn.execute("UPDATE training_jobs SET status='Fallido',detail='No se pudo entrenar. Revisa dataset y dependencias.',finished_at=now() WHERE id=%s",(identifier,))
    threading.Thread(target=worker,daemon=True).start()
    return {'id':identifier}

def report_csv():
    stream=io.StringIO(newline='');writer=csv.writer(stream)
    writer.writerow(['Registro','Nombre','Periodo','Etapa','Modelo','Nivel','Probabilidad bajo','Probabilidad medio','Probabilidad alto','Fecha'])
    with connect() as conn:
        for r in conn.execute('''SELECT p.*,s.name,r.period,m.stage FROM predictions p LEFT JOIN records r ON r.id=p.record_id
          LEFT JOIN students s ON s.id=r.student_id JOIN model_versions m ON m.id=p.model_id ORDER BY p.id'''):
            values=[r['record_id'] or '',r['name'] or 'Formulario',r['period'] or '',r['stage'],r['model_id'],r['level'],*[r['probabilities'].get(k,0) for k in LABELS],r['created_at'].isoformat()]
            writer.writerow([("'"+v if isinstance(v,str) and v.startswith(('=','+','-','@')) else v) for v in values])
    return ('\ufeff'+stream.getvalue()).encode('utf-8')

def import_csv(data):
    content=data.get('csv');name=text(data.get('name'),'Archivo',120)
    if not isinstance(content,str) or not content.strip() or len(content)>3_000_000:raise ValueError('CSV vacío, inválido o mayor de 3 MB.')
    delimiter=';' if ';' in content.splitlines()[0] else ','
    reader=csv.DictReader(io.StringIO(content.lstrip('\ufeff')),delimiter=delimiter)
    required={'age','failures','traveltime','G1','G2'}
    if not required.issubset(reader.fieldnames or []):raise ValueError('Columnas requeridas: age, failures, traveltime, G1, G2. Opcionales: G3, name, asignatura.')
    imported=[]
    for index,r in enumerate(reader):
        if index>=10000:raise ValueError('Máximo 10000 registros por archivo.')
        try:
            feature=record_features({k:(int(r[k]) if r[k].strip() else None) for k in required})
            final=integer(int(r['G3']) if r.get('G3','').strip() else None,'G3',0,20,True)
        except (ValueError,TypeError,AttributeError):raise ValueError(f'Fila {index+2}: revisa los rangos numéricos y campos obligatorios.')
        imported.append((text(r.get('name') or f'Registro importado {index+1}','Nombre',100),text(r.get('asignatura') or 'General','Asignatura',60),feature,final))
    if not imported:raise ValueError('El archivo no contiene registros.')
    import hashlib
    checksum=hashlib.sha256(content.encode()).hexdigest();identifier='CSV-'+checksum[:16]
    period=text(data.get('period'),'Periodo',40)
    directory=ROOT/'data'/'datasets';directory.mkdir(parents=True,exist_ok=True)
    path=directory/(identifier+'.csv')
    with connect() as conn:
        conn.execute('SELECT pg_advisory_xact_lock(hashtext(%s))',(checksum,))
        if conn.execute('SELECT 1 FROM datasets WHERE sha256=%s',(checksum,)).fetchone():raise ValueError('Este archivo ya está importado. No se duplicaron registros.')
        if not conn.execute('SELECT 1 FROM periods WHERE code=%s',(period,)).fetchone():raise ValueError('Periodo inválido.')
        path.write_text(content,encoding='utf-8',newline='')
        conn.execute('INSERT INTO datasets(id,name,sha256,row_count,source,filename,description) VALUES(%s,%s,%s,%s,%s,%s,%s)',
            (identifier,name,checksum,len(imported),'Importación local',str(path.relative_to(ROOT)),'Importación validada; original conservado.'))
        for index,(label,subject,feature,g3) in enumerate(imported):
            record_id=identifier+'-'+str(index+1)
            conn.execute('INSERT INTO students(id,name,source) VALUES(%s,%s,%s)',(record_id,label,name))
            conn.execute('INSERT INTO records(id,student_id,period,subject,features,g3,dataset_id,source_row) VALUES(%s,%s,%s,%s,%s,%s,%s,%s)',
             (record_id,record_id,period,subject,Jsonb(feature),g3,identifier,index+1))
    return {'id':identifier,'count':len(imported)}
