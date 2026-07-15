# Image Watermark Tool

เว็บแอป Flask สำหรับใส่ลายน้ำกลางภาพ ปรับความเข้มลายน้ำได้ และบีบอัดไฟล์ผลลัพธ์ให้ไม่เกิน 1 MB ต่อรูป

## Run locally

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python web_app.py
```

เปิด `http://localhost:5051`

## Deploy on Railway

1. Push โปรเจกต์นี้ขึ้น GitHub
2. เปิด Railway แล้วเลือก New Project > Deploy from GitHub repo
3. เลือก repo นี้
4. Railway จะอ่าน `requirements.txt` และรัน `gunicorn web_app:app` อัตโนมัติ

Railway จะส่งค่า `PORT` มาให้แอปเอง จึงไม่ต้องตั้ง port เพิ่ม
