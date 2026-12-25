import hashlib, hmac, secrets
from datetime import datetime, timezone
from sqlalchemy import Table, Column, String, Integer, select, insert, update
from sqlalchemy.exc import IntegrityError
from fastapi import Request, HTTPException
from fastapi.responses import FileResponse
from pathlib import Path

NAMES = tuple(f'teacher{i:02}' for i in range(1,5))
LABELS = dict(children='ทะเบียนเด็ก',attendanceLogs='ประวัติเข้าเรียนและรับกลับ',health='คัดกรองสุขภาพ',
    meals='อาหาร',mealReports='รายงานอาหาร',stock='สต็อก',expenses='ค่าใช้จ่าย',budget='งบประมาณ',
    weekPlans='แผนรายสัปดาห์',stories='นิทาน',activities='กิจกรรม',artActivities='กิจกรรมศิลปะ',
    questions='คำถาม',quizSets='ชุดคำถาม',sessions='ผลเกม',assessments='การประเมิน',
    observations='การสังเกต',observationHistory='ประวัติสังเกต',teachingForms='แบบบันทึกการสอน',
    artworks='ภาพวาด',classArt='ผลงานกลุ่ม',morningDate='วันเช็กชื่อ',classTheme='ธีมห้องเรียน')
ACTIONS={'/api/cartoon-video':'สร้างวิดีโอ','/api/assistant':'ผู้ช่วยครู','/api/art':'สร้างภาพ','/api/report-advice':'คำแนะนำรายงาน',
    '/api/learning':'สร้างสื่อการเรียน','/api/cartoon/image':'สร้างการ์ตูน','/api/quiz/scan':'สแกนคำตอบ',
    '/api/quiz/create':'สร้างคำถาม','/api/quiz/advice':'คำแนะนำเกม','/api/reports/summary':'ดูรายงานสรุป'}

def digest(p,salt):
    return hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(salt),600000).hex()

class Staff:
    def __init__(self,engine,meta,owner):
        self.engine,self.owner=engine,owner
        if owner in NAMES: raise RuntimeError('Reserved staff username')
        self.users=Table('ls_staff',meta,Column('username',String(32),primary_key=True),
            Column('salt',String(32),nullable=False),Column('digest',String(64),nullable=False))
        self.log=Table('ls_audit',meta,Column('id',Integer,primary_key=True,autoincrement=True),
            Column('stamp',String(40),nullable=False),Column('actor',String(128),nullable=False),
            Column('action',String(255),nullable=False),Column('revision',Integer))
        meta.create_all(engine)

    def verify(self,u,p):
        if u not in NAMES:return None
        with self.engine.connect() as c:
            row=c.execute(select(self.users).where(self.users.c.username==u)).first()
        if row and hmac.compare_digest(row.digest,digest(p,row.salt)):return row.salt

    def valid(self,r):
        u=r.session.get('user')
        if u not in NAMES:return False
        with self.engine.connect() as c:
            salt=c.scalar(select(self.users.c.salt).where(self.users.c.username==u))
        return bool(salt and salt==r.session.get('staff_version'))

    def manager(self,r):
        return r.session.get('user') in (self.owner,'admin')

    def record(self,r,action,c=None,revision=None):
        if c is None:
            with self.engine.begin() as tx:self.record(r,action,tx,revision)
            return
        c.execute(insert(self.log).values(actor=r.session['user'],action=action,revision=revision,
            stamp=datetime.now(timezone.utc).isoformat()))

    def changes(self,r,old,new):
        def write(c,rev):
            if r.url.path=='/api/demo/reset':
                self.record(r,'คืนค่าข้อมูลตัวอย่าง',c,rev)
                return
            count=0
            for group,items in new.items():
                before=old.get(group,{})
                for k in sorted(set(items)|set(before)):
                    a,b=before.get(k),items.get(k)
                    if a==b:continue
                    label=LABELS.get(k,'การตั้งค่า / '+group)
                    detail='แก้ไข'
                    if isinstance(a,list) and isinstance(b,list):
                        delta=len(b)-len(a)
                        if delta:detail=('เพิ่ม ' if delta>0 else 'ลบ ')+str(abs(delta))+' รายการ'
                        if k=='attendanceLogs' and delta>0 and b[:len(a)]==a:
                            states=[x.get('status') for x in b[len(a):] if isinstance(x,dict)]
                            counts=[f'{s} {states.count(s)}' for s in ('มาเรียน','กลับบ้าน','ลาป่วย','ลากิจ','ขาดเรียน','ยังไม่เช็กชื่อ') if s in states]
                            if counts:detail=' / '.join(counts)
                        if k=='children':
                            prev={x['id']:x for x in a}
                            current={x['id']:x for x in b}
                            edits=sum(prev[i]!=current[i] for i in prev.keys() & current.keys())
                            detail=f'เพิ่ม {len(current.keys()-prev.keys())} แก้ไข {edits} ลบ {len(prev.keys()-current.keys())}'
                    self.record(r,label+' · '+detail,c,rev)
                    count+=1
            if not count:self.record(r,'บันทึกโดยไม่มีการเปลี่ยนแปลง',c,rev)
        return write

    def routes(self,app,auth):
        @app.get('/staff')
        def page(r:Request):
            auth(r)
            return FileResponse(Path(__file__).with_name('staff.html'))

        @app.get('/api/staff/history')
        def history(r:Request,actor:str='',before:int=0):
            auth(r)
            me=r.session['user']
            manager=self.manager(r)
            q=select(self.log)
            if not manager or actor:q=q.where(self.log.c.actor== (actor if manager else me))
            if before:q=q.where(self.log.c.id<before)
            with self.engine.connect() as c:
                names=list(c.execute(select(self.users.c.username).order_by(self.users.c.username)).scalars()) if manager else []
                rows=[dict(x) for x in c.execute(q.order_by(self.log.c.id.desc()).limit(51)).mappings()]
            return dict(me=me,manager=manager,names=names,rows=rows[:50],more=len(rows)>50)

        @app.post('/api/staff/issue')
        def issue(r:Request,username:str=''):
            auth(r)
            if not self.manager(r):raise HTTPException(403)
            if username and username not in NAMES:raise HTTPException(422)
            passwords={}
            try:
                with self.engine.begin() as c:
                    existing=set(c.execute(select(self.users.c.username)).scalars())
                    if username and username not in existing:raise HTTPException(404)
                    for u in ([username] if username else NAMES):
                        if not username and u in existing:continue
                        p=secrets.token_urlsafe(18)
                        salt=secrets.token_hex(16)
                        q=update(self.users).where(self.users.c.username==u) if username else insert(self.users).values(username=u)
                        c.execute(q.values(salt=salt,digest=digest(p,salt)))
                        passwords[u]=p
                        self.record(r,('เปลี่ยนรหัส ' if username else 'สร้างบัญชี ')+u,c)
            except IntegrityError:raise HTTPException(409,'โหลดใหม่เพื่อตรวจสอบบัญชี')
            return passwords
