from pathlib import Path
import secrets, getpass
p=Path(__file__).resolve().parent/'.env'
if p.exists(): print('.env already exists. No settings overwritten.');raise SystemExit(0)
print('Create a private local teacher account (minimum 12 characters).')
while True:
    password=getpass.getpass('Password (input hidden): ')
    if len(password)>=12 and all(c.isalnum() or c in '-_!@#%+=' for c in password):break
    print('Use 12+ letters, digits, or -_!@#%+= only.')
p.write_text('APP_USER=teacher\nAPP_PASSWORD='+password+'\nSESSION_SECRET='+secrets.token_urlsafe(48)+'\nDEMO_MODE=1\nALLOW_AI=0\nAI_PROVIDER=gemini\nGEMINI_API_KEY=\nGEMINI_TEXT_MODEL=gemini-3.1-flash-lite\nOLLAMA_MODEL=qwen2.5:3b\nALLOW_IMAGE_AI=0\nOPENAI_API_KEY=\nOPENAI_TEXT_MODEL=gpt-4.1-mini\nOPENAI_IMAGE_MODEL=gpt-image-1\nDATABASE_URL=\nHTTPS_ONLY=0\n',encoding='utf-8')
print('Configuration created. Account: teacher')
