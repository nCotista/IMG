# HW2 — Image Enhancement

เพิ่มรายละเอียดบริเวณมืดของภาพ tungsten filament ด้วย global histogram equalization, local histogram statistics, global gamma correction และ local gamma correction แบ่งภาพเป็น subimages

## วิธีรัน

รันจากโฟลเดอร์ `HW2` เพื่อให้หา input image ได้:

```sh
python3 -m venv venv
./venv/bin/python -m pip install -r requirements.txt
./venv/bin/python enhance_filament.py
```

บน Windows ใช้ `venv\Scripts\python.exe` ผลทดลองที่บันทึกไว้เดิมอยู่ใน `results/`

## แฟ้มสำคัญ

- `enhance_filament.py` — คำอธิบายและการทดลองทั้งสี่วิธี
- `code.py` — implementation อีกฉบับในงานเดิม
- `generate_k_variants.py` — ทดลองพารามิเตอร์ของ local statistics
- `generate_report_docx.py`, `generate_final_report_docx.py` — สคริปต์สร้างเอกสาร Word; ต้องติดตั้ง `python-docx` เพิ่มหากเรียกใช้

ค่าตัวแปรและขนาดหน้าต่างสำหรับการทดลองอยู่ในซอร์สโค้ดของแต่ละสคริปต์
