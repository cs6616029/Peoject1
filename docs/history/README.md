# Little Steps AI V6.6
อ่าน [V6.6_README.md](V6.6_README.md) ก่อนติดตั้งหรือย้ายฐานข้อมูล

# Little Steps AI V6.4 — Full-stack pilot
ระบบบริหารจัดการศูนย์พัฒนาเด็กเล็กและส่งเสริมพัฒนาการผ่านเกมด้วยปัญญาประดิษฐ์

## เริ่มต้นบน Windows / VS Code
1. แตก ZIP ทั้งหมดลงโฟลเดอร์ใหม่ (ไม่ทับ V4 หรือ V5)
2. ติดตั้ง Python 3.12 หากยังไม่มี และเลือก Add Python to PATH
3. เปิด `setup.bat` จะสร้าง virtual environment ติดตั้ง dependencies และให้ตั้งรหัสผ่านบัญชี `teacher` (อย่างน้อย 12 ตัวอักษร; ขณะพิมพ์รหัสจะไม่แสดง)
4. เปิด `start.bat` แล้วเปิด http://localhost:8000 ใน Chrome / Edge อย่าปิด CMD ขณะใช้งาน
5. เข้าด้วย teacher และรหัสผ่านที่ตั้งเอง ตัวอย่างข้อมูล 20 คน ไม่มีข้อมูลจริง
6. ดูแถบสถานะด้านบนให้ขึ้น “บันทึกในฐานข้อมูลแล้ว” ก่อนปิดหรือรีเฟรชหน้าเว็บ

หรือใน VS Code terminal (PowerShell):
```
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe configure.py
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```
ไม่จำเป็นต้อง activate venv และไม่ต้องติดตั้ง MySQL เพื่อทดลอง SQLite.

## เปิด AI แบบลดค่าใช้จ่าย (V6.4)
ค่าเริ่มต้น AI_PROVIDER=gemini แต่ ALLOW_AI=0 จนกว่าจะตั้งค่าเอง. สร้าง Gemini API Key ที่ https://aistudio.google.com/apikey โดยเลือกโปรเจค Free Tier ที่ไม่ได้เปิด billing. ตรวจโควตาของบัญชีเองที่ AI Studio; โควตาและราคาปรับเปลี่ยนได้. Google อาจใช้ข้อมูล Free Tier เพื่อปรับปรุงบริการ จึงใช้เฉพาะข้อมูลสมมติ ห้ามกรอกข้อมูลเด็กจริงแม้ DEMO_MODE=1. ระบบปิด Gemini เมื่อ DEMO_MODE=0.
```
DEMO_MODE=1
AI_PROVIDER=gemini
ALLOW_AI=1
ALLOW_IMAGE_AI=0
GEMINI_API_KEY=ใส่คีย์ของคุณ
GEMINI_TEXT_MODEL=gemini-3.1-flash-lite
```
เก็บ APP_PASSWORD และ SESSION_SECRET เดิม ไม่ใส่คีย์ใน HTML/Git/แชต. ปิดแล้วเปิด start.bat ใหม่. แถบ AI: gemini (ตั้งค่าแล้ว) หมายถึงมีค่าตั้งต้น ไม่ได้ยืนยันว่า API ใช้งานได้จนกว่าจะเรียกจริง. สร้างชุดเกมหรือนิทานเพื่อทดสอบ. เมื่อโควตาหมดให้ใช้ปุ่มสร้างจากแม่แบบ; Chatbot มีสรุปจากกฎสำรอง. ไม่มีการสลับไป OpenAI โดยอัตโนมัติ.

### ทางเลือก Ollama ในเครื่อง
ติดตั้ง Ollama จาก https://ollama.com/ แล้วรัน `ollama pull qwen2.5:3b` ให้ Ollama ทำงานบน 127.0.0.1:11434. ตั้ง `AI_PROVIDER=ollama`, `ALLOW_AI=1`, `ALLOW_IMAGE_AI=0`, `OLLAMA_MODEL=qwen2.5:3b`. ไม่ต้องใช้ API Key. ความเร็วและคุณภาพภาษาไทยขึ้นกับเครื่องและโมเดล; ควรทดสอบก่อนใช้.

