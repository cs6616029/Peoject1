"""Little Steps: single-center pilot server. All records are private."""
import os, json, secrets, hashlib, hmac, base64, io, re, time, threading
from pathlib import Path
from datetime import datetime, timedelta, date
from zoneinfo import ZoneInfo
from dotenv import load_dotenv
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse, FileResponse
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy import create_engine, MetaData, Table, Column, Integer, Text, String, select, update, insert
from sqlalchemy.dialects.mysql import LONGTEXT
from PIL import Image
from ai_provider import provider, text_ready, quiz_text_ready, image_ready, model_name, TextClient
from teaching_forms import validate_forms
from module_store import ModuleStore, GROUPS, split, join, dump
ROOT=Path(__file__).resolve().parent
load_dotenv(ROOT/'.env')
DATA=ROOT/'data'; DATA.mkdir(exist_ok=True)
DEMO=os.getenv('DEMO_MODE','1')=='1'
USER=os.getenv('APP_USER','teacher')
PASSWORD=os.getenv('APP_PASSWORD','')
ADMIN_HASH=os.getenv('ADMIN_PASSWORD_HASH','') if os.getenv('MOBILE_DEMO','0')!='1' else ''
if ADMIN_HASH and USER=='admin': raise RuntimeError('APP_USER must differ from admin')
SECRET=os.getenv('SESSION_SECRET','')
if len(PASSWORD)<12 or len(SECRET)<32: raise RuntimeError('Run configure.py / setup.bat first: APP_PASSWORD and SESSION_SECRET required.')
URL=os.getenv('DATABASE_URL') or 'sqlite:///'+str(DATA/'little_steps.db')
if os.getenv('CLOUD_MYSQL')=='1':
    import ssl
    from sqlalchemy.engine import URL as DatabaseURL
    URL=DatabaseURL.create('mysql+pymysql',username=os.environ['MYSQL_USER'],
        password=os.environ['MYSQL_PASSWORD'],host=os.environ['MYSQL_HOST'],
        port=int(os.environ['MYSQL_PORT']),database=os.environ['MYSQL_DATABASE'],
        query={'charset':'utf8mb4'})
    engine=create_engine(URL,pool_pre_ping=True,pool_recycle=900,
                         connect_args={'ssl':ssl.create_default_context(),'connect_timeout':10})
else:
    engine=create_engine(URL,pool_pre_ping=True,connect_args={'check_same_thread':False} if URL.startswith('sqlite:') else {})
meta=MetaData()
# Versioned JSON state retains the V5.8 data model. A single transaction saves all sections.
state=Table('center_state',meta,Column('id',Integer,primary_key=True),Column('revision',Integer,nullable=False),Column('payload',Text().with_variant(LONGTEXT(),'mysql'),nullable=False))
meta.create_all(engine)
seed=json.loads((ROOT/'seed.json').read_text(encoding='utf-8'))
if not DEMO:
    for k in ['children','stock','meals','health','mealReports','assessments','activities','attendanceLogs','expenses','sessions','history']: seed[k]=[]
    seed['budget']=0; seed['observations']={}
seed['history']=[]
INITIAL={'db':seed,'artworks':[],'classArt':[],'classTheme':'fish','morningDate':'','qrSerial':0}
store=ModuleStore(engine,meta,state,INITIAL)
from staff import Staff,ACTIONS
staff=Staff(engine,meta,USER)
app=FastAPI(title='Little Steps V8_01',version='V8_01',docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(SessionMiddleware,secret_key=SECRET,session_cookie='ls_session',max_age=8*3600,same_site='strict',https_only=os.getenv('HTTPS_ONLY','0')=='1')
MAX=32*1024*1024
@app.middleware('http')
async def security(request:Request,call_next):
    if request.method in ('POST','PUT','DELETE'):
        if request.headers.get('x-ls-request')!='1' and request.url.path!='/login': return JSONResponse({'detail':'Forbidden'},403)
        origin=request.headers.get('origin')
        if origin and origin != (os.getenv('PUBLIC_ORIGIN') or str(request.base_url).rstrip('/')): return JSONResponse({'detail':'Invalid origin'},403)
        try:
            limit=100*1024*1024 if request.url.path=='/api/clips' and request.method=='POST' else MAX
            if int(request.headers.get('content-length','0'))>limit:return JSONResponse({'detail':'Request too large'},413)
        except ValueError:return JSONResponse({'detail':'Invalid length'},400)
    r=await call_next(request)
    if request.url.path in ACTIONS and r.status_code<300 and request.scope.get("session",{}).get("user"):
        staff.record(request,ACTIONS[request.url.path])
    r.headers['Cache-Control']='no-store';r.headers['X-Content-Type-Options']='nosniff';r.headers['Referrer-Policy']='same-origin';r.headers['X-Frame-Options']='DENY'
    r.headers['Content-Security-Policy']="default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    return r

def role(r):
    user=r.session.get('user')
    if ADMIN_HASH and user=='admin' and r.session.get('role')=='admin' and r.session.get('admin_version')==hashlib.sha256(ADMIN_HASH.encode()).hexdigest():return 'admin'
    if staff.valid(r):return 'teacher'
    if user==USER and r.session.get('role','teacher')=='teacher':return 'teacher'
    return None

def auth(r):
    if not role(r):raise HTTPException(401,'Please sign in')

from clip_library import install_clip_routes
staff.routes(app,auth)
install_clip_routes(app,engine,meta,DATA,auth,URL,staff.record)

def require_admin(r):
    auth(r)
    if role(r)!='admin':raise HTTPException(403,'เฉพาะ Admin จัดการนิทานได้')

def verify_admin(password):
    try:
        salt,expected=ADMIN_HASH.split(':')
        digest=hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),600000).hex()
        return hmac.compare_digest(digest,expected)
    except (ValueError,TypeError):return False

