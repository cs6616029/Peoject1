import copy
import unittest
from uuid import uuid4
from test_api import app, TestClient


class AssessmentTest(unittest.TestCase):
    def setUp(self):
        self.api = TestClient(app)
        self.api.post('/login', data={'username': 'teacher', 'password': 'test-only-password-123'})
        self.headers = {'X-LS-Request': '1'}
        self.base = {'id': str(uuid4()), 'type': 'person', 'week': '15', 'unit': '', 'topic': 'ผลไม้',
                     'date': '2026-10-02', 'kid': 1, 'name': 'ตัวอย่าง', 'marks': [0]*40+[2],
                     'age': '3–4', 'notes': ['']*41, 'extra': '',
                     'signs': [{'name': 'ตัวอย่าง', 'role': 'ครู', 'date': '2026-10-02', 'ink': [[[1, 1], [600, 148]]]}]}

    def read(self):
        r = self.api.get('/api/bootstrap').json()
        return r['revision'], r['modules']['learning']

    def write(self, rev, group):
        return self.api.put('/api/modules/batch', headers=self.headers,
                            json={'revision': rev, 'modules': {'learning': group}}).status_code

    def test_storage_and_old_client(self):
        for asset in ('assess.js', 'assess.css', 'assess_pdf.js'):
            self.assertEqual(TestClient(app).get('/evaluation/'+asset).status_code, 401)
            self.assertEqual(self.api.get('/evaluation/'+asset).status_code, 200)
        self.assertEqual(self.api.get('/evaluation/index.html').status_code, 404)
        rev, old = self.read()
        group = dict(old, teachingForms=[self.base])
        self.assertEqual(self.write(rev, group), 200)
        rev, current = self.read()
        self.assertEqual(current, group)
        del current['teachingForms']
        self.assertEqual(self.write(rev, current), 409)
        self.assertEqual(self.write(rev, dict(old, teachingForms=[])), 200)

    def test_reject_bad_documents_atomically(self):
        rev, orig = self.read()
        for changes in ({'age': ''}, {'marks': [3]*40}, {'marks': [4]*41}, {'marks': [True]*41},
                        {'week': ''}, {'topic': ' '}, {'date': '2026-02-30'}, {'extra': []}, {'kid': False}):
            doc = dict(self.base, **changes)
            self.assertEqual(self.write(rev, dict(orig, teachingForms=[doc])), 422)
        for name, coordinates in [('ครู', [[[0, 149]]]), ('', []), ('ครู', [[[False, 5]]])]:
            doc = copy.deepcopy(self.base)
            doc['signs'][0].update(name=name, ink=coordinates)
            self.assertEqual(self.write(rev, dict(orig, teachingForms=[doc])), 422)
        self.assertEqual(self.write(rev, dict(orig, teachingForms=[self.base, self.base])), 422)
        self.assertEqual(self.read(), (rev, orig))

    def test_classroom_absences(self):
        rev, orig = self.read()
        f = {k: self.base[k] for k in ('id', 'week', 'date', 'signs', 'unit', 'topic')}
        r = {'kid': 1, 'name': 'ตัวอย่าง', 'status': 'ป่วย', 'marks': [0]*6}
        f.update(type='group', rows=[r, r])
        self.assertEqual(self.write(rev, dict(orig, teachingForms=[f])), 422)
        f['rows'] = [dict(r, marks=[1]*6)]
        self.assertEqual(self.write(rev, dict(orig, teachingForms=[f])), 422)
        f['rows'] = [r]
        self.assertEqual(self.write(rev, dict(orig, teachingForms=[f])), 200)
        self.assertEqual(self.write(self.read()[0], dict(orig, teachingForms=[])), 200)


    def test_whole_class_and_single_child_forms(self):
        rev, orig = self.read()
        survey = dict(self.base, version=2, type='group')
        del survey['kid'], survey['name']
        single = dict(self.base, version=2, id=str(uuid4()), marks=[3, 2, 0, 1, 2, 3], status='ร่วมกิจกรรม')
        del single['notes'], single['age']
        absent = dict(single, id=str(uuid4()), status='ป่วย', marks=[0]*6, kid=2)
        invalid = [
            dict(survey, kid=1), dict(survey, name='เด็ก'), dict(survey, marks=[3]*6),
            dict(survey, notes=['']*40), dict(survey, version=3),
            dict(single, kid=0), dict(single, name=''), dict(single, status='ลา'),
            dict(single, marks=[1]*41), dict(absent, status='invalid')
        ]
        for item in invalid:
            self.assertEqual(self.write(rev, dict(orig, teachingForms=[item])), 422)
        docs = dict(orig, teachingForms=[survey, single, absent])
        self.assertEqual(self.write(rev, docs), 200)
        new_rev, saved = self.read()
        self.assertEqual(saved, docs)
        self.assertEqual(self.write(new_rev, dict(orig, teachingForms=[])), 200)

    def test_individual_roster(self):
        rev, orig = self.read()
        doc = {k: self.base[k] for k in ('id', 'week', 'date', 'signs', 'unit', 'topic')}
        row = {'kid': 1, 'name': 'ตัวอย่าง 1', 'marks': [3, 2, 1, 0, 3, 1], 'status': 'ร่วมกิจกรรม'}
        away = dict(row, kid=2, name='ตัวอย่าง 2', marks=[0]*6, status='ขาด')
        doc.update(version=3, type='person', rows=[row, away])
        for bad in (dict(doc, type='group'), dict(doc, rows=[]), dict(doc, rows=[row, row]),
                    dict(doc, rows=[dict(row, status='ป่วย')]), dict(doc, rows=[dict(row, marks=[1]*5)]),
                    dict(doc, kid=1), dict(doc, version=4)):
            self.assertEqual(self.write(rev, dict(orig, teachingForms=[bad])), 422)
        expected = dict(orig, teachingForms=[doc])
        self.assertEqual(self.write(rev, expected), 200)
        new_rev, current = self.read()
        self.assertEqual(current, expected)
        self.assertEqual(self.write(new_rev, dict(orig, teachingForms=[])), 200)

    def test_summary_keeps_management_review_on_paper(self):
        rev, orig = self.read()
        f = {k: self.base[k] for k in ('id', 'week', 'date', 'signs', 'unit', 'topic')}
        f.update(type='summary', version=2, results=['ผลการจัดกิจกรรม'] * 6, plan='', issue='')
        blank = {'role': 'ครู', 'name': '', 'date': '', 'ink': []}
        f['signs'].append(blank)
        for bad in (dict(f, comment=''), dict(f, signs=f['signs'] + [blank]),
                    dict(f, signs=f['signs'][:1]), dict(f, results=[''] * 5)):
            self.assertEqual(self.write(rev, dict(orig, teachingForms=[bad])), 422)
        legacy = dict(f, id=str(uuid4()), signs=f['signs'] + [blank], comment='')
        del legacy['version']
        docs = dict(orig, teachingForms=[legacy, f])
        self.assertEqual(self.write(rev, docs), 200)
        next_rev, stored = self.read()
        self.assertEqual(stored, docs)
        self.assertEqual(self.write(next_rev, dict(orig, teachingForms=[])), 200)