### ทางเลือก OpenAI (คิดค่าบริการตามบัญชี)
ตั้ง `AI_PROVIDER=openai`, `ALLOW_AI=1`, `OPENAI_API_KEY=...`, `OPENAI_TEXT_MODEL=gpt-4.1-mini`. ถ้าต้องการ AI สร้างภาพให้เปิด `ALLOW_IMAGE_AI=1` และตั้ง `OPENAI_IMAGE_MODEL=gpt-image-1`. ตรวจรุ่นและเครดิตของบัญชีก่อนใช้. ไม่ส่งข้อมูลจริงหรือภาพเด็กโดยไม่ได้รับอนุมัติ.

### ภาพวาดมีชีวิตแบบไม่เสีย API
เลือกโหมดภาพสแกนจริง: QR, ครอป, ลดพื้นขาว, เก็บลายเส้นต้นฉบับ และแสดงภาพเคลื่อนไหว CSS บนทีวีในเครื่อง. ไม่ใช่ Generative AI วาดภาพใหม่. โหมด Gemini/Ollama ปิด Image API แม้มี OpenAI Key เดิม เพื่อไม่ให้เกิดค่าใช้จ่ายโดยไม่ตั้งใจ.

### อัปเดตจาก V6.3
ปิดเซิร์ฟเวอร์ สำรองโฟลเดอร์และฐานข้อมูล แล้วคัดลอก app.py, ai_provider.py, static/index.html จาก V6.4 ไปทับ/เพิ่มใน V6.3. requirements.txt เดิมมี httpx แล้ว. เก็บ .env และ data เดิม; เพิ่มค่าตั้ง Gemini ข้างต้นโดยไม่ให้มีตัวแปรซ้ำ. เปิด start.bat ใหม่. หากเคยกรอกข้อมูลจริง ให้ใช้ฐานข้อมูลสมมติแยกสำหรับ Gemini.

## ฐานข้อมูล
เริ่มต้น: SQLite `data/little_steps.db` สร้างอัตโนมัติ. ใช้ SQLAlchemy กับตาราง center_state แบบ JSON snapshot และ revision เพื่อรักษาโครงสร้างข้อมูล V5.8 และป้องกันสองหน้าต่างบันทึกทับกัน. ยังไม่ได้แยก normalized tables; เป็นระบบนำร่องสำหรับศูนย์เดียว บัญชีเดียว เปิดแก้ไขทีละหน้าต่าง. ขนาด snapshot จำกัด 32 MB; ควรแยกไฟล์รูปออกจาก DB และ normalize ก่อนใช้ระยะยาว. หากบันทึกล้มเหลวให้กดสำรอง JSON ก่อนโหลดใหม่ (ไฟล์มีข้อมูลส่วนบุคคล). การสำรอง SQLite ให้ปิดเซิร์ฟเวอร์ก่อนคัดลอกไฟล์ DB. สำรองไฟล์ .env แยกอย่างปลอดภัย.
MySQL: สร้างฐานข้อมูลตาม mysql_setup.sql และผู้ใช้จำกัดสิทธิ์ ตั้ง `DATABASE_URL=mysql+pymysql://username:URL_encoded_password@127.0.0.1:3306/little_steps?charset=utf8mb4` ใน .env. ระบบสร้างตารางเอง. การเปลี่ยน DB ไม่ย้ายข้อมูลเก่าโดยอัตโนมัติ. ยังไม่ได้ทดสอบ MySQL server จริง.
DEMO_MODE=1 ใช้ seed สมมติ (เฉพาะฐานข้อมูลใหม่). ถ้าต้องการฐานว่างสำหรับการทดสอบ ให้ใช้ DB ชื่อใหม่และ DEMO_MODE=0; ตั้งค่าก่อนรันครั้งแรก. อย่าสลับโหมดกับ DB เก่าเพื่อเข้าใจว่าข้อมูลถูกล้าง. โหมดจริงไม่อนุญาตปุ่มสุ่มคำตอบเกม แต่ครูยังเลือกคำตอบเองได้.