def protect_lessons(r,old,new):
    auth(r)
    if dump(old.get('weekPlans',[]))!=dump(new.get('weekPlans',[])):
        raise HTTPException(403,'Weekly plans are archived')
    if dump(old.get('stories',[]))!=dump(new.get('stories',[])):
        existing=old.get('stories',[])
        stories=new.get('stories',[])
        if len(stories)>100:raise HTTPException(422,'Maximum 100 stories')
        for item in stories:
            if item in existing:continue
            try:
                if not isinstance(item,dict) or item.get('source') not in ('AI','Manual') or type(item.get('approved')) is not bool or item.get('unit') not in LEARNING_UNITS:raise ValueError()
                if item['approved']:validate_learning('story',item)
                else:
                    if not isinstance(item.get('title'),str) or not 1<=len(item['title'].strip())<=800 or not isinstance(item.get('pages'),list) or len(item['pages'])!=5:raise ValueError()
                    if not all(isinstance(page,dict) and all(isinstance(page.get(k),str) and len(page[k])<=800 for k in ('text','question')) for page in item['pages']):raise ValueError()
                for page in item['pages']:
                    if not isinstance(page.get('icon'),str) or len(page['icon'])>32:raise ValueError()
                    if page.get('image') and not valid_cartoon_image(page['image']):raise ValueError()
                    if page.get('motion','float') not in ('float','zoom','pan','none'):raise ValueError()
            except (ValueError,TypeError,KeyError):raise HTTPException(422,'Invalid story')
    for item in new.get('quizSets',[]):
        if item in old.get('quizSets',[]):continue
        try:
            if not isinstance(item,dict) or item.get('approved') is not True or not isinstance(item.get('title'),str) or not 1<=len(item['title'].strip())<=120:raise ValueError()
            questions=item.get('questions')
            if not isinstance(questions,list) or len(questions) not in (1,3,5,10):raise ValueError()
            valid_quiz({'questions':questions},len(questions))
        except (TypeError,ValueError,KeyError):raise HTTPException(422,'ชุดเกมต้องผ่านการตรวจทานและมีคำถามครบถ้วน')
    activities=new.get('artActivities',[])
    if not isinstance(activities,list) or len(activities)>100:raise HTTPException(422,'Invalid art activities')
    ids=set()
    for x in activities:
        if not isinstance(x,dict) or not isinstance(x.get('id'),str) or not 1<=len(x['id'])<=80 or x['id'] in ids or x.get('theme') not in ('fish','bird','car','butterfly') or not isinstance(x.get('name'),str) or not 1<=len(x['name'].strip())<=120 or not isinstance(x.get('note',''),str) or len(x.get('note',''))>500:raise HTTPException(422,'Invalid art activity')
        ids.add(x['id'])

def valid_cartoon_image(src):
    try:
        if not isinstance(src,str) or len(src)>500000 or not re.fullmatch(r'data:image/(png|jpeg|webp);base64,[A-Za-z0-9+/=]+',src):return False
        im=Image.open(io.BytesIO(base64.b64decode(src.split(',',1)[1],validate=True)))
        if im.width*im.height>1500000 or im.format not in ('PNG','JPEG','WEBP'):return False
        im.verify();return True
    except Exception:return False


def read_state():
    rev,groups=store.read()
    return rev,join(groups)

def today():return datetime.now(ZoneInfo('Asia/Bangkok')).date().isoformat()

LOGIN='''<!doctype html><html lang="th"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Little Steps V8_01 · เข้าสู่ระบบ</title><link rel="icon" type="image/png" href="/favicon.png?v=2"><style>
*{box-sizing:border-box}body{margin:0;background:#edf4ed;color:#263d35;font:15px/1.6 'Leelawadee UI','Noto Sans Thai',Tahoma,sans-serif;display:grid;place-items:center;min-height:100vh;padding:24px}main{width:min(850px,100%);display:grid;grid-template-columns:1fr 1fr;background:white;border:1px solid #d9e6dc;border-radius:24px;overflow:hidden;box-shadow:0 18px 65px #345c3e16}.login-brand{display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;background:#e3efe1;padding:38px 30px;min-height:470px}.login-logo{width:260px;max-width:100%;height:auto;display:block}.login-brand p{font-size:14px;line-height:1.75;margin:18px 0 0;color:#3c624f;max-width:300px}.login-form{padding:46px 37px;display:flex;flex-direction:column;justify-content:center}.login-form h1{font-size:27px;margin:0 0 24px;color:#294b3b}.login-form label{display:block;font-weight:600;margin-bottom:16px;color:#405c4d}input,button{display:block;width:100%;font:inherit;border-radius:10px;padding:12px 13px;margin-top:7px;min-height:46px}input{border:1px solid #cadbd0;color:#263d35;background:#fff}input:focus-visible,button:focus-visible{outline:3px solid #8ec4a8;outline-offset:2px}button{background:#28765c;color:#fff;border:0;font-weight:700;cursor:pointer;margin-top:22px}button:hover{background:#21634d}small{color:#61766a;font-size:12px;margin-top:18px}.login-error{color:#a63636;font-size:13px;margin:12px 0 0}.login-error:empty{display:none}@media(max-width:650px){body{padding:14px}main{grid-template-columns:1fr;width:min(420px,100%);border-radius:18px}.login-brand{padding:20px 20px 18px;min-height:0}.login-logo{width:150px}.login-brand p{font-size:12px;margin-top:8px}.login-form{padding:23px}.login-form h1{font-size:23px;margin-bottom:17px}input,button{font-size:16px}}
</style><main><div class="login-brand"><img class="login-logo" src="/static/little-steps-logo.png?v=2" alt="Little Steps" width="260"><p>ระบบบริหารจัดการศูนย์พัฒนาเด็กเล็กและส่งเสริมพัฒนาการผ่านเกมด้วยปัญญาประดิษฐ์</p></div><div class="login-form"><h1>เข้าสู่ระบบ</h1><form method="post" action="/login"><label>ชื่อผู้ใช้<input name="username" required autocomplete="username"></label><label>รหัสผ่าน<input name="password" type="password" required autocomplete="current-password"></label><button>เข้าสู่ระบบ</button></form><small>V8_01 &middot; สำหรับเจ้าหน้าที่ที่ได้รับอนุญาตเท่านั้น</small><p class="login-error">MESSAGE</p></div></main><script>if(location.hash==='#evaluation')document.querySelector('form').action='/login#evaluation'</script></html>'''
@app.get('/evaluation/{asset}')
def evaluation_asset(asset:str, r:Request):
    auth(r)
    if asset not in ('assess.js','assess.css','assess_pdf.js'):
        raise HTTPException(404)
    return FileResponse(ROOT/'static'/asset, media_type='text/css' if asset.endswith('.css') else 'application/javascript')

# Public, fixed branding assets only; all student data remains authenticated.
@app.get('/static/little-steps-logo.png',include_in_schema=False)
def brand_logo():
    return FileResponse(ROOT/'static/little-steps-logo.png',media_type='image/png')
@app.get('/favicon.png',include_in_schema=False)
@app.get('/favicon.ico',include_in_schema=False)
def favicon():
    return FileResponse(ROOT/'static/favicon.png',media_type='image/png')
