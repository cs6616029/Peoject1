"""Configure Gemini credentials locally, without putting the key in website code."""
from pathlib import Path
import getpass
import re
import os
import tempfile

ROOT = Path(__file__).resolve().parent
ENV = ROOT / '.env'

def normalize_key(raw):
    value=raw.strip().strip('\ufeff\u200b').strip()
    value=re.sub(r'^(?:export\s+|set\s+)?(?:GEMINI_API_KEY|GOOGLE_API_KEY)\s*=\s*','',value,flags=re.I)
    if len(value)>=2 and value[0]==value[-1] and value[0] in ('"',"'","`"):
        value=value[1:-1].strip()
    return value

def validate(key, model):
    if not key:
        raise ValueError('ยังไม่ได้วาง API Key ลองคัดลอกและวางใหม่')
    if '://' in key or key.startswith('www.'):
        raise ValueError('ดูเหมือนเป็นลิงก์ กรุณาคัดลอกค่าคีย์จาก Google AI Studio')
    if '...' in key or '…' in key or '*' in key or len(key)<16:
        raise ValueError('คีย์อาจไม่ครบ ใช้ปุ่ม Copy API key เพื่อคัดลอกค่าทั้งหมด')
    if not re.fullmatch(r'[a-zA-Z0-9_./+=:-]{16,1024}', key):
        raise ValueError('พบช่องว่างหรืออักขระที่ใช้ไม่ได้ กรุณาวางคีย์เดียว')
    if not re.fullmatch(r'gemini-[A-Za-z0-9_.-]{1,100}',model):
        raise ValueError('ตรวจชื่อโมเดล GEMINI_TEXT_MODEL ใน .env')

def prompt_key(old,model):
    if os.name=='nt':
        try:
            import tkinter as tk
            from tkinter import ttk
            root=tk.Tk()
        except (ImportError,RuntimeError):
            pass
        except Exception as exc:
            if not isinstance(exc,tk.TclError):raise
        else:
            result=[]
            root.title('Little Steps | Gemini API')
            panel=ttk.Frame(root,padding=22);panel.pack(fill='both',expand=True)
            ttk.Label(panel,text='เชื่อมต่อ Gemini API',font=('Leelawadee UI',15,'bold')).pack(anchor='w')
            ttk.Label(panel,text='วาง API Key ด้วย Ctrl+V หรือกดปุ่มวางคีย์').pack(anchor='w',pady=(12,5))
            row=ttk.Frame(panel);row.pack(fill='x')
            val=tk.StringVar()
            entry=ttk.Entry(row,textvariable=val,show='*',width=40)
            entry.pack(side='left',fill='x',expand=True);entry.focus_set()
            msg=tk.StringVar()
            def paste():
                try:val.set(root.clipboard_get())
                except tk.TclError:msg.set('ไม่พบข้อความในคลิปบอร์ด')
            def changed(*args):
                n=len(normalize_key(val.get()))
                msg.set(f'รับคีย์แล้ว {n} ตัวอักษร' if n else ('เว้นว่างเพื่อใช้คีย์เดิม' if old else 'ยังไม่ได้วางคีย์'))
            def accept(*args):
                key=normalize_key(val.get()) if val.get().strip() else old
                try:validate(key,model)
                except ValueError as e:msg.set(str(e));return
                result.append(key);root.destroy()
            val.trace_add('write',changed);changed()
            ttk.Button(row,text='วางคีย์',command=paste).pack(side='right',padx=(8,0))
            ttk.Label(panel,textvariable=msg,wraplength=420,foreground='#885310').pack(anchor='w',pady=8)
            ttk.Label(panel,text='ทดสอบสร้างคำถาม 1 ข้อ อาจใช้โควตาหรือมีค่าบริการตามบัญชี').pack(anchor='w')
            ttk.Button(panel,text='ทดสอบและบันทึก',command=accept).pack(anchor='e',pady=(14,0))
            root.bind('<Return>',accept);root.mainloop()
            return result[0] if result else None
    while True:
        raw=getpass.getpass('Paste key (hidden, Ctrl+Shift+V or right-click)'+(' / Enter = saved key' if old else '')+' / q = cancel: ')
        if raw.strip()=='q':return None
        key=normalize_key(raw) if raw.strip() else old
        try:validate(key,model)
        except ValueError as e:print(e);continue
        print('รับคีย์แล้ว',len(key),'ตัวอักษร')
        return key

def update_settings(path, key, model):
    validate(key,model)
    values={'ALLOW_AI':'1','AI_PROVIDER':'gemini','GEMINI_API_KEY':key,'GEMINI_TEXT_MODEL':model}
    lines=path.read_text(encoding='utf-8-sig').splitlines()
    pattern=re.compile(r'^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=')
    seen=set(); output=[]
    for line in lines:
        found=pattern.match(line)
        if found and found.group(1) in values:
            name=found.group(1)
            if name not in seen:output.append(f'{name}={values[name]}');seen.add(name)
        else:output.append(line)
    output.extend(f'{name}={value}' for name,value in values.items() if name not in seen)
    fd,name=tempfile.mkstemp(prefix='.env.',dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8',newline='\n') as f:f.write('\n'.join(output)+'\n')
        os.chmod(name,0o600)
        os.replace(name,path)
    finally:
        if os.path.exists(name):os.unlink(name)

def verify_and_save(path,key,model):
    from quiz_generation import generate_quiz
    validate(key,model)
    settings=dict(GEMINI_API_KEY=key,GEMINI_TEXT_MODEL=model,AI_PROVIDER='gemini',ALLOW_AI='1')
    previous={k:os.environ.get(k) for k in settings}
    try:
        os.environ.update(settings)
        result=generate_quiz({'unit':'fruit','count':1,'age':'2-4'})
        update_settings(path,key,model)
        return result['questions'][0]
    finally:
        for k,v in previous.items():
            if v is None:os.environ.pop(k,None)
            else:os.environ[k]=v

def main():
    import sys
    from dotenv import dotenv_values
    from fastapi import HTTPException
    if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(errors='replace')
    if not ENV.is_file():
        print('Run setup.bat first.'); return 1
    cfg=dotenv_values(ENV)
    old=cfg.get('GEMINI_API_KEY') or ''
    default=cfg.get('GEMINI_TEXT_MODEL') or 'gemini-3.1-flash-lite'
    print('Google AI Studio  https://aistudio.google.com/apikey')
    print('ระบบจะทดลองสร้างคำถามผลไม้ 1 ข้อ อาจใช้โควตาหรือมีค่าใช้จ่ายตามบัญชี Google')
    model=default
    if not re.fullmatch(r'gemini-[A-Za-z0-9_.-]{1,100}',model):
        print('Invalid GEMINI_TEXT_MODEL in .env');return 1
    key=prompt_key(old,model)
    if key is None:
        print('Cancelled. Settings unchanged.');return 1
    try:
        print('Testing Gemini API ...')
        q=verify_and_save(ENV,key,model)
    except HTTPException as e:
        print('Gemini test failed:',e.detail,' / Settings unchanged.');return 1
    except (ValueError,OSError) as e:
        print('Settings unchanged.',str(e));return 1
    print('Gemini OK -',model)
    print(''.join(c for c in q['pic']+' '+q['q'] if c.isprintable()),'—','ใช่' if q['yes'] else 'ไม่ใช่')
    print('Saved to .env. Restart the server if already running.')
    return 0

if __name__=='__main__':raise SystemExit(main())
