import unittest
from unittest.mock import patch
from configure_gemini import normalize_key, validate, prompt_key
class InputTest(unittest.TestCase):
    def test_normalizes(self):
        k='a'*30+'.b-_'
        for raw in [k,' GEMINI_API_KEY="'+k+'" ', "export GOOGLE_API_KEY='"+k+"'",'\ufeff'+k]:
            self.assertEqual(normalize_key(raw),k)
            validate(normalize_key(raw),'gemini-test')
    def test_bad(self):
        for key in ['', 'a...b','https://aistudio.google.com/apikey','abc '*10,'a'*22+'\nB=1']:
            with self.assertRaises(ValueError):validate(key,'gemini-test')
    @patch('configure_gemini.os.name','posix')
    @patch('configure_gemini.getpass.getpass',side_effect=['','bad','A'*33])
    def test_retry(self,read):
        self.assertEqual(prompt_key('','gemini-test'),'A'*33)
        self.assertEqual(read.call_count,3)