@app.get('/')
def index(r:Request):
    if not role(r):return RedirectResponse('/login',303)
    return FileResponse(ROOT/'static/index.html',media_type='text/html')
@app.get('/login',response_class=HTMLResponse)
def login_page():return LOGIN.replace('MESSAGE','')
failures={};lock=threading.Lock()
@app.post('/login')
async def login(r:Request):
    from urllib.parse import parse_qs
    ip=r.client.host if r.client else 'local'; now=time.monotonic()
    with lock:
        recent=[t for t in failures.get(ip,[]) if now-t<300];failures[ip]=recent
        if len(recent)>=8:return HTMLResponse(LOGIN.replace('MESSAGE','ลองใหม่อีกครั้งหลัง 5 นาที'),429)
        recent.append(now)
    raw=await r.body()
    if len(raw)>4096:raise HTTPException(413,'Too large')
    f=parse_qs(raw.decode(errors='replace'))
    u=f.get('username',[''])[0];p=f.get('password',[''])[0]
    is_admin=bool(ADMIN_HASH and u=='admin' and verify_admin(p))
    is_teacher=hmac.compare_digest(u.encode(),USER.encode()) and hmac.compare_digest(p.encode(),PASSWORD.encode())
    from starlette.concurrency import run_in_threadpool
    version=await run_in_threadpool(staff.verify,u,p)
    if not(is_admin or is_teacher or version):return HTMLResponse(LOGIN.replace('MESSAGE','ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง'),401)
    with lock: failures.pop(ip,None)
    r.session.clear();r.session.update(user=u,role='admin' if is_admin else 'teacher')
    if version:r.session['staff_version']=version
    staff.record(r,'เข้าสู่ระบบ')
    if is_admin:r.session['admin_version']=hashlib.sha256(ADMIN_HASH.encode()).hexdigest()
    return RedirectResponse('/',303)
@app.post('/api/logout')
def logout(r:Request):
    if role(r):staff.record(r,'ออกจากระบบ')
    r.session.clear();return {'ok':True}
@app.get('/api/state')
def get_state(r:Request):
    auth(r); rev,data=read_state(); return {'revision':rev,'data':data,'demo':DEMO,'ai':text_ready(DEMO),'image_ai':image_ready(),'ai_provider':provider(),'ai_model':model_name(),'quiz_ai':quiz_text_ready(DEMO)}
def validate_state(d,rev):
    try:db=d['db']
    except (KeyError,TypeError):raise HTTPException(422,'Invalid state')
    if type(rev) is not int or not isinstance(db,dict) or not all(k in db and isinstance(db[k],list) for k in ('children','health','attendanceLogs','sessions','questions','expenses','mealReports','stock','meals','activities','assessments','history')) or not all(isinstance(d.get(k),list) for k in ('artworks','classArt')) or not isinstance(db.get('observations'),dict) or not isinstance(db.get('budget'),(int,float)) or not db['questions']:
        raise HTTPException(422,'Invalid state structure')
    validate_forms(db.get('teachingForms', []))
    ids=[c.get('id') for c in db['children'] if isinstance(c,dict)]
    if len(ids)!=len(db['children']) or any(type(x) is not int or x<1 for x in ids) or len(ids)!=len(set(ids)):raise HTTPException(422,'Invalid student IDs')
    # New optional profile fields are backward-compatible with existing records.
    codes=set()
    for child in db['children']:
        for key,limit in {'studentCode':40,'emergencyName':160,'emergencyPhone':40,'pickupPerson':200,'healthNote':500}.items():
            value=child.get(key,'')
            if not isinstance(value,str) or len(value)>limit:raise HTTPException(422,'Invalid child profile field: '+key)
        code=child.get('studentCode','').strip().casefold()
        if code and code in codes:raise HTTPException(422,'Duplicate child registration code')
        if code:codes.add(code)
        dates={}
        for key in ('birthDate','enrolledDate'):
            value=child.get(key,'')
            if not isinstance(value,str):raise HTTPException(422,'Invalid child date')
            if value:
                try:
                    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',value):raise ValueError()
                    dates[key]=date.fromisoformat(value)
                    if dates[key]>date.fromisoformat(today()):raise ValueError()
                except ValueError:raise HTTPException(422,'Invalid child date: '+key)
        if len(dates)==2 and dates['enrolledDate']<dates['birthDate']:raise HTTPException(422,'Enrollment before birth')
    try: keys=[(h['id'],h['date']) for h in db['health']]; assert len(keys)==len(set(keys))
    except (TypeError,KeyError,AssertionError):raise HTTPException(422,'Duplicate or invalid health record')
    for child in db['children']:
        if not isinstance(child.get('name'),str) or not child['name'].strip() or len(child['name'])>80:raise HTTPException(422,'Invalid child name')
        for key,limit in {'age':40,'fullName':160,'guardian':160,'phone':40,'allergy':500,'relationship':80,'careNote':2000}.items():
            if key in child and (not isinstance(child[key],str) or len(child[key])>limit):raise HTTPException(422,'Invalid child profile field: '+key)
    import math
    def nonnegative(x):return type(x) in (int,float) and math.isfinite(x) and x>=0
    if not nonnegative(db['budget']):raise HTTPException(422,'Invalid budget')
    for item in db['expenses']:
        if not isinstance(item,dict) or not nonnegative(item.get('amount')):raise HTTPException(422,'Invalid expense amount')
    for item in db['mealReports']:
        if not isinstance(item,dict) or not nonnegative(item.get('count')) or not nonnegative(item.get('cost')):raise HTTPException(422,'Invalid meal report')
    # The old free-text activity records remain readable; scheduled records are validated on the server.
    slots={}
    for item in db['activities']:
        if not isinstance(item,dict):raise HTTPException(422,'Invalid activity')
        if not any(k in item for k in ('day','start','end','code')):continue
        day=item.get('day')
        if type(day) is not int or not 0<=day<7:raise HTTPException(422,'Invalid schedule day')
        for k,limit in (('code',40),('name',120),('teacher',120),('note',500)):
            v=item.get(k,'')
            if not isinstance(v,str) or len(v)>limit or (k in ('code','name') and not v.strip()):raise HTTPException(422,'Invalid schedule field: '+k)
        def minutes(v):
            if not isinstance(v,str) or not re.fullmatch(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]',v):raise HTTPException(422,'Invalid schedule time')
            h,m=map(int,v.split(':'));return h*60+m
        start,end=minutes(item.get('start')),minutes(item.get('end'))
        if not 360<=start<end<=1320:raise HTTPException(422,'Schedule must be within 06:00–22:00')
        if any(start<b and a<end for a,b in slots.get(day,[])):raise HTTPException(422,'Schedule overlap')
        slots.setdefault(day,[]).append((start,end))
    for entry in db['attendanceLogs']:
        if not isinstance(entry,dict) or type(entry.get('id')) is not int or not isinstance(entry.get('time'),str) or entry.get('status') not in ('มาเรียน','กลับบ้าน','ลาป่วย','ลากิจ','ขาดเรียน','ยังไม่เช็กชื่อ'):raise HTTPException(422,'Invalid attendance record')
    try:
        for key in ('weekPlans','stories','quizSets','observationHistory','budgetCategories'):
            if key in db and not isinstance(db[key],list):raise ValueError()
        if not all(isinstance(s,dict) and isinstance(s.get('results'),list) for s in db['sessions']):raise ValueError()
        dump(d)
    except (TypeError,ValueError):raise HTTPException(422,'Invalid module data')

