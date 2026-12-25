Little Steps AI V6.4 — Mobile Wi-Fi demo

1. Copy start_mobile.bat, start_mobile.py, app.py, and static/index.html into the existing V6.4 folder (backup first). Or extract full package and run setup.bat.
2. Stop start.bat. Connect PC and phone to the same trusted private Wi-Fi.
3. Run start_mobile.bat. Confirm y. Enter the Wi-Fi IPv4 shown by ipconfig (or accept the detected IP if correct).
4. If Windows Firewall prompts, allow private networks only. Open the printed http://IP:8000 in phone Safari or Chrome and use the temporary password shown in CMD.
5. Both phone and PC can use the same printed address. Save on one device before refreshing on the other; concurrent edits may return a conflict.
6. Demo only: isolated data/mobile_demo.db, temporary login, no external image AI. Existing text AI configuration remains available for synthetic data only.
7. HTTP is unencrypted; never enter real child information. No port forwarding or public Wi-Fi. For actual use deploy HTTPS with authorization and data protection. Camera live requires secure context; use photo upload instead for this demo. Phone photo picker behavior varies by OS/browser. Stop with Ctrl+C. Normal start.bat remains unchanged.
