import unittest
from test_api import app, TestClient

class StaffTest(unittest.TestCase):
    def test_individual(self):
        owner=TestClient(app)
        h={'X-LS-Request':'1'}
        self.assertEqual(owner.get('/api/staff/history').status_code,401)
        owner.post('/login',data=dict(username='teacher',password='test-only-password-123'))
        issued=owner.post('/api/staff/issue',headers=h).json()
        self.assertEqual(len(issued),4)
        self.assertEqual(owner.post('/api/staff/issue',headers=h).json(),{})
        for user,pw in issued.items():
            c=TestClient(app)
            c.post('/login',data=dict(username=user,password=pw))
            d=c.get('/api/bootstrap').json()
            self.assertEqual(d['username'],user)
            self.assertFalse(d['manager'])
            self.assertEqual(c.post('/api/staff/issue',headers=h).status_code,403)
            self.assertEqual(c.post('/api/demo/reset?revision=0',headers=h).status_code,403)
            self.assertEqual({x['actor'] for x in c.get('/api/staff/history?actor=teacher').json()['rows']},{user})
        students=d['modules']['students']
        students['children'][0]['name']='test-only-private'
        save=dict(revision=d['revision'],modules=dict(students=students))
        self.assertEqual(c.put('/api/modules/batch',headers=h,json=save).status_code,200)
        self.assertEqual(c.put('/api/modules/batch',headers=h,json=save).status_code,409)
        logs=owner.get('/api/staff/history?actor='+user).json()['rows']
        self.assertEqual(len(logs),2)
        self.assertNotIn('test-only-private',str(logs))
        self.assertIn('ทะเบียนเด็ก',logs[0]['action'])
        owner.post('/api/staff/issue?username='+user,headers=h)
        self.assertEqual(c.get('/api/bootstrap').status_code,401)
