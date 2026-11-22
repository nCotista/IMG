# HW1 — การปรับขนาดภาพและระดับสีเทา

เปรียบเทียบการขยายภาพด้วย pixel replication การย่อภาพด้วย subsampling/ค่าเฉลี่ยบล็อก และการ quantize ภาพสีเทาจาก 8 บิตเป็น 1, 3 และ 6 บิต

## วิธีรัน

จากโฟลเดอร์ `HW1`:

```sh
python3 -m venv venv
./venv/bin/python -m pip install -r requirements.txt
./venv/bin/python zoom.py
./venv/bin/python zoom_shrink.py
./venv/bin/python quantization.py
```

`zoom.py` ใช้ภาพแรกเป็นตัวอย่าง ส่วน `zoom_shrink.py` และ `quantization.py` แสดงรายชื่อภาพและให้กรอก index ใน terminal จากนั้นแสดงผลด้วย Matplotlib จึงต้องใช้สภาพแวดล้อมที่เปิดหน้าต่างกราฟได้ บน Windows เปลี่ยน interpreter เป็น `venv\Scripts\python.exe`

ภาพ input อยู่ในโฟลเดอร์นี้ และตัวอย่างภาพผลลัพธ์ที่บันทึกไว้เดิมอยู่ใน `RESULT/`
