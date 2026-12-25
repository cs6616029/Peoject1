"""Validation for dated, teacher-entered assessment snapshots."""
from datetime import date
from uuid import UUID
from fastapi import HTTPException


def check(condition):
    if not condition:
        raise HTTPException(422, 'กรุณาตรวจสอบข้อมูลและลายเซ็นในแบบประเมิน')


def text(value, limit, required=False):
    check(isinstance(value, str) and len(value) <= limit and (not required or value.strip()))


def day(value):
    text(value, 10, True)
    try:
        check(date.fromisoformat(value).isoformat() == value)
    except ValueError:
        check(False)


def array(value, count):
    check(isinstance(value, list) and len(value) == count)
    return value


def signature(s, required):
    check(isinstance(s, dict) and set(s) == {'name', 'role', 'date', 'ink'})
    ink = s['ink']
    check(isinstance(ink, list) and len(ink) <= 100)
    text(s['name'], 90)
    text(s['role'], 70)
    if required or s['name'].strip() or ink or s['date'] != '':
        text(s['name'], 90, True)
        day(s['date'])
    for stroke in ink:
        check(isinstance(stroke, list) and 1 <= len(stroke) <= 1500)
        for point in stroke:
            x, y = array(point, 2)
            check(type(x) is int and 0 <= x <= 600 and type(y) is int and 0 <= y <= 148)


def marks(row, n):
    for mark in array(row.get('marks'), n):
        check(type(mark) is int and 0 <= mark <= 3)


def attendance(row):
    check(row['status'] in ('ร่วมกิจกรรม', 'ป่วย', 'ลา', 'ขาด'))
    check(row['status'] == 'ร่วมกิจกรรม' or not any(row['marks']))


def student(row, n):
    check(isinstance(row, dict) and type(row.get('kid')) is int and row['kid'] > 0)
    text(row.get('name'), 300, True)
    marks(row, n)


FIELDS = {'id', 'type', 'topic', 'date', 'week', 'unit', 'signs'}
DETAIL = {
    'summary': {'results', 'issue', 'plan', 'comment'},
    'person': {'kid', 'name', 'age', 'marks', 'notes', 'extra'},
    'group': {'rows'},
}


# V2 keeps existing signed documents in their original format. The survey
# now describes a room, and the six skills describe exactly one child.
V2_DETAIL = {
    'summary': {'version', 'results', 'issue', 'plan'},
    'group': {'version', 'age', 'marks', 'notes', 'extra'},
    'person': {'version', 'kid', 'name', 'status', 'marks', 'extra'},
}


V3_DETAIL = {'person': {'version', 'rows'}}
SCHEMAS = {1: DETAIL, 2: V2_DETAIL, 3: V3_DETAIL}


def validate_forms(records):
    check(isinstance(records, list))
    seen = set()
    for f in records:
        check(isinstance(f, dict) and isinstance(f.get('type'), str))
        kind = f['type']
        version = f.get('version', 1)
        check(type(version) is int and version in SCHEMAS)
        schema = SCHEMAS[version]
        check(kind in schema and set(f) == FIELDS | schema[kind])
        text(f['id'], 36, True)
        try:
            check(str(UUID(f['id'])) == f['id'] and f['id'] not in seen)
        except ValueError:
            check(False)
        seen.add(f['id'])
        day(f['date'])
        text(f['week'], 12, True)
        text(f['unit'], 90)
        text(f['topic'], 120, True)
        signer_count = (2 if version == 2 else 3) if kind == 'summary' else 1
        for i, s in enumerate(array(f['signs'], signer_count)):
            signature(s, i == 0)
        if kind == 'summary':
            for entry in array(f['results'], 6) + [f['issue'], f['plan']]:
                text(entry, 1200)
            if version == 1:  # Read earlier signed records without adding digital approval to new ones.
                text(f['comment'], 1000)
        elif version == 2 and kind == 'person':
            student(f, 6)
            attendance(f)
            text(f['extra'], 800)
        elif (version, kind) in ((1, 'person'), (2, 'group')):
            if version == 2:
                marks(f, 41)
            else:
                student(f, 41)
            text(f['age'], 16, True)
            for note in array(f['notes'], 41):
                text(note, 90)
            text(f['extra'], 800)
        else:
            check(isinstance(f['rows'], list) and f['rows'])
            ids = set()
            for row in f['rows']:
                student(row, 6)
                check(set(row) == {'kid', 'name', 'marks', 'status'} and row['kid'] not in ids)
                ids.add(row['kid'])
                attendance(row)

