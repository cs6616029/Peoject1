import copy,json,unittest
from test_api import app,TestClient
from app import store,read_state,today
from sqlalchemy import select

class ModularAPI(unittest.TestCase):
    def setUp(self):
        self.c=TestClient(app);self.h={'X-LS-Request':'1'}
        self.c.post('/login',data={'username':'teacher','password':'test-only-password-123'})
        b=self.c.get('/api/bootstrap').json()
        self.c.post('/api/demo/reset?revision='+str(b['revision']),json={},headers=self.h)
        self.b=self.c.get('/api/bootstrap').json()
    def batch(self,modules,rev=None):
        return self.c.put('/api/modules/batch',json={'revision':self.b['revision'] if rev is None else rev,'modules':modules},headers=self.h)
    def test_seed_from_database(self):
        self.assertEqual(TestClient(app).get('/api/students').status_code,401)
        self.assertEqual(len(self.b['modules']['students']['children']),39)
        self.assertEqual(self.c.get('/api/students?q=DEMO-039').json()['total'],1)
        with store.engine.connect() as c:
            self.assertEqual(len(c.execute(select(store.students)).all()),39)
            self.assertGreaterEqual(len(c.execute(select(store.modules)).all()),8)
    def test_module_update_and_conflict(self):
        m=copy.deepcopy(self.b['modules']);kids=m['students'];kids['children'][0]['name']='API-DEMO'
        self.assertEqual(self.batch({'students':kids}).status_code,200)
        self.assertEqual(self.c.get('/api/students/1').json()['student']['name'],'API-DEMO')
        self.assertEqual(self.batch({'students':kids}).status_code,409)
        self.assertEqual(self.c.get('/api/modules/games').json()['data'],m['games'])
        self.assertEqual(self.c.get('/api/bootstrap').json()['modules']['students']['children'][0]['name'],'API-DEMO')
    def test_attendance_health_dashboard_report(self):
        m=copy.deepcopy(self.b['modules'])
        m['attendance']['attendanceLogs']=[{'id':1,'status':'มาเรียน','time':today()+'T08:00:00+07:00'}]
        m['students']['children'][0]['status']='มาเรียน'
        m['health']['health']=[{'id':1,'date':today(),'status':'ปกติ','temp':'ปกติ'}]
        r=self.batch({k:m[k] for k in ('attendance','health','students')})
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(r.json()['dashboard']['present'],1)
        self.assertEqual(self.c.get('/api/dashboard').json()['screened'],1)
        d=self.c.get('/api/students/1').json()
        self.assertEqual(len(d['attendance']),1);self.assertEqual(len(d['health']),1)
        r=self.c.get('/api/reports/summary',params={'start':today(),'end':today()})
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(r.json()['groups'][0]['rows'][1][1],'1 คน-วัน')
    def test_create_edit_and_validate(self):
        r=self.c.post('/api/students',json={'revision':self.b['revision'],'student':{'name':'เด็กทดสอบ','age':'3 ปี','studentCode':'DEMO-040'}},headers=self.h)
        self.assertEqual(r.status_code,201,r.text)
        kid=r.json()['student'];self.assertEqual(kid['id'],40)
        r=self.c.put('/api/students/40',json={'revision':r.json()['revision'],'student':{'name':'แก้ไขจาก API'}},headers=self.h)
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(self.c.get('/api/students/40').json()['student']['name'],'แก้ไขจาก API')
        self.assertEqual(self.c.get('/api/students').json()['total'],40)
    def test_invalid_module_is_atomic(self):
        m=copy.deepcopy(self.b['modules']);m['budget']['budget']=-1
        r=self.batch({'budget':m['budget']})
        self.assertEqual(r.status_code,422)
        self.assertEqual(self.c.get('/api/bootstrap').json()['revision'],self.b['revision'])
