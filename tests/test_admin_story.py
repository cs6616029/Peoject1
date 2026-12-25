import copy, hashlib, unittest, io, base64
from unittest.mock import patch, Mock
from types import SimpleNamespace
from test_api import TestClient, app
import app as server
from PIL import Image

class TeacherCartoons(unittest.TestCase):
    def setUp(self):
        self.c=TestClient(app);self.h={'X-LS-Request':'1'}
        self.assertEqual(self.c.post('/login',data={'username':'teacher','password':'test-only-password-123'}).status_code,200)
    def update(self,section,rev):
        return self.c.put('/api/modules/batch',json={'revision':rev,'modules':{'lessons':section}},headers=self.h)
    def test_teacher_story_storage_and_archived_plans(self):
        b=self.c.get('/api/bootstrap').json(); self.assertEqual(b['role'],'teacher')
        original=copy.deepcopy(b['modules']['lessons']);section=copy.deepcopy(original)
        story={'title':'นิทานทดสอบ','unit':'colors','approved':False,'source':'Manual','pages':[{'text':'','question':'','icon':'🌈','motion':'float'} for _ in range(5)]}
        section['stories'].append(story)
        r=self.update(section,b['revision']);self.assertEqual(r.status_code,200,r.text)
        story['approved']=True
        self.assertEqual(self.update(section,r.json()['revision']).status_code,422)
        for p in story['pages']:p.update(text='เรื่องสมมติ',question='คำถาม')
        r=self.update(section,r.json()['revision']);self.assertEqual(r.status_code,200,r.text)
        self.assertIn(story,self.c.get('/api/modules/lessons').json()['data']['stories'])
        story['pages'][0]['image']='https://bad.example/child.jpg'
        self.assertEqual(self.update(section,r.json()['revision']).status_code,422)
        original['weekPlans'].append({'title':'test'})
        self.assertEqual(self.update(original,r.json()['revision']).status_code,403)
        original['weekPlans'].pop()
        self.assertEqual(self.update(original,r.json()['revision']).status_code,200)
    def test_teacher_generation_and_privacy(self):
        client=Mock();client.responses.create.return_value=SimpleNamespace(output_text='{"title":"Story","pages":'+__import__('json').dumps([{'text':'story','question':'question'}]*5)+'}')
        with patch.object(server,'ai_client',return_value=client):
            body={'kind':'story','unit':'colors','topic':'fictional rabbit'}
            self.assertEqual(self.c.post('/api/learning',json=body,headers=self.h).status_code,422)
            body['confirmed']=True
            self.assertEqual(self.c.post('/api/learning',json=body,headers=self.h).status_code,200)
            self.assertIn('fictional rabbit',client.responses.create.call_args.kwargs['input'])
            with patch.object(server,'DEMO',False),patch.object(server,'provider',return_value='openai'):
                self.assertEqual(self.c.post('/api/learning',json=body,headers=self.h).status_code,422)
        self.assertEqual(self.c.post('/api/learning',json={'kind':'plan','unit':'colors'},headers=self.h).status_code,410)
    def test_art_activity_and_image_generation(self):
        b=self.c.get('/api/bootstrap').json(); original=copy.deepcopy(b['modules']['lessons']);section=copy.deepcopy(original)
        section['artActivities']=[{'id':'a1','name':'ทะเลของเรา','theme':'fish','note':'วาดปลา'}]
        r=self.update(section,b['revision']);self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(self.c.get('/api/modules/lessons').json()['data']['artActivities'],section['artActivities'])
        section['artActivities'][0]['theme']='invalid';self.assertEqual(self.update(section,r.json()['revision']).status_code,422)
        self.assertEqual(self.update(original,r.json()['revision']).status_code,200)
        image=io.BytesIO();Image.new('RGB',(64,64),'green').save(image,format='PNG')
        client=Mock();client.images.generate.return_value=SimpleNamespace(data=[SimpleNamespace(b64_json=base64.b64encode(image.getvalue()).decode())])
        with patch.object(server,'ai_client',return_value=client):
            self.assertEqual(self.c.post('/api/cartoon/image',json={'prompt':'rabbit'},headers=self.h).status_code,422)
            r=self.c.post('/api/cartoon/image',json={'prompt':'rabbit','confirmed':True},headers=self.h);self.assertEqual(r.status_code,200,r.text);self.assertTrue(server.valid_cartoon_image(r.json()['image']))
    def test_admin_session(self):
        salt=b'0123456789abcdef';pw='test-admin-password-123'
        with patch.object(server,'ADMIN_HASH',salt.hex()+':'+hashlib.pbkdf2_hmac('sha256',pw.encode(),salt,600000).hex()):
            c=TestClient(app);self.assertEqual(c.post('/login',data={'username':'admin','password':pw}).status_code,200);self.assertEqual(c.get('/api/bootstrap').json()['role'],'admin')
            with patch.object(server,'ADMIN_HASH','changed'):self.assertEqual(c.get('/api/bootstrap').status_code,401)
