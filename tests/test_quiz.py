import unittest,base64
from test_api import TestClient,app
import cv2,numpy as np
class QuizTest(unittest.TestCase):
    def setUp(self):
        self.c=TestClient(app);self.h={'X-LS-Request':'1'}
        self.c.post('/login',data={'username':'teacher','password':'test-only-password-123'})
    def test_scan_multiple(self):
        dictionary=cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_250)
        frame=np.full((500,1000),255,np.uint8)
        for i,m in enumerate([0,3,14,79]):
            x=30+i*240;frame[120:280,x:x+160]=cv2.aruco.generateImageMarker(dictionary,m,160)
        ok,buf=cv2.imencode('.jpg',frame)
        image='data:image/jpeg;base64,'+base64.b64encode(buf).decode()
        self.assertEqual(self.c.post('/api/quiz/scan',json={'image':image},headers=self.h).json(),{'markers':[0,3,14,79]})
        self.assertEqual(self.c.post('/api/quiz/scan',json={'image':'bad'},headers=self.h).status_code,422)
        self.assertEqual(TestClient(app).post('/api/quiz/scan',json={'image':image},headers=self.h).status_code,401)
        self.assertTrue(self.c.get('/api/quiz/markers').json()['cards'])
    def test_create_and_origin(self):
        from app import valid_quiz
        q={'q':'กล้วยสีเหลืองใช่ไหม','cat':'สี','pic':'🍌','yes':True}
        self.assertEqual(valid_quiz({'questions':[q]},1),[q])
        with self.assertRaises(ValueError):valid_quiz({'questions':[q,q]},2)
        self.assertEqual(self.c.post('/api/quiz/create',json={'unit':'colors','count':5},headers=self.h).status_code,503)
        self.assertEqual(self.c.post('/api/quiz/advice',json={},headers=self.h).status_code,503)
        self.assertEqual(self.c.post('/api/quiz/scan',json={},headers={**self.h,'Origin':'https://wrong.example'}).status_code,403)
        self.assertEqual(self.c.get('/login').headers['Referrer-Policy'],'same-origin')