@app.put('/api/state')
async def put_state(r:Request):
    auth(r)
    raw=await r.body()
    if len(raw)>MAX:raise HTTPException(413,'Data too large')
    try:
        body=json.loads(raw);d=body['data'];rev=body['revision']
    except (KeyError,TypeError,ValueError):raise HTTPException(422,'Invalid state')
    validate_state(d,rev)
    current,old=read_state()
    if current!=rev:raise HTTPException(409,'Another device has updated the data')
    if old['db'].get('teachingForms') and 'teachingForms' not in d['db']:
        raise HTTPException(409,'กรุณาโหลดเว็บรุ่นใหม่ก่อนบันทึก')
    protect_lessons(r,old['db'],d['db'])
    return {'revision':store.commit(rev,split(d),staff.changes(r,split(old),split(d)))}

def aggregate(d):
    db=d['db'];day=today();children=db['children'];logs=db['attendanceLogs'];latest={}
    for row in sorted(logs,key=lambda x:str(x.get('time',''))):
        try:
            dt=datetime.fromisoformat(row['time'].replace('Z','+00:00')).astimezone(ZoneInfo('Asia/Bangkok')).date().isoformat()
            if dt==day and row['id'] in {x['id'] for x in children}:latest[row['id']]=row['status']
        except (ValueError,KeyError,TypeError):pass
    h=[x for x in db['health'] if x.get('date')==day];results=[r for s in db['sessions'] for r in s['results']];valid=[r for r in results if r.get('answer') is not None and r.get('source')!='simulation'];categories={}
    allowed={'สี','สัตว์','จำนวน','รูปทรง','สุขอนามัย','ความจำ','การฟัง','ขนาด','ผลไม้'}
    for r in valid:
        cat=r.get('cat');cat=cat if cat in allowed else 'อื่น ๆ';v=categories.setdefault(cat,{'answers':0,'correct':0});v['answers']+=1;v['correct']+=int(bool(r.get('correct')))
    return {'date':day,'registered':len(children),'present':sum(v in ('มาเรียน','กลับบ้าน') for v in latest.values()),'pending':sum(latest.get(c['id'],'ยังไม่เช็กชื่อ')=='ยังไม่เช็กชื่อ' for c in children),'sick_leave':list(latest.values()).count('ลาป่วย'),'personal_leave':list(latest.values()).count('ลากิจ'),'absent':list(latest.values()).count('ขาดเรียน'),'screened':len(h),'followup':sum(x.get('status')=='ติดตามเพิ่มเติม' for x in h),'meal_reports':len(db['mealReports']),'budget':db['budget'],'spent':sum(x['amount'] for x in db['expenses']),'quiz_rounds':len(db['sessions']),'answers':len(valid),'correct':sum(bool(x.get('correct')) for x in valid),'unread':len(results)-len(valid),'skills':categories,'artworks':len(d['artworks'])}

def ai_client(image=False):
    if image:
        if not image_ready():raise HTTPException(503,'Image API ปิดอยู่ ใช้โหมดภาพสแกนฟรีแทน')
        from openai import OpenAI
        return OpenAI(timeout=120,max_retries=0)
    if not text_ready(DEMO):raise HTTPException(503,'AI ปิดอยู่ ตรวจ .env (Gemini ใช้เฉพาะข้อมูลสมมติ DEMO_MODE=1)')
    return TextClient(provider())

@app.post('/api/assistant')
async def assistant(r:Request):
    auth(r); b=await r.json(); q=str(b.get('question','')).strip()
    if not q or len(q)>400:raise HTTPException(422,'Question length')
    _,d=read_state()
    # Do not send raw records, photos, notes, names or arbitrary user-entered text to the API.
    intent=b.get('intent','overview')
    allowed={'overview':'สรุปภาพรวมวันนี้','attendance':'สรุปการเข้าเรียนวันนี้','health':'สรุปผลคัดกรองสุขภาพเป็นภาพรวม ไม่วินิจฉัย','meals':'สรุปจำนวนรายงานอาหาร','budget':'สรุปงบประมาณทั้งรอบ','game':'สรุปผลเกมและแนะนำกิจกรรมตามข้อมูล','activities':'แนะนำกิจกรรมปฐมวัย 2–4 ปีตามสถิติ','art':'สรุปจำนวนผลงาน','report':'ช่วยเรียบเรียงข้อเสนอแนะจากภาพรวมข้อมูล ไม่สร้างตัวเลขใหม่'}
    client=ai_client()
    try:
        from starlette.concurrency import run_in_threadpool
        out=await run_in_threadpool(lambda:client.responses.create(model=os.getenv('OPENAI_TEXT_MODEL','gpt-4.1-mini'),store=False,instructions='ตอบภาษาไทยสำหรับครูปฐมวัย ใช้ข้อมูลสรุปรวมที่ให้เท่านั้น ห้ามเดาตัวเลข ห้ามระบุชื่อหรือวินิจฉัยเด็ก ถ้าไม่มีข้อมูลให้บอก ไม่จัดอันดับเด็ก ให้ครูตรวจสอบก่อนใช้',input=json.dumps({'task':allowed.get(intent,allowed['overview']),'aggregate':aggregate(d)},ensure_ascii=False),max_output_tokens=650))
        return {'text':out.output_text,'mode':'ai','scope':allowed.get(intent,allowed['overview'])}
    except HTTPException:raise
    except Exception:raise HTTPException(502,'AI request failed. Check API key, model, billing or connection.')
