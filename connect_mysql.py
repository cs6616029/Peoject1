import os,sys,secrets,getpass,sqlite3,re
from pathlib import Path
import pymysql
from dotenv import dotenv_values,set_key
from sqlalchemy import create_engine,MetaData,Text,Integer
from sqlalchemy.dialects.mysql import LONGTEXT
root=Path(__file__).resolve().parent
os.chdir(root)
def run():
    if dotenv_values('.env').get('DATABASE_URL') or os.getenv('DATABASE_URL'):
        raise RuntimeError('Existing database setting. Stopped.')
    src=create_engine('sqlite:///file:data/little_steps.db?mode=ro&uri=true')
    meta=MetaData()
    meta.reflect(src,only=['center_state','ls_modules','ls_students','ls_video_clips'])
    for t in meta.tables.values():
        if 'payload' in t.c:t.c.payload.type=LONGTEXT()
        if t.name=='ls_students':t.c.id.autoincrement=False
    if '--check' in sys.argv:
        from sqlalchemy.schema import CreateTable
        from sqlalchemy.dialects.mysql import dialect
        for t in meta.tables.values():print(CreateTable(t).compile(dialect=dialect()))
        return
    admin=input('MySQL admin username [root]: ').strip() or 'root'
    password=getpass.getpass('MySQL password (hidden): ')
    db=pymysql.connect(host='127.0.0.1',user=admin,password=password,autocommit=True,connect_timeout=5)
    del password
    name='little_steps'
    user='ls_app_'+secrets.token_hex(4)
    key='Aa9!'+secrets.token_hex(22)
    with db,db.cursor() as c:
        c.execute("SHOW DATABASES")
        if (name,) in c.fetchall():name='little_steps_v801_'+secrets.token_hex(3)
        c.execute(f'CREATE DATABASE `{name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci')
        c.execute("CREATE USER %s@'localhost' IDENTIFIED BY %s",(user,key))
        scope=name.replace('_',r'\_')
        c.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE, CREATE ON `{scope}`.* TO %s@'localhost'",(user,))
    url=f'mysql+pymysql://{user}:{key}@127.0.0.1:3306/{name}?charset=utf8mb4'
    dst=create_engine(url)
    meta.create_all(dst)
    with src.connect() as s,dst.begin() as d:
        s.exec_driver_sql('BEGIN')
        for t in meta.sorted_tables:
            rows=[dict(x) for x in s.execute(t.select()).mappings()]
            if rows:d.execute(t.insert(),rows)
            actual=[dict(x) for x in d.execute(t.select()).mappings()]
            order=lambda x:x[list(t.primary_key)[0].name]
            if sorted(rows,key=order)!=sorted(actual,key=order):raise RuntimeError('Verification failed')
            print(t.name,len(rows))
    os.environ['DATABASE_URL']=url
    import app
    app.store.read()
    set_key('.env','DATABASE_URL',url)
    print('Connected and verified:',name)
if __name__=='__main__':
    try:run()
    except Exception as e:
        print('Stopped:',type(e).__name__,getattr(e,'args',[None])[0] if e.args and isinstance(e.args[0],int) else '')
        sys.exit(1)
