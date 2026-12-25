import unittest
from test_api import TestClient, app

class TestBranding(unittest.TestCase):
    def test_logo_and_favicon(self):
        c=TestClient(app)
        self.assertIn('/static/little-steps-logo.png',c.get('/login').text)
        for path in ('/static/little-steps-logo.png','/favicon.png','/favicon.ico'):
            r=c.get(path)
            self.assertEqual(r.status_code,200)
            self.assertEqual(r.headers['content-type'],'image/png')
            self.assertTrue(r.content.startswith(b'\x89PNG\r\n\x1a\n'))
        self.assertEqual(c.get('/api/students').status_code,401)
        self.assertEqual(c.get('/static/index.html').status_code,404)
        c.post('/login',data={'username':'teacher','password':'test-only-password-123'})
        self.assertIn('brand-with-logo',c.get('/').text)
        self.assertIn('/static/little-steps-logo.png',c.get('/').text)