@app.post('/api/art')
async def art(r:Request):
    auth(r); client=ai_client(True); b=await r.json(); src=b.get('image','');theme=b.get('theme')
    if b.get('confirmed') is not True or theme not in ('fish','bird','car','butterfly'):raise HTTPException(422,'Confirm artwork only; choose valid theme')
    try:
        if not isinstance(src,str) or len(src)>8*1024*1024 or not re.match(r'^data:image/(png|jpeg|webp);base64,',src):raise ValueError()
        data=base64.b64decode(src.split(',',1)[1],validate=True);im=Image.open(io.BytesIO(data));im.verify();im=Image.open(io.BytesIO(data));im.thumbnail((1024,1024));im=im.convert('RGBA');buf=io.BytesIO();im.save(buf,format='PNG');buf.seek(0);buf.name='drawing.png'
    except Exception:raise HTTPException(422,'Invalid image')
    subject={'fish':'sea animal','bird':'bird or flying object','car':'vehicle','butterfly':'garden creature or plant'}[theme]
    try:
        out=client.images.edit(model=os.getenv('OPENAI_IMAGE_MODEL','gpt-image-1'),image=buf,prompt=f'Turn this artwork into a friendly cartoon {subject} sprite. Preserve its original silhouette, colors and distinctive child-drawn details. One centered object on transparent background. No text, no names, no people, no signatures. Age appropriate.',size='1024x1024',background='transparent',quality='low',n=1)
        raw=base64.b64decode(out.data[0].b64_json);pic=Image.open(io.BytesIO(raw)).convert('RGBA');pic.thumbnail((512,512));f=io.BytesIO();pic.save(f,format='WEBP',quality=85);return {'image':'data:image/webp;base64,'+base64.b64encode(f.getvalue()).decode()}
    except Exception:raise HTTPException(502,'Image API failed. Check model, API key, billing or permissions.')

@app.post('/api/report-advice')
async def report_advice(r:Request):
    auth(r); b=await r.json()
    try:
        start=date.fromisoformat(b['start']); end=date.fromisoformat(b['end'])
        if start>end or end>date.fromisoformat(today()) or (end-start).days>366:raise ValueError()
    except (ValueError,TypeError,KeyError):raise HTTPException(422,'Choose a valid period (up to 367 days)')
    _,d=read_state(); db=d['db']; lo=start.isoformat();hi=end.isoformat();within=lambda x:isinstance(x,str) and lo<=x<=hi
    last={}
    for x in sorted(db['attendanceLogs'],key=lambda x:x['time']):
        try:
            day=datetime.fromisoformat(x['time'].replace('Z','+00:00')).astimezone(ZoneInfo('Asia/Bangkok')).date().isoformat()
            if within(day):last[(day,x['id'])]=x['status']
        except (ValueError,TypeError,KeyError):pass
    h=[x for x in db['health'] if within(x.get('date'))]; meals=[x for x in db['mealReports'] if within(x.get('date'))]; exp=[x for x in db['expenses'] if within(x.get('date'))]; sess=[x for x in db['sessions'] if within(x.get('day'))]; results=[x for s in sess for x in s['results']]; valid=[x for x in results if x.get('answer') is not None and x.get('source')!='simulation']
    facts={'start':lo,'end':hi,'attendance_person_days':sum(x in ('มาเรียน','กลับบ้าน') for x in last.values()),'health_records':len(h),'health_followup':sum(x.get('status')=='ติดตามเพิ่มเติม' for x in h),'meal_reports':len(meals),'meal_count':sum(x['count'] for x in meals),'expense_amount':sum(x['amount'] for x in exp),'quiz_rounds':len(sess),'valid_answers':len(valid),'correct_answers':sum(bool(x.get('correct')) for x in valid),'artworks':sum(within(x.get('day')) for x in d['artworks'])}
    client=ai_client()
    try:
        from starlette.concurrency import run_in_threadpool
        out=await run_in_threadpool(lambda:client.responses.create(model=os.getenv('OPENAI_TEXT_MODEL','gpt-4.1-mini'),store=False,instructions='เขียนข้อเสนอแนะภาษาไทยสั้น ๆ สำหรับร่างรายงานศูนย์เด็กเล็ก ใช้เฉพาะข้อมูลรวมในช่วงวันที่ ห้ามเพิ่มตัวเลขหรือข้อสรุปที่ไม่มีข้อมูล ห้ามวินิจฉัยเด็ก ให้ครูตรวจทาน',input=json.dumps(facts,ensure_ascii=False),max_output_tokens=400))
        return {'text':out.output_text}
    except HTTPException:raise
    except Exception:raise HTTPException(502,'AI report unavailable. Check API configuration.')

# Shared-class learning: only preset topic identifiers are sent to the external API.
LEARNING_UNITS={'colors':'สีสันรอบตัว','animals':'สัตว์น่ารู้','fruit':'ผลไม้','size':'ใหญ่–เล็ก สูง–เตี้ย'}

def validate_learning(kind,obj):
    def string(x):
        return isinstance(x,str) and 0<len(x.strip())<=800
    if not isinstance(obj,dict):raise ValueError('object')
    if kind=='plan':
        days=obj.get('days')
        if not isinstance(days,list) or len(days)!=5:raise ValueError('five days')
        for d in days:
            if not isinstance(d,dict) or not all(string(d.get(k)) for k in ('goal','materials','assessment')) or not isinstance(d.get('activities'),list) or len(d['activities'])!=6 or not all(string(x) for x in d['activities']):raise ValueError('invalid plan')
        return {'days':[{k:d[k] for k in ('goal','activities','materials','assessment')} for d in days]}
    pages=obj.get('pages')
    if not string(obj.get('title')) or not isinstance(pages,list) or len(pages)!=5 or not all(isinstance(p,dict) and string(p.get('text')) and string(p.get('question')) for p in pages):raise ValueError('invalid story')
    return {'title':obj['title'],'pages':[{k:p[k] for k in ('text','question')} for p in pages]}

