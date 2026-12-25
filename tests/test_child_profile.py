import copy,json,unittest
from test_api import TestClient,app
from app import aggregate
class ChildProfileTests(unittest.TestCase):
    def setUp(self):
        self.c=TestClient(app); self.h={'X-LS-Request':'1'}
        self.c.post('/login',data={'username':'teacher','password':'test-only-password-123'})
        self.before=self.c.get('/api/state').json()
    def write(self,d):
        return self.c.put('/api/state',json={'revision':self.before['revision'],'data':d},headers=self.h)
    def test_profile_roundtrip_and_private_fields(self):
        d=copy.deepcopy(self.before['data']);child=d['db']['children'][0]
        child.update(studentCode='DEMO-001',birthDate='2023-07-04',enrolledDate='2025-05-01',emergencyName='PRIVATE-DEMO-CONTACT',emergencyPhone='0000000000',pickupPerson='PRIVATE-DEMO-PICKUP',healthNote='PRIVATE-DEMO-HEALTH')
        r=self.write(d); self.assertEqual(r.status_code,200,r.text)
        saved=self.c.get('/api/state').json()['data'];self.assertEqual(saved['db']['children'][0],child)
        self.assertNotIn('PRIVATE-DEMO',json.dumps(aggregate(saved)))
        for key in ('sessions','questions'):
            self.assertEqual(saved['db'][key],self.before['data']['db'][key])
        self.assertEqual(saved['artworks'],self.before['data']['artworks'])
    def test_reject_duplicate_code_and_invalid_dates(self):
        d=copy.deepcopy(self.before['data']);kids=d['db']['children'];kids[0]['studentCode']='DUP';kids[1]['studentCode']='dup'
        self.assertEqual(self.write(d).status_code,422)
        kids[1]['studentCode']='';kids[0]['birthDate']='2023-02-30'
        self.assertEqual(self.write(d).status_code,422)
        kids[0]['birthDate']='2023-02-20';kids[0]['enrolledDate']='2022-01-01'
        self.assertEqual(self.write(d).status_code,422)
