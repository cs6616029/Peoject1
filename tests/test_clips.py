import unittest
from test_api import TestClient, app
import struct

class TestClips(unittest.TestCase):
    def test_clip_crud_and_auth(self):
        c=TestClient(app); guest=TestClient(app)
        h={'X-LS-Request':'1','Content-Type':'video/mp4','X-Clip-Confirmed':'1'}
        # ISO BMFF header test fixture, not a playable video.
        video=struct.pack('>I4s4sI4s',20,b'ftyp',b'isom',0,b'isom')+struct.pack('>I4s',8,b'mdat')
        url='/api/clips?title=Rabbit&category=Animals'
        self.assertEqual(guest.get('/api/clips').status_code,401)
        self.assertEqual(guest.post(url,content=video,headers=h).status_code,401)
        self.assertEqual(c.post('/login',data={'username':'teacher','password':'test-only-password-123'}).status_code,200)
        self.assertEqual(c.post(url,content=b'not a video',headers=h).status_code,415)
        self.assertEqual(c.post(url,content=video,headers={k:v for k,v in h.items() if k!='X-Clip-Confirmed'}).status_code,422)
        self.assertEqual(c.post(url,content=video,headers={**h,'Content-Length':str(101*1024*1024)}).status_code,413)
        r=c.post(url,content=video,headers=h);self.assertEqual(r.status_code,200,r.text);id=r.json()['id'];path='/api/clips/'+id
        try:
            self.assertEqual(guest.get(path+'/video').status_code,401)
            self.assertEqual(c.get(path+'/video').content,video)
            r=c.get(path+'/video',headers={'Range':'bytes=0-7'});self.assertEqual(r.status_code,206);self.assertEqual(r.content,video[:8])
            self.assertEqual(c.put(path,json={'title':'Edited','category':'Animals'},headers={'X-LS-Request':'1'}).status_code,200)
            self.assertEqual(next(x for x in c.get('/api/clips').json()['clips'] if x['id']==id)['title'],'Edited')
            self.assertEqual(guest.delete(path,headers={'X-LS-Request':'1'}).status_code,401)
        finally:
            self.assertEqual(c.delete(path,headers={'X-LS-Request':'1'}).status_code,200)
        self.assertEqual(c.get(path+'/video').status_code,404)