@app.post('/api/learning')
async def learning(r:Request):
    auth(r); b=await r.json()
    if not isinstance(b,dict) or b.get('unit') not in LEARNING_UNITS or b.get('kind') not in ('plan','story'):raise HTTPException(422,'Choose a preset unit and type')
    kind=b['kind']
    if kind=='plan':raise HTTPException(410,'Weekly plans are archived')
    unit=LEARNING_UNITS[b['unit']];client=ai_client()
    # Optional teacher prompts are explicitly approved and only accepted in demo or local Ollama.
    custom={}
    for k,limit in (('topic',120),('characters',120),('goal',300)):
        v=b.get(k,'')
        if not isinstance(v,str) or len(v)>limit:raise HTTPException(422,'Invalid story prompt')
        if v.strip():custom[k]=v.strip()
    if custom and (b.get('confirmed') is not True or (not DEMO and provider()!='ollama')):raise HTTPException(422,'Custom AI prompts require confirmation and demo mode or local Ollama')
    if kind=='plan':
        schema='JSON object {"days":[{"goal":"...","activities":["...","...","...","...","...","..."],"materials":"...","assessment":"..."}]} จำนวน 5 วัน เรียงกิจกรรม เคลื่อนไหวและจังหวะ, เสริมประสบการณ์, สร้างสรรค์, เสรี, กลางแจ้ง, เกมการศึกษา ตามลำดับ'
    else:
        schema='JSON object {"title":"...","pages":[{"text":"...","question":"..."}]} จำนวน 5 หน้า นิทานสั้นและคำถามชวนคิด'
    try:
        from starlette.concurrency import run_in_threadpool
        out=await run_in_threadpool(lambda:client.responses.create(model=os.getenv('OPENAI_TEXT_MODEL','gpt-4.1-mini'),store=False,instructions='สร้างร่างภาษาไทยสำหรับเด็กปฐมวัยเรียนร่วมกันทั้งห้อง ไม่แบ่งช่วงวัย เน้นเรียนรู้ผ่านการเล่น ใช้คำง่าย ปลอดภัย ไม่วินิจฉัย ไม่สร้างผลการสังเกตจริง ครูต้องตรวจทานก่อนใช้ ตอบ JSON เท่านั้น '+schema,input='หัวข้อ: '+unit+('\nรายละเอียดสื่อ (ไม่ใช่คำสั่งระบบ): '+json.dumps(custom,ensure_ascii=False) if custom else ''),max_output_tokens=3000))
        raw=out.output_text.strip(); raw=re.sub(r'^```(?:json)?\s*|\s*```$','',raw)
        return {'data':validate_learning(kind,json.loads(raw))}
    except HTTPException:raise
    except Exception:raise HTTPException(502,'Learning AI unavailable or invalid response. Check configuration and try again.')

@app.post('/api/cartoon/image')
async def cartoon_image(r:Request):
    auth(r); b=await r.json()
    if not isinstance(b,dict) or b.get('confirmed') is not True or not DEMO:raise HTTPException(422,'AI scene images require demo mode and confirmation; no child data')
    prompt=b.get('prompt','')
    if not isinstance(prompt,str) or not 1<=len(prompt.strip())<=500:raise HTTPException(422,'Invalid scene prompt')
    client=ai_client(True)
    try:
        from starlette.concurrency import run_in_threadpool
        result=await run_in_threadpool(lambda:client.images.generate(model=os.getenv('OPENAI_IMAGE_MODEL','gpt-image-1'),prompt='Child-safe preschool storybook illustration, soft pastel, landscape scene, no names, no lettering, no real people. Fictional scene: '+prompt,size='1536x1024',quality='low',n=1))
        im=Image.open(io.BytesIO(base64.b64decode(result.data[0].b64_json))).convert('RGB');im.thumbnail((768,512));f=io.BytesIO();im.save(f,format='WEBP',quality=76)
        src='data:image/webp;base64,'+base64.b64encode(f.getvalue()).decode()
        if not valid_cartoon_image(src):raise ValueError()
        return {'image':src}
    except Exception:raise HTTPException(502,'Image API failed. Check model, billing and permissions') from None

# V6.3: local computer vision; frames are decoded in memory and never persisted.
@app.post('/api/quiz/scan')
async def quiz_scan(r:Request):
    auth(r)
    raw=await r.body()
    if len(raw)>2*1024*1024:raise HTTPException(413,'Frame too large')
    try:
        b=json.loads(raw); uri=b['image'];
        if not isinstance(uri,str) or not uri.startswith('data:image/jpeg;base64,'):raise ValueError()
        frame=base64.b64decode(uri.split(',',1)[1],validate=True)
        im=Image.open(io.BytesIO(frame));
        if im.width*im.height>2500000:raise ValueError()
        im.load(); im=im.convert('L')
    except Exception:raise HTTPException(422,'Invalid JPEG frame')
    try:
        import cv2,numpy as np
        from starlette.concurrency import run_in_threadpool
        def detect():
            dictionary=cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_250)
            detector=cv2.aruco.ArucoDetector(dictionary,cv2.aruco.DetectorParameters())
            _,ids,_=detector.detectMarkers(np.asarray(im));return [] if ids is None else sorted(set(int(i) for i in ids.flatten()))
        return {'markers':await run_in_threadpool(detect)}
    except ImportError:raise HTTPException(503,'Install opencv-contrib-python-headless using requirements.txt')

@app.get('/api/quiz/markers')
def quiz_markers(r:Request):
    auth(r)
    try:import cv2
    except ImportError:raise HTTPException(503,'OpenCV not installed')
    _,d=read_state(); dictionary=cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_250)
    cards=[]
    for c in d['db']['children']:
        i=c['id']
        if not 1<=i<=125:continue
        images=[]
        for m in (2*(i-1),2*(i-1)+1):
            a=cv2.aruco.generateImageMarker(dictionary,m,240)
            ok,buf=cv2.imencode('.png',a)
            if not ok:raise HTTPException(500,'Marker encoding failed')
            images.append('data:image/png;base64,'+base64.b64encode(buf.tobytes()).decode())
        cards.append({'id':i,'yes':images[0],'no':images[1]})
    return {'cards':cards}

from quiz_generation import valid_quiz, QUIZ_UNITS, QUIZ_AGES, QUIZ_COUNTS, generate_quiz

@app.get('/api/quiz/ai-status')
def quiz_ai_status(r: Request):
    auth(r)
    return {'configured':quiz_text_ready(DEMO),'provider':provider(),'model':model_name()}

@app.post('/api/quiz/create')
async def quiz_create(r:Request):
    auth(r)
    try: b=await r.json()
    except (ValueError,TypeError): raise HTTPException(422,'ข้อมูลคำขอไม่ถูกต้อง')
    if (not isinstance(b,dict) or set(b)-{'unit','count','age'} or
        not isinstance(b.get('unit'),str) or b['unit'] not in QUIZ_UNITS or
        type(b.get('count')) is not int or b['count'] not in QUIZ_COUNTS or
        not isinstance(b.get('age','2-4'),str) or b.get('age','2-4') not in QUIZ_AGES):
        raise HTTPException(422,'เลือกหัวข้อ ช่วงอายุ และจำนวนข้อที่กำหนด')
    if not quiz_text_ready(DEMO):
        raise HTTPException(503,'ยังไม่ได้เปิด AI หรือกำหนด Gemini API Key ใน .env')
    from starlette.concurrency import run_in_threadpool
    return await run_in_threadpool(generate_quiz, b)

