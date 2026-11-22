# HW3 — Noise Reduction and Sharpening

ทดลองลด noise ของภาพ cabin และเพิ่มรายละเอียดภาพป้ายหยุดกับภาพดวงจันทร์ที่เบลอ โดยใช้ mean, Gaussian, median, bilateral, Laplacian และ unsharp masking ตามส่วนของงาน

## วิธีรัน

จากโฟลเดอร์ `HW3`:

```sh
python3 -m venv venv
./venv/bin/python -m pip install -r requirements.txt
./venv/bin/python process_images.py
```

บน Windows ใช้ `venv\Scripts\python.exe` ภาพ input อยู่ในโฟลเดอร์นี้ และผลลัพธ์อยู่ใน `output/part1_noise/` กับ `output/part2_blur/`

`experiment_stop_sign.py` ใช้ทดลองการเพิ่มรายละเอียดป้าย ส่วน `verify_best_enhancement.py` ใช้วิเคราะห์เพิ่มเติม ดูรายงานและคำอธิบายใน `Assignment_3_Enhancement_Report.md` สคริปต์ `generate_docx_report.py` ต้องติดตั้ง `python-docx` เพิ่มหากต้องการสร้าง Word ใหม่
