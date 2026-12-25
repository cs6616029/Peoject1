
"""Module storage with an atomic shared revision and migration from V6.5."""
import json
from sqlalchemy import Table, Column, Integer, Text, String, select, update, insert, delete
from sqlalchemy.dialects.mysql import LONGTEXT
from fastapi import HTTPException

# Keys outside db are prefixed by @. Each section has its own stored record.
GROUPS={
    'students':('children',),
    'attendance':('attendanceLogs','@morningDate'),
    'health':('health',),
    'meals':('meals','mealReports','stock'),
    'budget':('budget','expenses','budgetCategories','budgetYear'),
    'lessons':('weekPlans','stories','activities','artActivities'),
    'games':('questions','quizSets','sessions'),
    'learning':('assessments','observations','observationHistory','history','teachingForms'),
    'art':('@artworks','@classArt','@classTheme','@qrSerial'),
}
DEFAULTS={'artActivities':[],'weekPlans':[],'stories':[],'quizSets':[],'observationHistory':[],'budgetCategories':['วัสดุงานบ้านงานครัว','วัสดุสำนักงาน','วัสดุการศึกษา','วัสดุคอมพิวเตอร์','ของเล่นและอุปกรณ์','อาหารกลางวัน','กิจกรรมพัฒนาผู้เรียน','อื่น ๆ']}
def dump(x):
    return json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(',',':'))
def split(data):
    db=data['db']
    groups={}
    for group,keys in GROUPS.items():
        g={}
        for key in keys:
            src=data if key.startswith('@') else db
            k=key.lstrip('@')
            if k in src:g[k]=src[k]
            elif k in DEFAULTS:g[k]=DEFAULTS[k]
        groups[group]=g
    # preserve future/legacy fields even when the UI does not know them.
    known_db={k for keys in GROUPS.values() for k in keys if not k.startswith('@')}
    known_top={k[1:] for keys in GROUPS.values() for k in keys if k.startswith('@')}
    groups['other']={'db':{k:v for k,v in db.items() if k not in known_db},'top':{k:v for k,v in data.items() if k!='db' and k not in known_top}}
    return groups
def join(groups):
    other=groups.get('other',{})
    data={**other.get('top',{}),'db':dict(other.get('db',{}))}
    for group,keys in GROUPS.items():
        for key in keys:
            k=key.lstrip('@')
            if k in groups.get(group,{}):
                (data if key.startswith('@') else data['db'])[k]=groups[group][k]
    return data

class ModuleStore:
    def __init__(self,engine,meta,state,initial):
        self.engine,self.state=engine,state
        long=Text().with_variant(LONGTEXT(),'mysql')
        self.modules=Table('ls_modules',meta,Column('name',String(40),primary_key=True),Column('payload',long,nullable=False))
        self.students=Table('ls_students',meta,Column('id',Integer,primary_key=True,autoincrement=False),Column('name',String(160),nullable=False),Column('registration_code',String(40)),Column('payload',long,nullable=False))
        meta.create_all(engine)
        with engine.begin() as c:
            row=c.execute(select(state).where(state.c.id==1)).mappings().one_or_none()
            if row is None:
                c.execute(insert(state).values(id=1,revision=0,payload='{}'))
                self.write(c,split(initial))
            elif c.execute(select(self.modules.c.name).limit(1)).first() is None:
                self.write(c,split(json.loads(row['payload'])))
                # Legacy snapshot is no longer authoritative.
                c.execute(update(state).where(state.c.id==1).values(payload='{}'))
    def read(self):
        for _ in range(5):
            with self.engine.begin() as c:
                revision=c.execute(select(self.state.c.revision).where(self.state.c.id==1)).scalar_one()
                groups={r.name:json.loads(r.payload) for r in c.execute(select(self.modules))}
                groups['students']={'children':[json.loads(r.payload) for r in c.execute(select(self.students).order_by(self.students.c.id))]}
                end=c.execute(select(self.state.c.revision).where(self.state.c.id==1)).scalar_one()
                if revision==end:return revision,groups
        raise HTTPException(503,'Database busy; try again')
    def write(self,c,groups):
        for group,value in groups.items():
            if group=='students':
                # Child profiles are individual SQL rows. Update only changed rows.
                current={r.id:r.payload for r in c.execute(select(self.students.c.id,self.students.c.payload))}
                incoming={r['id']:r for r in value['children']}
                for id in current.keys()-incoming.keys():c.execute(delete(self.students).where(self.students.c.id==id))
                for id,child in incoming.items():
                    payload=dump(child)
                    values=dict(name=child.get('name','')[:160],registration_code=child.get('studentCode') or None,payload=payload)
                    if id not in current:c.execute(insert(self.students).values(id=id,**values))
                    elif current[id]!=payload:c.execute(update(self.students).where(self.students.c.id==id).values(**values))
            else:
                payload=dump(value)
                old=c.execute(select(self.modules.c.payload).where(self.modules.c.name==group)).scalar_one_or_none()
                if old is None:c.execute(insert(self.modules).values(name=group,payload=payload))
                elif old!=payload:c.execute(update(self.modules).where(self.modules.c.name==group).values(payload=payload))
    def commit(self,revision,groups,audit=None):
        with self.engine.begin() as c:
            changed=c.execute(update(self.state).where(self.state.c.id==1,self.state.c.revision==revision).values(revision=revision+1))
            if changed.rowcount!=1:raise HTTPException(409,'Another device has saved data. Export unsaved work before reloading.')
            self.write(c,groups)
            if audit:audit(c,revision+1)
        return revision+1