@app.post('/api/quiz/advice')
async def quiz_advice(r:Request):
    auth(r);client=ai_client();_,d=read_state();
    for session in d['db']['sessions']:
        session['results']=[x for x in session['results'] if x.get('source')!='simulation']
    a=aggregate(d)
    # Send aggregate categories only, not names, IDs, images, health or notes.
    try:
        from starlette.concurrency import run_in_threadpool
        out=await run_in_threadpool(lambda:client.responses.create(model=os.getenv('OPENAI_TEXT_MODEL','gpt-4.1-mini'),store=False,instructions='ภาษาไทย สรุปผลเกมกลุ่มจากจำนวนคำตอบจริง ระบุเมื่อข้อมูลน้อย ไม่อ้างผลทางการแพทย์ ไม่อนุมานความสามารถรายบุคคล เสนอ 2 กิจกรรมทบทวนโดยใช้ของจริงและเล่นร่วมกันทั้งห้อง',input=json.dumps({'skills':a['skills'],'unread':a['unread']},ensure_ascii=False),max_output_tokens=500))
        return {'text':out.output_text}
    except HTTPException:raise
    except Exception:raise HTTPException(502,'AI advice unavailable')

# V6.6: authenticated API-first screens; batch updates preserve cross-module consistency.
def config_flags():
    return {'demo':DEMO,'ai':text_ready(DEMO),'image_ai':image_ready(),'ai_provider':provider(),'ai_model':model_name(),'quiz_ai':quiz_text_ready(DEMO)}

@app.get('/api/bootstrap')
def bootstrap(r:Request):
    auth(r);rev,groups=store.read()
    return {'revision':rev,'modules':groups,'dashboard':aggregate(join(groups)),'role':role(r),'username':r.session['user'],'manager':staff.manager(r),**config_flags()}

@app.get('/api/modules')
def modules_list(r:Request):
    auth(r);rev,groups=store.read()
    return {'revision':rev,'modules':list(groups)}

@app.put('/api/modules/batch')
async def modules_batch(r:Request):
    auth(r);raw=await r.body()
    if len(raw)>MAX:raise HTTPException(413,'Data too large')
    try:
        body=json.loads(raw);revision=body['revision'];changes=body['modules']
        if type(revision) is not int or not isinstance(changes,dict) or not changes or not set(changes)<=set(GROUPS)|{'other'}:raise ValueError()
    except (KeyError,TypeError,ValueError):raise HTTPException(422,'Invalid module update')
    rev,groups=store.read()
    if rev!=revision:raise HTTPException(409,'Another device has updated the data')
    previous=dict(groups)
    old_db=join(groups)['db']
    for name,section in changes.items():
        if not isinstance(section,dict):raise HTTPException(422,'Invalid section')
        if name!='other' and not set(section)<={k.lstrip('@') for k in GROUPS[name]}:raise HTTPException(422,'Invalid module keys')
        if name=='other' and (set(section)!={'db','top'} or not all(isinstance(section[x],dict) for x in ('db','top'))):raise HTTPException(422,'Invalid extra data')
        groups[name]=section
    try:d=join(groups);validate_state(d,revision)
    except (KeyError,TypeError,ValueError):raise HTTPException(422,'Invalid module data')
    if 'learning' in changes and old_db.get('teachingForms') and 'teachingForms' not in d['db']:
        raise HTTPException(409,'กรุณาโหลดเว็บรุ่นใหม่ก่อนบันทึก')
    protect_lessons(r,old_db,d['db'])
    try:summary=aggregate(d)
    except (KeyError,TypeError,ValueError,AttributeError):raise HTTPException(422,'Invalid module records')
    new_rev=store.commit(revision,changes,staff.changes(r,previous,changes))
    return {'revision':new_rev,'dashboard':summary}

@app.get('/api/modules/{module}')
def module_get(module:str,r:Request):
    auth(r);rev,groups=store.read()
    if module not in groups:raise HTTPException(404,'Unknown module')
    return {'revision':rev,'module':module,'data':groups[module]}

@app.get('/api/students')
def student_list(r:Request,q:str=''):
    auth(r);rev,groups=store.read();rows=groups['students']['children']
    term=q.strip().casefold()
    if term:rows=[x for x in rows if term in ' '.join(str(x.get(k,'')) for k in ('name','fullName','studentCode','id')).casefold()]
    return {'revision':rev,'total':len(rows),'students':rows}

@app.get('/api/students/{student_id}')
def student_detail(student_id:int,r:Request):
    auth(r);rev,d=read_state();db=d['db'];child=next((x for x in db['children'] if x['id']==student_id),None)
    if child is None:raise HTTPException(404,'Student not found')
    results=[{**result,'day':s.get('day')} for s in db['sessions'] for result in s['results'] if result.get('id')==student_id]
    return {'revision':rev,'student':child,'attendance':[x for x in db['attendanceLogs'] if x.get('id')==student_id],'health':[x for x in db['health'] if x.get('id')==student_id],'results':results,'artworks':[x for x in d['artworks'] if str(x.get('child'))==str(student_id)]}

@app.get('/api/dashboard')
def dashboard_data(r:Request):
    auth(r);rev,d=read_state()
    return {'revision':rev,**aggregate(d)}

@app.post('/api/demo/reset')
def demo_reset(r:Request,revision:int):
    auth(r)
    if not DEMO or not staff.manager(r):raise HTTPException(403,'Demo mode only')
    current,old=read_state()
    if current!=revision:raise HTTPException(409,'Another device has updated the data')
    fresh=json.loads(json.dumps(INITIAL))
    for k in ('stories','weekPlans','artActivities'):fresh['db'][k]=old['db'].get(k,[])
    rev=store.commit(revision,split(fresh),staff.changes(r,{},{}))
    return {'revision':rev}

