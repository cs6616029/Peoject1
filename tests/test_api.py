import os,tempfile,unittest
from pathlib import Path
os.environ['APP_USER']='teacher'
os.environ['APP_PASSWORD']='test-only-password-123'
os.environ['SESSION_SECRET']='test-only-secret-123456789012345678901234567890'
os.environ['DEMO_MODE']='1'
os.environ['ALLOW_AI']='0'
tmp=tempfile.TemporaryDirectory()
os.environ['DATABASE_URL']='sqlite:///'+str(Path(tmp.name)/'test.db')
from fastapi.testclient import TestClient
from app import app
class TestAPI(unittest.TestCase):
    def test_session_persistence_conflict(self):
        c=TestClient(app); headers={'X-LS-Request':'1'}
        self.assertEqual(c.get('/api/state').status_code,401)
        self.assertEqual(c.post('/login',data={'username':'teacher','password':'bad'}).status_code,401)
        self.assertEqual(c.post('/login',data={'username':'teacher','password':'test-only-password-123'}).status_code,200)
        r=c.get('/api/state').json(); d=r['data'];d['db']['children'][0]['name']='ทดสอบ'
        payload={'revision':r['revision'],'data':d}
        self.assertEqual(c.put('/api/state',json=payload).status_code,403)
        self.assertEqual(c.put('/api/state',json=payload,headers=headers).status_code,200)
        self.assertEqual(c.put('/api/state',json=payload,headers=headers).status_code,409)
        self.assertEqual(c.get('/api/state').json()['data']['db']['children'][0]['name'],'ทดสอบ')
        self.assertEqual(c.post('/api/assistant',json={'question':'สรุป'},headers=headers).status_code,503)
        self.assertEqual(c.post('/api/logout',json={},headers=headers).status_code,200)
        self.assertEqual(c.get('/api/state').status_code,401)
    def test_learning_access_and_schema(self):
        from app import validate_learning
        c=TestClient(app); h={'X-LS-Request':'1'}
        self.assertEqual(c.post('/api/learning',json={'unit':'colors','kind':'plan'},headers=h).status_code,401)
        c.post('/login',data={'username':'teacher','password':'test-only-password-123'})
        self.assertEqual(c.post('/api/learning',json={'unit':'private text','kind':'plan'},headers=h).status_code,422)
        self.assertEqual(c.post('/api/learning',json={'unit':'colors','kind':'plan'},headers=h).status_code,410)
        d={'goal':'goal','activities':['activity']*6,'materials':'media','assessment':'observe'}
        self.assertEqual(len(validate_learning('plan',{'days':[d]*5})['days']),5)
        with self.assertRaises(ValueError):validate_learning('plan',{'days':[d]})
        self.assertEqual(len(validate_learning('story',{'title':'title','pages':[{'text':'story','question':'question'}]*5})['pages']),5)
if __name__=='__main__':unittest.main()
