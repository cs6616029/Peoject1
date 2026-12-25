import unittest,base64,subprocess,tempfile,os
from pathlib import Path
from unittest.mock import patch,Mock
from fastapi import FastAPI,HTTPException
from fastapi.testclient import TestClient
from cartoon_video import install_video,ffmpeg
from PIL import Image

class MotionTest(unittest.TestCase):
    @patch.dict(os.environ,{'ALLOW_AI':'1','GEMINI_API_KEY':'mock'})
    @patch('cartoon_video.httpx.post')
    def test_movie(self,post):
        app=FastAPI()
        def check(r):
            if not r.headers.get('authorized'):raise HTTPException(401)
        install_video(app,check)
        c=TestClient(app)
        url='/api/cartoon-video'
        self.assertEqual(c.post(url).status_code,401)
        c.headers.update({'authorized':'yes'})
        self.assertEqual(c.post(url,json={}).status_code,400)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'test.mp4'
            subprocess.run([ffmpeg(),'-v','error','-f','lavfi','-i','testsrc2=size=160x90:rate=10','-t','1','-c:v','libx264',str(p)],check=True)
            jpg=p.with_suffix('.jpg')
            Image.new('RGB',(50,50),'green').save(jpg)
            b={'original':'data:image/jpeg;base64,'+base64.b64encode(jpg.read_bytes()).decode(),'approved':True,'seconds':10,'prompt':'ปลาว่ายน้ำ'}
            self.assertEqual(c.post(url,json=dict(b,seconds=60)).status_code,422)
            post.assert_not_called()
            post.return_value=Mock(status_code=200)
            post.return_value.json.return_value={'steps':[{'type':'model_output','content':[{'type':'video','mime_type':'video/mp4','data':base64.b64encode(p.read_bytes()).decode()}]}]}
            res=c.post(url,json=b)
            self.assertEqual(res.status_code,200,res.text[:50] if res.status_code!=200 else '')
            self.assertEqual(res.headers['content-type'],'video/mp4')
            opts=post.call_args.kwargs['json']
            self.assertEqual(opts['response_format']['duration'],'10s')
            self.assertIn('ปลาว่ายน้ำ',opts['input'][1]['text'])
            p.write_bytes(res.content)
            subprocess.run([ffmpeg(),'-v','error','-i',str(p),'-f','null','-'],check=True)
            group=[{'image':b['original'],'label':'เพื่อน'+str(i)} for i in range(6)]
            res=c.post(url,json=dict(b,drawings=group))
            self.assertEqual(res.status_code,200)
            parts=post.call_args.kwargs['json']['input']
            self.assertEqual([x['type'] for x in parts],['image']*6+['text'])
            self.assertIn('เพื่อน5',parts[-1]['text'])
            for invalid in ([],group+group,[{'image':'invalid'}]):
                self.assertEqual(c.post(url,json=dict(b,drawings=invalid)).status_code,422)
            self.assertEqual(post.call_count,2)
            post.return_value.status_code=429
            self.assertEqual(c.post(url,json=b).status_code,502)
