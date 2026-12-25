"""Shared generation path for the authenticated quiz endpoint and local setup."""
import json, re
from fastapi import HTTPException
from ai_provider import TextClient, provider, model_name
LEARNING_UNITS={'colors':'สีสันรอบตัว','animals':'สัตว์น่ารู้','fruit':'ผลไม้','size':'ใหญ่–เล็ก สูง–เตี้ย'}
def valid_quiz(obj,count):
    if not isinstance(obj,dict) or not isinstance(obj.get('questions'),list) or len(obj['questions'])!=count:raise ValueError('question count')
    out=[]
    for q in obj['questions']:
        if not isinstance(q,dict) or type(q.get('yes')) is not bool or not all(isinstance(q.get(k),str) and 0<len(q[k].strip())<=n for k,n in [('q',180),('cat',30),('pic',16)]):raise ValueError('question format')
        out.append({k:q[k] for k in ('q','cat','pic','yes')})
    if len({q['q'].strip() for q in out})!=count:raise ValueError('duplicate question')
    return out

# Fixed topics only: never send student records, images, names or free-text prompts.
QUIZ_UNITS = {**LEARNING_UNITS, 'shapes':'รูปทรงรอบตัว', 'numbers':'นับจำนวน 1–5',
              'hygiene':'สุขอนามัย', 'objects':'สิ่งของรอบตัว'}
QUIZ_AGES = {'2-4':'2–4 ปี (เล่นร่วมกันทั้งห้อง)', '2':'2 ปี', '3':'3 ปี', '4':'4 ปี'}
QUIZ_COUNTS = (1,3,5,10)

def quiz_schema(count):
    return {'type':'object','required':['questions'],'properties':{'questions':{
        'type':'array','minItems':count,'maxItems':count,'items':{
            'type':'object','required':['q','cat','pic','yes'],
            'properties':{'q':{'type':'string'},'cat':{'type':'string'},
                          'pic':{'type':'string'},'yes':{'type':'boolean'}}}}}}

def generate_quiz(b):
    selected_provider=provider()
    client=TextClient(selected_provider)
    count=b['count']; unit=QUIZ_UNITS[b['unit']]; age=QUIZ_AGES[b.get('age','2-4')]
    instructions=('คุณเป็นผู้ช่วยครูปฐมวัย สร้างคำถามใช่/ไม่ใช่ ภาษาไทย '
        'ใช้ประโยคสั้น ๆ ความจริงทั่วไปที่ตอบได้แน่นอน เหมาะกับวัย '
        'ใช้ภาพเป็นอีโมจิ 1 ตัวหรือหลายตัวเพื่อแสดงจำนวน ไม่ใช้ HTML หรือ URL '
        'เมื่อเปรียบเทียบขนาด ใช้หมวด ขนาด และวัตถุสองอย่าง เรียงอีโมจิซ้ายไปขวาตามประโยค เช่น ต้นไม้สูงกว่าดอกไม้ใช่ไหม 🌳🌻 ใช้คำว่า สูงกว่า เตี้ยกว่า ใหญ่กว่า หรือ เล็กกว่า เท่านั้น '
        'โจทย์จำนวนใช้ภาพซ้ำตามจำนวนที่เห็นจริง ตรวจเฉลยตามภาพ สีและรูปทรงต้องตรงกับภาพและเฉลย '
        'ให้ภาพตรงคำถาม ไม่กำกวม หลีกเลี่ยงคำถามซ้ำ '
        'ให้คำตอบใช่และไม่ใช่มีจำนวนต่างกันไม่เกิน 1 และสลับลำดับอย่างเป็นธรรมชาติ '
        'ไม่ถามข้อมูลส่วนบุคคล ไม่วินิจฉัย ไม่ใช้เนื้อหารุนแรง ครูต้องตรวจทานก่อนใช้ '
        'ส่ง JSON เท่านั้น {"questions":[{"q":"กล้วยมีสีเหลืองใช่ไหม?","cat":"สี","pic":"🍌","yes":true}]}')
    try:
        out=client.responses.create(
            store=False,instructions=instructions,
            input=f'หัวข้อ {unit} อายุ {age} จำนวน {count} ข้อ',
            response_schema=quiz_schema(count),max_output_tokens=2200)
        questions=valid_quiz(json.loads(re.sub(r'^```(?:json)?\s*|\s*```$','',out.output_text.strip())),count)
        if abs(sum(q['yes'] for q in questions)*2-count)>1:
            raise ValueError('unbalanced answers')
        return {'questions':questions,'provider':selected_provider,'model':model_name(),'draft':True}
    except HTTPException:raise
    except Exception:raise HTTPException(502,'AI ส่งชุดคำถามไม่สมบูรณ์หรือเฉลยไม่สมดุล กรุณาสร้างใหม่')