## ใช้งาน
- 9 โมดูลเดิม: Dashboard, เด็ก/ผู้ปกครอง, รับเด็ก+เช็กชื่อ, สุขภาพ, อาหาร, งบประมาณ, กิจกรรม/เกม, ติดตามผลกิจกรรม, ผู้ช่วยครู/รายงาน.
- รับเด็ก: เลือกชื่อ เลือกอุณหภูมิปกติหรือไม่ปกติ แล้วบันทึกตามผลตรวจจริง; ไม่เก็บตัวเลขอุณหภูมิ.
- วาดรูป: พิมพ์ใบงาน QR รายคน/ทั้งห้อง > เด็กวาดกระดาษ > ครูถ่ายหรืออัปโหลดเต็มแผ่น > อ่าน QR > ครอป > เลือกโหมดภาพ > เพิ่มเข้าฉากและเปิดหน้าต่างทีวี. QR มีรหัสเด็กและธีม ไม่ใช้ใบหน้า. ใช้ localhost หรือ HTTPS สำหรับกล้อง. ใช้ชื่อสมมติในการทดลอง.
- รายงาน: เลือกช่วงวันที่ กดสร้างรายงาน หรือถาม chatbot; พิมพ์/Save as PDF, HTML, CSV. AI ช่วยเขียนข้อเสนอแนะเมื่อเปิดคีย์. ไม่สร้างตัวเลขแทนข้อมูลที่หายไป.

## โครงสร้างไฟล์
app.py (FastAPI, auth, database, AI endpoints); ai_provider.py (Gemini, Ollama, OpenAI); static/index.html (UI เดิม V5.8 + integration); seed.json (ข้อมูลตัวอย่าง); configure.py; setup.bat; start.bat; requirements.txt; mysql_setup.sql; .env.example; tests/test_api.py.

## ทดสอบ
` .\.venv\Scripts\python.exe -m unittest discover -s tests -v `
ทดสอบ API SQLite ผ่าน: login/logout, auth, บันทึก/อ่าน, ป้องกัน stale revision, ปิด AI. ตรวจ syntax JS ผ่าน Node. เบราว์เซอร์ในสภาพแวดล้อมสร้างไฟล์ถูกปิดกั้น localhost จึงยังไม่ได้ทดสอบ UI ที่เชื่อม backend ครบจริง; ไม่ได้เรียก AI API จริง, MySQL หรือกล้อง/ทีวีจริง. ArUco ตรวจจับหลายป้ายจากภาพทดสอบได้ แต่ยังต้องทดสอบกล้องและห้องเรียนจริง; การตรวจ QR จากต้นแบบควรทดสอบกระดาษจริงอีกครั้ง. การวิเคราะห์รายบุคคลยังใช้สถิติและกฎ ไม่ใช่ LLM วินิจฉัย.

## ก่อนนำไปใช้จริง / เปิดออนไลน์
รุ่นนี้เป็น full-stack pilot ที่รันได้บนเครื่อง ไม่ใช่ระบบ production. ไม่ควรกรอกข้อมูลเด็กจริงจน อบต. อนุมัติและมีมาตรการคุ้มครองครบ. มีบัญชีเจ้าหน้าที่เดียว, cookie session และจำกัดขนาดข้อมูล แต่ยังไม่มี RBAC แยกผู้ใช้, audit trail รายบุคคล, encryption at rest, ระบบจัดการ retention, การกู้คืนข้อมูลใน UI หรือ security audit. ต้องเพิ่มสิ่งเหล่านี้ก่อนเปิดใช้งานจริง. ห้ามเปิด port 8000 ให้สาธารณะโดยตรง; หากต้องการเผยแพร่ให้ใช้ hosting ที่รองรับ Python พร้อม HTTPS, reverse proxy, secure cookies (`HTTPS_ONLY=1`), `PUBLIC_ORIGIN` ที่ตรงกับโดเมนจริง, firewall และ DB/private storage. เว็บบน Netlify Drop แบบ static อย่างเดียวไม่สามารถรัน FastAPI ได้. สำหรับส่งให้ อบต. ดูให้ใช้ prototype V5.8 ที่มีข้อมูลสมมติแทนจนกว่าจะพร้อม.