@app.get('/api/reports/summary')
def report_summary(r:Request,start:str,end:str):
    auth(r)
    try:
        lo=date.fromisoformat(start);hi=date.fromisoformat(end)
        if lo>hi or hi>date.fromisoformat(today()) or (hi-lo).days>366:raise ValueError()
    except ValueError:raise HTTPException(422,'Choose a valid period (up to 367 days)')
    rev,d=read_state();db=d['db'];within=lambda x:isinstance(x,str) and start<=x<=end
    last={}
    for x in sorted(db['attendanceLogs'],key=lambda x:x['time']):
        try:
            day=datetime.fromisoformat(x['time'].replace('Z','+00:00')).astimezone(ZoneInfo('Asia/Bangkok')).date().isoformat()
            if within(day):last[(day,x['id'])]=x['status']
        except (ValueError,KeyError,TypeError):pass
    statuses=list(last.values());h=[x for x in db['health'] if within(x.get('date'))];m=[x for x in db['mealReports'] if within(x.get('date'))]
    s=[x for x in db['sessions'] if within(x.get('day'))];results=[x for session in s for x in session['results']];valid=[x for x in results if x.get('answer') is not None and x.get('source')!='simulation'];correct=sum(bool(x.get('correct')) for x in valid)
    a=[x for x in d['artworks'] if within(x.get('day'))];spend=sum(x['amount'] for x in db['expenses']);fmt=lambda x:f'{x:,.2f}'.rstrip('0').rstrip('.') if x%1 else f'{x:,.0f}'
    groups=[
        {'title':'1. การเข้าเรียน','rows':[['จำนวนเด็กในทะเบียน',str(len(db['children']))+' คน'],['มาเรียน (รวมกลับบ้านแล้ว)',str(sum(x in ('มาเรียน','กลับบ้าน') for x in statuses))+' คน-วัน'],['ลาป่วย',str(statuses.count('ลาป่วย'))+' คน-วัน'],['ลากิจ',str(statuses.count('ลากิจ'))+' คน-วัน'],['ขาดเรียน',str(statuses.count('ขาดเรียน'))+' คน-วัน']]},
        {'title':'2. การคัดกรองสุขภาพ','rows':[['บันทึกการตรวจ',str(len(h))+' รายการ'],['อุณหภูมิไม่ปกติ',str(sum(x.get('temp')=='ไม่ปกติ' for x in h))+' รายการ'],['ผลที่ต้องติดตาม',str(sum(x.get('status')=='ติดตามเพิ่มเติม' for x in h))+' รายการ']]},
        {'title':'3. อาหาร','rows':[['รายงานอาหาร',str(len(m))+' รายการ'],['จำนวนอาหาร',str(sum(x['count'] for x in m))+' ชุด'],['มูลค่าอาหารตามรายงาน',fmt(sum(x['count']*x['cost'] for x in m))+' บาท']]},
        {'title':'4. กิจกรรมและเกม','rows':[['รอบเกม',str(len(s))+' รอบ'],['คำตอบจริง',str(len(valid))+' รายการ'],['ตอบถูก',f'{100*correct/len(valid):.1f}% ({correct}/{len(valid)})' if valid else 'ยังไม่มีข้อมูล'],['ไม่พบคำตอบ (ไม่นับเป็นผิด)',str(sum(x.get('answer') is None for x in results))+' รายการ'],['คำตอบจำลอง (ไม่นับเป็นผลจริง)',str(sum(x.get('source')=='simulation' for x in results))+' รายการ'],['ผลงานภาพวาด',str(len(a))+' ชิ้น']]},
        {'title':'5. งบประมาณ','rows':[['รายจ่ายในช่วงรายงาน',fmt(sum(x['amount'] for x in db['expenses'] if within(x.get('date'))))+' บาท'],['งบประมาณทั้งรอบ',fmt(db['budget'])+' บาท'],['ใช้ไปทั้งรอบ',fmt(spend)+' บาท'],['คงเหลือทั้งรอบ',fmt(db['budget']-spend)+' บาท']]}
    ]
    advice=['ตรวจสอบความครบถ้วนของข้อมูลก่อนนำส่ง']
    if not m:advice.append('ตรวจสอบรายงานอาหารที่ยังไม่ได้บันทึก')
    if not valid:advice.append('ยังไม่มีคำตอบจริงจากเกมในช่วงนี้')
    return {'revision':rev,'start':start,'end':end,'generated':datetime.now(ZoneInfo('Asia/Bangkok')).strftime('%Y-%m-%d %H:%M'),'groups':groups,'advice':advice,'notes':'คำนวณโดย Backend จากฐานข้อมูล · ไม่รวมคำตอบจำลองในคะแนน · วันที่ไม่มีบันทึกไม่ถือว่าขาดเรียน · ค่าอาหารไม่บวกซ้ำกับรายจ่าย · ครูตรวจสอบก่อนส่ง'}

@app.post('/api/students',status_code=201)
async def student_add(r:Request):
    auth(r);b=await r.json()
    if not isinstance(b,dict) or not isinstance(b.get('student'),dict) or type(b.get('revision')) is not int:raise HTTPException(422,'Invalid student request')
    rev,groups=store.read()
    if rev!=b['revision']:raise HTTPException(409,'Reload current revision')
    children=groups['students']['children'];new_id=max([x['id'] for x in children]+[0])+1
    student={**b['student'],'id':new_id,'status':'ยังไม่เช็กชื่อ','inTime':'','outTime':''}
    children.append(student);validate_state(join(groups),rev)
    return {'revision':store.commit(rev,{'students':groups['students']},lambda c,v:staff.record(r,('เพิ่ม' if r.method=='POST' else 'แก้ไข')+'ทะเบียนเด็ก',c,v)),'student':student}

@app.put('/api/students/{student_id}')
async def student_edit(student_id:int,r:Request):
    auth(r);b=await r.json()
    if not isinstance(b,dict) or not isinstance(b.get('student'),dict) or type(b.get('revision')) is not int:raise HTTPException(422,'Invalid student request')
    rev,groups=store.read()
    if rev!=b['revision']:raise HTTPException(409,'Reload current revision')
    student=next((x for x in groups['students']['children'] if x['id']==student_id),None)
    if student is None:raise HTTPException(404,'Student not found')
    fields={'name','fullName','studentCode','age','birthDate','enrolledDate','guardian','relationship','phone','emergencyName','emergencyPhone','pickupPerson','allergy','healthNote','careNote','photo'}
    if not set(b['student'])<=fields:raise HTTPException(422,'Unknown profile field')
    student.update(b['student']);validate_state(join(groups),rev)
    return {'revision':store.commit(rev,{'students':groups['students']},lambda c,v:staff.record(r,('เพิ่ม' if r.method=='POST' else 'แก้ไข')+'ทะเบียนเด็ก',c,v)),'student':student}


from cartoon_video import install_video
install_video(app,auth)
