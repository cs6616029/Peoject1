"""Temporary private-Wi-Fi demo; never use real child records over HTTP."""
import getpass, hmac, ipaddress, os, re, secrets, socket
from pathlib import Path
import uvicorn
ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
print('Mobile demo only: use synthetic records on trusted private Wi-Fi.')
print('Do not expose port 8000 to the internet. HTTP is not encrypted.')
if input('Start isolated demo? [y/N]: ').strip().lower() != 'y':
    raise SystemExit(0)
try:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(('192.0.2.1', 80))
        guess = s.getsockname()[0]
except OSError:
    guess = ''
while True:
    host = input(f'Wi-Fi IPv4 address [{guess}]: ').strip() or guess
    try:
        addr = ipaddress.IPv4Address(host)
        if not any(addr in ipaddress.IPv4Network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')):
            raise ValueError('Use private Wi-Fi IPv4')
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind((host,8000))
        break
    except (OSError, ValueError):
        print('Invalid local private IP or port 8000 busy. See ipconfig and stop start.bat first.')
        if input('Try again? [y/N]: ').strip().lower() != 'y': raise SystemExit(1)
# Override .env before importing app; isolate the demonstration from real records.
# Keep existing text AI settings (demo data only), but disable image API.
print('Choose a temporary mobile demo password (12+ ASCII letters/digits).')
while True:
    password = getpass.getpass('Mobile password (hidden): ')
    if not re.fullmatch(r'[A-Za-z0-9]{12,64}', password):
        print('Use 12-64 English letters and digits only; no spaces.')
        continue
    confirmation = getpass.getpass('Confirm password (hidden): ')
    if hmac.compare_digest(password, confirmation):
        break
    print('Passwords do not match. Try again.')
os.environ.update(MOBILE_DEMO='1',DEMO_MODE='1',APP_USER='teacher',APP_PASSWORD=password,
                  SESSION_SECRET=secrets.token_urlsafe(48), HTTPS_ONLY='0',
                  PUBLIC_ORIGIN=f'http://{host}:8000', ALLOW_IMAGE_AI='0',
                  DATABASE_URL='sqlite:///'+str(ROOT/'data'/'mobile_demo.db'))
print('\nOpen on your phone and PC: http://'+host+':8000')
print('Username: teacher')
print('Password: the temporary password you just chose (not printed).')
print('Demo database: data/mobile_demo.db (separate from normal database)')
print('Do not enter real child data. Ctrl+C to stop.\n',flush=True)
from app import app, USER, PASSWORD
if USER != 'teacher' or not hmac.compare_digest(PASSWORD, password):
    raise RuntimeError('Mobile login configuration mismatch; server not started.')
uvicorn.run(app,host=host,port=8000,proxy_headers=False)
