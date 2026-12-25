import json, os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import httpx
from test_api import TestClient, app
import app as server
from configure_gemini import update_settings

def response(questions, finish='STOP'):
    return httpx.Response(200, json={'candidates':[{'finishReason':finish,'content':{'parts':[{'text':json.dumps({'questions':questions},ensure_ascii=False)}]}}]}, request=httpx.Request('POST','https://example.invalid'))

def questions(n):
    return [{'q':f'คำถามที่ {i+1} ใช่ไหม?', 'cat':'ผลไม้', 'pic':'🍎','yes':i%2==0} for i in range(n)]

class GeminiQuizTest(unittest.TestCase):
    def setUp(self):
        self.c=TestClient(app)
        self.h={'X-LS-Request':'1'}
        self.c.post('/login',data={'username':'teacher','password':'test-only-password-123'})
        self.env=patch.dict(os.environ,{'AI_PROVIDER':'gemini','ALLOW_AI':'1','GEMINI_API_KEY':'not-a-real-test-key','GEMINI_TEXT_MODEL':'gemini-3.1-flash-lite'})
        self.env.start();self.addCleanup(self.env.stop)

    @patch('ai_provider.httpx.post')
    def test_generate_ten_and_preserve_review(self,post):
        post.return_value=response(questions(10))
        self.assertTrue(self.c.get('/api/quiz/ai-status').json()['configured'])
        before=self.c.get('/api/bootstrap').json()
        r=self.c.post('/api/quiz/create',headers=self.h,json={'unit':'fruit','count':10,'age':'2-4'})
        self.assertEqual(r.status_code,200,r.text)
        data=r.json();self.assertTrue(data['draft']);self.assertEqual(data['provider'],'gemini')
        self.assertEqual(len(data['questions']),10)
        args,kwargs=post.call_args
        self.assertTrue(args[0].endswith('/gemini-3.1-flash-lite:generateContent'))
        self.assertEqual(kwargs['headers']['x-goog-api-key'],'not-a-real-test-key')
        generation=kwargs['json']['generationConfig']
        self.assertEqual(generation['responseMimeType'],'application/json')
        self.assertEqual(generation['responseJsonSchema']['properties']['questions']['minItems'],10)
        self.assertNotIn('not-a-real-test-key',json.dumps(kwargs['json']))
        prompt=kwargs['json']['contents'][0]['parts'][0]['text']
        self.assertEqual(prompt,'หัวข้อ ผลไม้ อายุ 2–4 ปี (เล่นร่วมกันทั้งห้อง) จำนวน 10 ข้อ')
        self.assertEqual(self.c.get('/api/bootstrap').json()['revision'],before['revision'])
        # Approved draft saves through the existing atomic module API.
        games=before['modules']['games']
        item={'id':'test-gemini-set','title':'ชุดผลไม้','source':'Gemini AI','approved':True,'questions':data['questions']}
        games['quizSets']=[*games.get('quizSets',[]),item]
        rr=self.c.put('/api/modules/batch',headers=self.h,json={'revision':before['revision'],'modules':{'games':games}})
        self.assertEqual(rr.status_code,200,rr.text)
        after=self.c.get('/api/bootstrap').json()
        self.assertIn(item,after['modules']['games']['quizSets'])

    @patch('ai_provider.httpx.post')
    def test_real_mode_only_preset_data(self,post):
        post.return_value=response(questions(3))
        with patch.object(server,'DEMO',False):
            self.assertFalse(self.c.get('/api/bootstrap').json()['ai'])
            self.assertTrue(self.c.get('/api/bootstrap').json()['quiz_ai'])
            r=self.c.post('/api/quiz/create',headers=self.h,json={'unit':'shapes','count':3,'age':'3'})
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(post.call_args.kwargs['json']['contents'][0]['parts'][0]['text'],'หัวข้อ รูปทรงรอบตัว อายุ 3 ปี จำนวน 3 ข้อ')

    @patch('ai_provider.httpx.post')
    def test_invalid_requests_never_reach_provider(self,post):
        for body in ({'unit':'fruit','count':100},{'unit':'child name','count':3},{'unit':[],'count':3},{'unit':'fruit','count':True},{'unit':'fruit','count':3,'age':'15'},{'unit':'fruit','count':3,'student':'private'}):
            r=self.c.post('/api/quiz/create',headers=self.h,json=body);self.assertEqual(r.status_code,422,r.text)
        self.assertEqual(TestClient(app).post('/api/quiz/create',headers=self.h,json={'unit':'fruit','count':3}).status_code,401)
        self.assertEqual(post.call_count,0)

    @patch('ai_provider.httpx.post')
    def test_error_no_silent_fallback(self,post):
        post.return_value=httpx.Response(429)
        r=self.c.post('/api/quiz/create',headers=self.h,json={'unit':'fruit','count':3})
        self.assertEqual(r.status_code,429);self.assertEqual(post.call_count,1)
        post.return_value=response([{'q':'test '+str(i),'cat':'ผลไม้','pic':'🍎','yes':True} for i in range(5)])
        self.assertEqual(self.c.post('/api/quiz/create',headers=self.h,json={'unit':'fruit','count':5}).status_code,502)
        post.return_value=response(questions(3),finish='MAX_TOKENS')
        self.assertEqual(self.c.post('/api/quiz/create',headers=self.h,json={'unit':'fruit','count':3}).status_code,502)
        with patch.dict(os.environ,{'GEMINI_API_KEY':''}):
            self.assertFalse(self.c.get('/api/quiz/ai-status').json()['configured'])
            self.assertEqual(self.c.post('/api/quiz/create',headers=self.h,json={'unit':'fruit','count':3}).status_code,503)

    def test_setup_keeps_other_settings(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'.env';p.write_text('APP_PASSWORD=private\nDATABASE_URL=old\nALLOW_AI=0\nGEMINI_API_KEY=\nAI_PROVIDER=ollama\n',encoding='utf-8')
            update_settings(p,'a'*30,'gemini-3.1-flash-lite')
            s=p.read_text(encoding='utf-8')
            self.assertIn('APP_PASSWORD=private',s);self.assertIn('DATABASE_URL=old',s)
            self.assertIn('ALLOW_AI=1',s);self.assertIn('AI_PROVIDER=gemini',s)
            self.assertIn('GEMINI_API_KEY='+'a'*30,s)
            with self.assertRaises(ValueError):update_settings(p,'bad\nKEY=x','gemini-x')
            self.assertEqual(p.read_text(),s)

    @patch('ai_provider.httpx.post')
    def test_setup_probe(self,post):
        from configure_gemini import verify_and_save
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'.env';p.write_text('APP_USER=teacher\n')
            post.return_value=httpx.Response(403)
            with self.assertRaises(server.HTTPException):verify_and_save(p,'x'*32,'gemini-test')
            self.assertEqual(p.read_text(),'APP_USER=teacher\n')
            post.return_value=response(questions(1))
            self.assertEqual(verify_and_save(p,'x'*32,'gemini-test'),questions(1)[0])
            self.assertIn('GEMINI_API_KEY='+'x'*32,p.read_text())
            self.assertEqual(post.call_args.kwargs['headers']['x-goog-api-key'],'x'*32)
            self.assertEqual(os.environ['GEMINI_API_KEY'],'not-a-real-test-key')
