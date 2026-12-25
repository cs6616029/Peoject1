import copy, unittest
from test_api import app, TestClient

class ScheduleAPI(unittest.TestCase):
    def setUp(self):
        self.c=TestClient(app)
        self.h={'X-LS-Request':'1'}
        self.c.post('/login',data={'username':'teacher','password':'test-only-password-123'})
        b=self.c.get('/api/bootstrap').json()
        self.c.post('/api/demo/reset?revision='+str(b['revision']),json={},headers=self.h)
        self.b=self.c.get('/api/bootstrap').json()
    def update(self,activities,rev=None):
        section=copy.deepcopy(self.b['modules']['lessons'])
        section['activities']=activities
        return self.c.put('/api/modules/batch',json={'revision':self.b['revision'] if rev is None else rev,'modules':{'lessons':section}},headers=self.h)
    def test_schedule_crud(self):
        old={'time':'ช่วงเช้า','name':'กิจกรรมเดิม','note':''}
        slot={'day':0,'start':'08:30','end':'09:30','code':'001','name':'กิจกรรมสี','teacher':'ครู','note':''}
        r=self.update([old,slot]); self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(self.c.get('/api/modules/lessons').json()['data']['activities'],[old,slot])
        slot['end']='10:00'
        r=self.update([old,slot],r.json()['revision']); self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(self.c.get('/api/modules/lessons').json()['data']['activities'][1]['end'],'10:00')
        r=self.update([old],r.json()['revision']); self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(self.c.get('/api/modules/lessons').json()['data']['activities'],[old])
    def test_schedule_validation(self):
        x={'day':0,'start':'08:30','end':'09:30','code':'001','name':'กิจกรรมสี'}
        for rows in ([x,{**x,'start':'09:00','end':'10:00'}],[{**x,'start':'08:99'}],[{**x,'code':''}],[{**x,'day':7}],[{**x,'end':'08:30'}]):
            self.assertEqual(self.update(rows).status_code,422)
        self.assertEqual(self.c.get('/api/bootstrap').json()['revision'],self.b['revision'])
        self.assertEqual(self.update([x,{**x,'start':'09:30','end':'10:00'}]).status_code,200)
