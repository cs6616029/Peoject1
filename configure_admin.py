"""Create/reset the local admin password without changing teacher or AI settings."""
from pathlib import Path
from dotenv import dotenv_values, set_key
import hashlib, secrets, getpass, hmac
p=Path(__file__).resolve().parent/'.env'
if not p.exists():
    raise SystemExit('Run setup.bat first.')
settings=dotenv_values(p)
if settings.get('APP_USER','teacher')=='admin':
    raise SystemExit('Choose a different APP_USER in .env before setting up admin.')
print('Create or reset account: admin (12+ characters, different from teacher).')
while True:
    password=getpass.getpass('Admin password (hidden): ')
    if not 12<=len(password)<=128 or password==settings.get('APP_PASSWORD'):
        print('Use a different password of 12-128 characters.');continue
    if not hmac.compare_digest(password.encode(),getpass.getpass('Confirm password (hidden): ').encode()):
        print('Passwords do not match.');continue
    break
salt=secrets.token_bytes(16)
digest=hashlib.pbkdf2_hmac('sha256',password.encode(),salt,600000).hex()
set_key(str(p),'ADMIN_PASSWORD_HASH',salt.hex()+':'+digest)
print('Admin account saved. Restart start.bat. Username: admin')
