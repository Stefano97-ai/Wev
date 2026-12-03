"""Reproducible logistic models; historical 86.75% is NOT asserted."""
import hashlib
import json
import math
import uuid
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
import joblib
import pandas as pd
from psycopg.types.json import Jsonb
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, recall_score, confusion_matrix
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from db import ROOT, connect

LABELS = ['Bajo', 'Medio', 'Alto']
BASE = ['age', 'failures', 'traveltime']
FEATURES = {'E0': BASE+['riesgo_historico'], 'E1': BASE+['riesgo_historico','G1'],
 'E2': BASE+['riesgo_historico','G1','G2','promedio_parcial','tendencia_academica','nota_minima','nota_maxima','variacion_absoluta']}
GROUP_COLUMNS = ['school','sex','age','address','famsize','Pstatus','Medu','Fedu','Mjob','Fjob','reason','nursery','internet']
LIMITS = {'age':(15,22),'failures':(0,3),'traveltime':(1,4),'G1':(0,20),'G2':(0,20)}

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def target(frame):
    return pd.cut(frame.G3, [-1,9,13,20], labels=LABELS).astype(str)

def make_features(rows, stage):
    if stage not in FEATURES:
        raise ValueError('Etapa inválida.')
    required = BASE + ([] if stage=='E0' else ['G1']) + (['G2'] if stage=='E2' else [])
    for i, row in enumerate(rows):
        for key in required:
            value = row.get(key)
            low, high = LIMITS[key]
            if type(value) not in (int,float) or not math.isfinite(value) or not low<=value<=high or value!=int(value):
                raise ValueError(f'Registro {i+1}: {key} debe ser un entero entre {low} y {high}.')
    x = pd.DataFrame(rows).copy()
    x['riesgo_historico'] = (x.failures>0).astype(int)
    if stage=='E2':
        x['promedio_parcial']=(x.G1+x.G2)/2
        x['tendencia_academica']=x.G2-x.G1
        x['nota_minima']=x[['G1','G2']].min(axis=1)
        x['nota_maxima']=x[['G1','G2']].max(axis=1)
        x['variacion_absoluta']=(x.G2-x.G1).abs()
    return x[FEATURES[stage]]

@lru_cache(maxsize=24)
def artifact(path, checksum):
    full = (ROOT/path).resolve()
    if ROOT not in full.parents or digest(full)!=checksum:
        raise ValueError('El archivo del modelo no coincide con su versión registrada.')
    return joblib.load(full)

def infer(model, rows):
    pipeline=artifact(model['artifact'],model['artifact_sha256'])
    x=make_features(rows,model['stage'])
    labels=pipeline.predict(x)
    probabilities=pipeline.predict_proba(x)
    return [{'level':str(label), 'probabilities':{str(k):float(v) for k,v in zip(pipeline.classes_,probs)}} for label,probs in zip(labels,probabilities)]

def train(stage='E2', activate=False):
    if stage not in FEATURES: raise ValueError('Etapa inválida.')
    # Always load the immutable original observations, never predict on cleaned
    # target-selected rows and call that a population accuracy.
    with connect() as conn:
        dataset=conn.execute("SELECT * FROM datasets WHERE id='uci-original'").fetchone()
    if not dataset: raise ValueError('Carga primero el dataset original.')
    frame=pd.read_csv(ROOT/dataset['filename'],sep=';')
    if digest(ROOT/dataset['filename'])!=dataset['sha256']:
        raise ValueError('El dataset original fue modificado. Restaura la copia verificada.')
    groups=pd.util.hash_pandas_object(frame[GROUP_COLUMNS],index=False)
    splitter=GroupShuffleSplit(n_splits=1,test_size=.2,random_state=42)
    train_idx,test_idx=next(splitter.split(frame,groups=groups))
    x=make_features(frame.to_dict('records'),stage)
    y=target(frame)
    pipeline=Pipeline([('scale',StandardScaler()),('model',LogisticRegression(max_iter=3000,C=1.0,class_weight='balanced',random_state=42))])
    pipeline.fit(x.iloc[train_idx],y.iloc[train_idx])
    predicted=pipeline.predict(x.iloc[test_idx]); truth=y.iloc[test_idx]
    metadata={
      'accuracy':float(accuracy_score(truth,predicted)),
      'f1_macro':float(f1_score(truth,predicted,average='macro',zero_division=0)),
      'recall_bajo':float(recall_score(truth,predicted,labels=['Bajo'],average='macro',zero_division=0)),
      'confusion_matrix':confusion_matrix(truth,predicted,labels=LABELS).tolist(), 'labels':LABELS,
      'train_rows':len(train_idx),'test_rows':len(test_idx),'seed':42,
      'train_indices':[int(i) for i in train_idx], 'test_indices':[int(i) for i in test_idx],
      'features':FEATURES[stage], 'dataset_id':dataset['id'],'dataset_sha256':dataset['sha256'],
      'evaluation':'Holdout 20% por grupos aproximados de identidad; semilla 42. Sin eliminación de registros.',
      'limitations':'Agrupación aproximada por 13 atributos; no hay identificadores personales verificables. Dataset histórico, no validación institucional externa.',
      'historical_reference':86.75 if stage=='E2' else None,
      'historical_verified':False, 'reconstructed':True,
      'recipe':'Regresión logística C=1, balanced, StandardScaler. Variables académicas e ingeniería por etapa. No se ha recuperado la configuración exacta del experimento anterior.',
      'trained_at':datetime.now(timezone.utc).isoformat(),
    }
    model_id='LR-'+stage+'-'+uuid.uuid4().hex[:10]
    directory=ROOT/'models';directory.mkdir(exist_ok=True)
    file=directory/(model_id+'.joblib');joblib.dump(pipeline,file)
    (directory/(model_id+'.json')).write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf-8')
    with connect() as conn:
        if activate: conn.execute('UPDATE model_versions SET active=false WHERE stage=%s',(stage,))
        conn.execute('INSERT INTO model_versions(id,name,stage,artifact,artifact_sha256,metadata,active) VALUES(%s,%s,%s,%s,%s,%s,%s)',
          (model_id,'Regresión logística',stage,str(file.relative_to(ROOT)),digest(file),Jsonb(metadata),activate))
    return model_id, metadata
