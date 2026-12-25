"""Private teacher-uploaded video library. Files are never served from static/."""
import secrets, re, os, hashlib
from sqlalchemy import LargeBinary
from starlette.background import BackgroundTask
from pathlib import Path
from fastapi import HTTPException, Request
from fastapi.responses import FileResponse
from sqlalchemy import Table, Column, String, Integer, Text, select, insert, update, delete
from datetime import datetime, timezone

MAX_CLIP = 100 * 1024 * 1024

def install_clip_routes(app, engine, meta, root, auth, database_url, audit=None):
    # Keep files next to the SQLite database, so moving the project preserves clips.
    if engine.url.get_backend_name() == 'sqlite' and engine.url.database not in (None, '', ':memory:'):
        db_path=Path(engine.url.database).resolve()
        directory=db_path.parent / ('clips_' + db_path.stem)
    else:
        namespace=f'{engine.url.host}/{engine.url.database}'
        directory=Path(root) / ('clips_' + hashlib.sha256(namespace.encode()).hexdigest()[:16])
    directory.mkdir(parents=True, exist_ok=True)
    clips = Table('ls_video_clips', meta,
        Column('id', String(32), primary_key=True), Column('title', String(160), nullable=False),
        Column('category', String(80), nullable=False), Column('description', Text, nullable=False),
        Column('size', Integer, nullable=False), Column('created', String(40), nullable=False))
    persistent=os.getenv('CLIP_STORAGE')=='database'
    if persistent:
        chunks=Table('ls_video_chunks',meta,
            Column('clip',String(32),primary_key=True),
            Column('part',Integer,primary_key=True),
            Column('body',LargeBinary,nullable=False))
    meta.create_all(engine)
    def clean(title, category, description):
        if not all(isinstance(x,str) for x in (title,category,description)):
            raise HTTPException(422,'ข้อมูลคลิปไม่ถูกต้อง')
        title,category,description = title.strip(),category.strip(),description.strip()
        if not 1<=len(title)<=160 or not 1<=len(category)<=80 or len(description)>1000:
            raise HTTPException(422,'กรอกชื่อและหมวดหมู่ให้ครบ')
        return dict(title=title,category=category,description=description)
    def locate(id):
        if not re.fullmatch(r'[a-f0-9]{32}',id):raise HTTPException(404,'ไม่พบคลิป')
        return directory / (id+'.mp4')
    def row(id):
        locate(id)
        with engine.connect() as c:
            item=c.execute(select(clips).where(clips.c.id==id)).mappings().first()
        if item is None:raise HTTPException(404,'ไม่พบคลิป')
        return dict(item)
    @app.get('/api/clips')
    def list_clips(r:Request):
        auth(r)
        with engine.connect() as c:
            return {'clips':[dict(x) for x in c.execute(select(clips).order_by(clips.c.created.desc())).mappings()]}
    @app.post('/api/clips')
    async def upload_clip(r:Request,title:str,category:str,description:str=''):
        auth(r); values=clean(title,category,description)
        if r.headers.get('x-clip-confirmed')!='1':raise HTTPException(422,'กรุณายืนยันสิทธิ์และความเหมาะสมของคลิป')
        if r.headers.get('content-type','').split(';')[0] not in ('video/mp4','application/octet-stream'):
            raise HTTPException(415,'รองรับไฟล์ MP4 เท่านั้น')
        id=secrets.token_hex(16); path=locate(id); tmp=path.with_suffix('.part'); size=0
        try:
            with tmp.open('xb') as f:
                async for chunk in r.stream():
                    size+=len(chunk)
                    if size>MAX_CLIP:raise HTTPException(413,'ไฟล์ต้องไม่เกิน 100 MB')
                    f.write(chunk)
            with tmp.open('rb') as f: header=f.read(16)
            if size<24 or header[4:8]!=b'ftyp' or not 8<=int.from_bytes(header[:4],'big')<=size:
                raise HTTPException(415,'ไฟล์ไม่ใช่ MP4 ที่รองรับ')
            if not persistent:os.replace(tmp,path)
            try:
                with engine.begin() as c:
                    c.execute(insert(clips).values(id=id,**values,size=size,created=datetime.now(timezone.utc).isoformat()))
                    if audit:audit(r,'เพิ่มคลิป',c)
                    if persistent:
                        with tmp.open('rb') as f:
                            # Keep each part below MySQL's BLOB limit.
                            for part,body in enumerate(iter(lambda:f.read(60000),b'')):
                                c.execute(insert(chunks).values(clip=id,part=part,body=body))
            except Exception:
                path.unlink(missing_ok=True);raise
        finally:
            tmp.unlink(missing_ok=True)
        return row(id)
    @app.get('/api/clips/{id}/video')
    def play_clip(id:str,r:Request):
        auth(r);item=row(id);path=locate(id)
        if persistent:
            temp=directory/(secrets.token_hex(16)+'.tmp')
            try:
                with engine.connect() as c,temp.open('xb') as f:
                    query=select(chunks.c.body).where(chunks.c.clip==id).order_by(chunks.c.part)
                    for body in c.execution_options(stream_results=True).execute(query).scalars():
                        f.write(body)
                if temp.stat().st_size!=item['size']:
                    raise HTTPException(404,'ไม่พบไฟล์วิดีโอครบถ้วน')
                return FileResponse(temp,media_type='video/mp4',headers={'Cache-Control':'private, no-store'},
                                    background=BackgroundTask(temp.unlink,missing_ok=True))
            except Exception:
                temp.unlink(missing_ok=True)
                raise
        if not path.is_file():raise HTTPException(404,'ไม่พบไฟล์วิดีโอ')
        return FileResponse(path,media_type='video/mp4',headers={'Cache-Control':'private, no-store'})
    @app.put('/api/clips/{id}')
    async def edit_clip(id:str,r:Request):
        auth(r);row(id);b=await r.json()
        if not isinstance(b,dict):raise HTTPException(422,'ข้อมูลไม่ถูกต้อง')
        values=clean(b.get('title'),b.get('category'),b.get('description',''))
        with engine.begin() as c:
            if audit:audit(r,'แก้ไขคลิป',c)
            c.execute(update(clips).where(clips.c.id==id).values(**values))
        return row(id)
    @app.delete('/api/clips/{id}')
    def delete_clip(id:str,r:Request):
        auth(r);row(id)
        with engine.begin() as c:
            if audit:audit(r,'ลบคลิป',c)
            if persistent:c.execute(delete(chunks).where(chunks.c.clip==id))
            c.execute(delete(clips).where(clips.c.id==id))
        locate(id).unlink(missing_ok=True)
        return {'ok':True}
