import os
import uuid
import unittest
from unittest.mock import patch
from psycopg import sql
from psycopg.types.json import Jsonb
import db
import services
from modeling import make_features, artifact


class FeatureTests(unittest.TestCase):
    def test_future_grade_never_enters_model(self):
        a={'age':17,'failures':0,'traveltime':1,'G1':10,'G2':12,'G3':0}
        b={**a,'G3':20,'name':'Not a model feature'}
        self.assertTrue(make_features([a],'E2').equals(make_features([b],'E2')))

    def test_stage_does_not_require_future_grades(self):
        row={'age':17,'failures':0,'traveltime':1}
        self.assertEqual(len(make_features([row],'E0').columns),4)
        with self.assertRaises(ValueError): make_features([row],'E1')
        with self.assertRaises(ValueError): make_features([{**row,'G1':10}],'E2')


@unittest.skipUnless(os.getenv('SIPRA_TEST_DB')=='1','Integration requires explicit SIPRA_TEST_DB=1')
class PersistenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema='sipra_test_'+uuid.uuid4().hex
        cls.original_connect=staticmethod(db.connect)
        with cls.original_connect() as conn:
            conn.execute(sql.SQL('CREATE SCHEMA {}').format(sql.Identifier(cls.schema)))
            cls.model=conn.execute("SELECT * FROM model_versions WHERE stage='E2' AND active").fetchone()
        def isolated():
            conn=cls.original_connect()
            conn.execute(sql.SQL('SET search_path TO {}').format(sql.Identifier(cls.schema)))
            return conn
        cls.connection=staticmethod(isolated)
        cls.patch=patch('services.connect',isolated);cls.patch.start()
        with isolated() as conn:
            conn.execute(db.SCHEMA)
            m=cls.model
            conn.execute('INSERT INTO model_versions(id,name,stage,artifact,artifact_sha256,metadata,active) VALUES(%s,%s,%s,%s,%s,%s,true)',
             (m['id'],m['name'],m['stage'],m['artifact'],m['artifact_sha256'],Jsonb(m['metadata'])))
            conn.execute("INSERT INTO periods(code,name,status) VALUES('TEST','Prueba aislada','Activo')")

    @classmethod
    def tearDownClass(cls):
        cls.patch.stop()
        assert cls.schema.startswith('sipra_test_') and len(cls.schema)==43
        with cls.original_connect() as conn:
            conn.execute(sql.SQL('DROP SCHEMA {} CASCADE').format(sql.Identifier(cls.schema)))

    def new_student(self):
        data={'name':'Prueba aislada','period':'TEST','subject':'General','active':True,
              'features':{'age':17,'failures':0,'traveltime':1,'G1':10,'G2':12},'g3':13}
        data['id']=services.save_student(data)['id'];data['version']=1
        return data

    def test_persistence_prediction_idempotency_and_staleness(self):
        data=self.new_student()
        payload={'ids':[data['id']],'stage':'E2','request_id':str(uuid.uuid4())}
        first=services.predict_records(payload)
        second=services.predict_records(payload)
        self.assertEqual(str(first['results'][0]['id']),str(second['results'][0]['id']))
        with self.connection() as conn:
            count=conn.execute('SELECT count(*) AS n FROM predictions WHERE request_id=%s',(payload['request_id'],)).fetchone()['n']
            self.assertEqual(count,1)
            saved=conn.execute('SELECT inputs FROM predictions WHERE request_id=%s',(payload['request_id'],)).fetchone()['inputs']
            self.assertNotIn('G3',saved);self.assertNotIn('name',saved)
        data['features']['G2']=14;services.save_student(data)
        with self.assertRaises(ValueError):services.save_student(data)
        output=services.state()
        self.assertTrue(next(p for p in output['latest'] if p['student']==data['id'])['stale'])

    def test_followup_and_configuration_persist(self):
        data=self.new_student()
        services.followup({'id':data['id'],'note':'Revisar hábitos','action':'Tutoría'})
        services.configure({'days':14,'min':200})
        snapshot=services.state()
        self.assertEqual(snapshot['config']['days'],14)
        self.assertTrue(any(f['student']==data['id'] for f in snapshot['follow']))

    def test_invalid_batch_rolls_back_all_predictions(self):
        a=self.new_student();b=self.new_student();b['features']['G2']=None;services.save_student(b)
        request=str(uuid.uuid4())
        with self.assertRaises(ValueError):services.predict_records({'ids':[a['id'],b['id']],'stage':'E2','request_id':request})
        with self.connection() as conn:self.assertEqual(conn.execute('SELECT count(*) AS n FROM predictions WHERE request_id=%s',(request,)).fetchone()['n'],0)

    def test_csv_invalid_row_does_not_partially_import(self):
        with self.assertRaises(ValueError):services.import_csv({'name':'empty.csv','period':'TEST','csv':''})
        before=len(services.state()['students'])
        content='age,failures,traveltime,G1,G2\n17,0,1,10,12\n17,0,1,99,12\n'
        with self.assertRaises(ValueError):services.import_csv({'name':'bad.csv','period':'TEST','csv':content})
        self.assertEqual(len(services.state()['students']),before)

    def test_record_deactivation_prevents_prediction(self):
        data=self.new_student();data['active']=False;services.save_student(data)
        with self.assertRaises(ValueError):services.predict_records({'ids':[data['id']],'stage':'E2','request_id':str(uuid.uuid4())})

    def test_holdout_metric_and_split_match_saved_artifact(self):
        import pandas as pd
        from sklearn.metrics import accuracy_score
        from modeling import GROUP_COLUMNS,target
        m=self.model;meta=m['metadata']
        with self.original_connect() as conn:
            file=conn.execute('SELECT filename FROM datasets WHERE id=%s',(meta['dataset_id'],)).fetchone()['filename']
        frame=pd.read_csv(db.ROOT/file,sep=';')
        train_ids,test_ids=meta['train_indices'],meta['test_indices']
        self.assertFalse(set(train_ids)&set(test_ids))
        groups=pd.util.hash_pandas_object(frame[GROUP_COLUMNS],index=False)
        self.assertFalse(set(groups.iloc[train_ids])&set(groups.iloc[test_ids]))
        prediction=artifact(m['artifact'],m['artifact_sha256']).predict(make_features(frame.iloc[test_ids].to_dict('records'),'E2'))
        self.assertAlmostEqual(accuracy_score(target(frame.iloc[test_ids]),prediction),meta['accuracy'])


if __name__=='__main__':unittest.main()
