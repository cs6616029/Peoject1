"""Text providers. Secrets remain on the backend; no paid-provider failover."""
import os, re
from types import SimpleNamespace
import httpx
from fastapi import HTTPException


def provider():
    return os.getenv('AI_PROVIDER', 'gemini').strip().lower()


def text_ready(demo):
    if os.getenv('ALLOW_AI','0') != '1': return False
    p=provider()
    if p=='gemini': return bool(demo and os.getenv('GEMINI_API_KEY','').strip())
    if p=='ollama': return True
    if p=='openai': return bool(os.getenv('OPENAI_API_KEY','').strip())
    return False


def quiz_text_ready(demo):
    """Only fixed lesson categories/age/count leave the server, even in real mode."""
    if provider() == 'gemini':
        return os.getenv('ALLOW_AI', '0') == '1' and bool(os.getenv('GEMINI_API_KEY', '').strip())
    return text_ready(demo)


def image_ready():
    return provider()=='openai' and os.getenv('ALLOW_AI','0')=='1' and os.getenv('ALLOW_IMAGE_AI','0')=='1' and bool(os.getenv('OPENAI_API_KEY','').strip())


def model_name():
    return {'gemini':os.getenv('GEMINI_TEXT_MODEL','gemini-3.1-flash-lite'),'ollama':os.getenv('OLLAMA_MODEL','qwen2.5:3b'),'openai':os.getenv('OPENAI_TEXT_MODEL','gpt-4.1-mini')}.get(provider(),'')


class TextClient:
    """Keep the application's existing responses.create interface."""
    def __init__(self, p):
        self.p=p
        self.responses=self

    def create(self, *, instructions, input, max_output_tokens, **unused):
        model=os.getenv('GEMINI_TEXT_MODEL','gemini-3.1-flash-lite') if self.p=='gemini' else model_name()
        json_mode='JSON' in instructions
        try:
            if self.p=='gemini':
                if not re.fullmatch(r'[A-Za-z0-9_.-]+',model): raise HTTPException(503,'Invalid Gemini model name')
                generation={'maxOutputTokens':max_output_tokens+1024,'temperature':0.4}
                if json_mode: generation['responseMimeType']='application/json'
                if unused.get('response_schema') is not None:
                    generation['responseMimeType']='application/json'
                    generation['responseJsonSchema']=unused['response_schema']
                payload={'systemInstruction':{'parts':[{'text':instructions}]},'contents':[{'role':'user','parts':[{'text':input}]}],'generationConfig':generation}
                if unused.get('drawing_jpeg'):
                    payload['contents'][0]['parts'].append({'inlineData':{'mimeType':'image/jpeg','data':unused['drawing_jpeg']}})
                r=httpx.post('https://generativelanguage.googleapis.com/v1beta/models/'+model+':generateContent',headers={'x-goog-api-key':os.environ['GEMINI_API_KEY']},json=payload,timeout=90,follow_redirects=False)
                if r.status_code==429: raise HTTPException(429,'Gemini: โควตาหมดหรือเรียกถี่เกินไป ใช้แม่แบบแทนได้')
                if r.status_code==400: raise HTTPException(503,'Gemini: ตรวจ API Key, รุ่นโมเดล และรูปแบบคำขอ')
                if r.status_code in (401,403): raise HTTPException(503,'Gemini: ตรวจ API Key และสิทธิ์โปรเจค')
                if r.status_code==404: raise HTTPException(503,'Gemini: ไม่พบโมเดล ตรวจ GEMINI_TEXT_MODEL')
                r.raise_for_status()
                candidate=r.json()['candidates'][0]
                if candidate.get('finishReason') not in (None,'STOP'): raise HTTPException(502,'Gemini: คำตอบไม่สมบูรณ์ ลองใหม่')
                text=''.join(p.get('text','') for p in candidate['content']['parts'] if not p.get('thought'))
            elif self.p=='ollama':
                payload={'model':model,'stream':False,'messages':[{'role':'system','content':instructions},{'role':'user','content':input}],'options':{'num_predict':max_output_tokens,'temperature':0.4}}
                if json_mode:payload['format']='json'
                # Loopback only: no records routed to a remote Ollama server.
                with httpx.Client(trust_env=False,timeout=180,follow_redirects=False) as c:
                    r=c.post('http://127.0.0.1:11434/api/chat',json=payload)
                if r.status_code==404: raise HTTPException(503,'Ollama: ยังไม่มีโมเดล ให้ ollama pull ก่อน')
                r.raise_for_status();text=r.json()['message']['content']
            else:
                from openai import OpenAI
                out=OpenAI(timeout=120,max_retries=0).responses.create(model=model,store=False,instructions=instructions,input=input,max_output_tokens=max_output_tokens)
                text=out.output_text
            if not isinstance(text,str) or not text.strip():raise HTTPException(502,'AI ส่งคำตอบว่าง')
            return SimpleNamespace(output_text=text)
        except HTTPException:raise
        except Exception:raise HTTPException(502,'AI ไม่พร้อมใช้งาน ตรวจการเชื่อมต่อ รุ่นโมเดล และโควตา') from None
