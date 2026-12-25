import os, unittest, json
from unittest.mock import patch
from test_api import TestClient, app
import hashlib
import app as server
import httpx
from ai_provider import TextClient, text_ready, image_ready

class ProviderTests(unittest.TestCase):
    def setUp(self):
        self.c=TestClient(app); self.h={'X-LS-Request':'1'}
        self.c.post('/login',data={'username':'teacher','password':'test-only-password-123'})
        self.env=patch.dict(os.environ,{'AI_PROVIDER':'gemini','ALLOW_AI':'1','ALLOW_IMAGE_AI':'1','OPENAI_API_KEY':'not-a-real-key','GEMINI_API_KEY':'test-key','GEMINI_TEXT_MODEL':'gemini-3.1-flash-lite'})
        self.env.start();self.addCleanup(self.env.stop)
    def response(self,text):
        return httpx.Response(200,json={'candidates':[{'finishReason':'STOP','content':{'parts':[{'thought':True,'text':'hidden'},{'text':text}]}}]},request=httpx.Request('POST','https://example.invalid'))
    def test_config_and_no_paid_image(self):
        s=self.c.get('/api/state').json()
        self.assertEqual(s['ai_provider'],'gemini');self.assertTrue(s['ai']);self.assertFalse(s['image_ai'])
        self.assertFalse(text_ready(False));self.assertFalse(image_ready())
        self.assertEqual(self.c.post('/api/art',json={},headers=self.h).status_code,503)
        self.assertNotIn('test-key',json.dumps(s))
    @patch('ai_provider.httpx.post')
    def test_all_text_endpoints(self,post):
        salt=b'0123456789abcdef';password='test-admin-password-123'
        with patch.object(server,'ADMIN_HASH',salt.hex()+':'+hashlib.pbkdf2_hmac('sha256',password.encode(),salt,600000).hex()):
            self.assertEqual(self.c.post('/login',data={'username':'admin','password':password}).status_code,200)
            self.check_text_endpoints(post)
    def check_text_endpoints(self,post):
        cases=[('/api/assistant',{'question':'PRIVATE-NAME','intent':'overview'},'สรุปข้อมูล'),('/api/report-advice',{'start':'2026-01-01','end':'2026-01-01'},'ข้อเสนอแนะ'),('/api/learning',{'unit':'colors','kind':'story'},json.dumps({'title':'นิทาน','pages':[{'text':'เรื่อง','question':'คำถาม'}]*5})),('/api/quiz/create',{'unit':'colors','count':3},json.dumps({'questions':[{'q':'คำถาม '+str(i),'cat':'สี','pic':'🍌','yes':i%2==0} for i in range(3)]})),('/api/quiz/advice',{},'กิจกรรมทบทวน')]
        for path,body,answer in cases:
            with self.subTest(path=path):
                post.return_value=self.response(answer)
                r=self.c.post(path,json=body,headers=self.h);self.assertEqual(r.status_code,200,r.text)
                args,kw=post.call_args
                self.assertTrue(args[0].endswith('/gemini-3.1-flash-lite:generateContent'))
                self.assertEqual(kw['headers']['x-goog-api-key'],'test-key')
                self.assertNotIn('PRIVATE-NAME',json.dumps(kw['json']))
                self.assertNotIn('test-key',json.dumps(kw['json']))
                if path in ('/api/learning','/api/quiz/create'):self.assertEqual(kw['json']['generationConfig']['responseMimeType'],'application/json')
    @patch('ai_provider.httpx.post')
    def test_quota_and_no_fallback(self,post):
        post.return_value=httpx.Response(429)
        r=self.c.post('/api/assistant',json={'question':'สรุป'},headers=self.h)
        self.assertEqual(r.status_code,429);self.assertEqual(post.call_count,1)
        self.assertNotIn('test-key',r.text)
    @patch('ai_provider.httpx.Client')
    def test_ollama_loopback(self,client):
        with patch.dict(os.environ,{'AI_PROVIDER':'ollama'}):
            conn=client.return_value.__enter__.return_value
            conn.post.return_value=httpx.Response(200,json={'message':{'content':'local result'}},request=httpx.Request('POST','http://127.0.0.1:11434'))
            out=TextClient('ollama').create(instructions='JSON',input='demo',max_output_tokens=200)
            self.assertEqual(out.output_text,'local result');self.assertEqual(conn.post.call_args.args[0],'http://127.0.0.1:11434/api/chat')
            self.assertFalse(image_ready())
