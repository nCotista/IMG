# IMG — Image Processing Coursework

ชุดงานด้านการประมวลผลภาพดิจิทัลของ **นายธนกฤต บุญญาวรกุล (6734423923)** รวม HW1–HW4 และโครงงานตรวจหา/นับผลมะนาวด้วยวิธีการประมวลผลภาพแบบดั้งเดิม

**Repository:** https://github.com/nCotista/IMG

## สารบัญงาน

| โฟลเดอร์ | เนื้อหา | โปรแกรมเริ่มต้น / เอกสาร |
| --- | --- | --- |
| [HW1](HW1/) | การขยาย–ย่อภาพและการลดระดับสีเทา | [README](HW1/README.md), [zoom.py](HW1/zoom.py), [quantization.py](HW1/quantization.py) |
| [HW2](HW2/) | Histogram equalization, local statistics และ gamma correction ของภาพ filament | [README](HW2/README.md), [enhance_filament.py](HW2/enhance_filament.py) |
| [HW3](HW3/) | การลด noise และเพิ่มรายละเอียดภาพเบลอด้วย spatial filters | [README](HW3/README.md), [process_images.py](HW3/process_images.py) |
| [HW4](HW4/) | Ideal/Gaussian low-pass, high-pass และ notch rejection ในโดเมนความถี่ | [README](HW4/README.md), [hw4.py](HW4/hw4.py) |
| [project](project/) | โปรแกรมเดียวสำหรับตรวจหาและนับผลมะนาวจากภาพตัวอย่างสี่ภาพ | [README](project/README.md), [ซอร์สโค้ด](project/lemon_counter.py), [รายงาน PDF](project/Term_Project_Report.pdf) |

## เริ่มใช้งานโครงงานมะนาว

```sh
git clone https://github.com/nCotista/IMG.git
cd IMG/project
python3 -m venv venv
./venv/bin/python -m pip install -r requirements.txt
./venv/bin/python lemon_counter.py --all
```

บน Windows ใช้ `venv\Scripts\python.exe` แทน `./venv/bin/python` และรันคำสั่งจากโฟลเดอร์งานนั้น เพราะโปรแกรมอ้างอิงภาพด้วย path ภายในโฟลเดอร์

### ผลที่ตรวจสอบแล้วของโครงงาน

| ภาพ | จำนวนวัตถุที่ตรวจพบอัตโนมัติ |
| --- | ---: |
| lemon_tree1 | 7 |
| lemon_tree2 | 26 |
| lemon_tree3 | 14 |
| lemon_tree4 | 166 |

จำนวนเหล่านี้เป็นผลตรวจพบของโปรแกรม **ไม่ใช่จำนวนจริงที่ยืนยันอย่างอิสระครบทุกภาพ** ภาพที่ 2 ผ่านการตรวจกรณีอ้างอิงสี่กรณี และมีชุดทดสอบการถดถอยห้ากรณี ดูรายละเอียดข้อจำกัดใน [project/EVALUATION.md](project/EVALUATION.md)

```sh
./venv/bin/python validate_reference.py
./venv/bin/python -m unittest test_lemon_counter -v
```

## การรัน HW1–HW4

แต่ละงานมี input และ output ของตนเอง ให้ติดตั้ง dependency และรันจากโฟลเดอร์นั้นตาม README ไม่ใช้ environment ที่อัปโหลดมาจากเครื่องอื่น

HW1 มีโปรแกรมรับ index ภาพจาก terminal และเปิดหน้าต่าง Matplotlib ส่วนงานอื่นมีทั้งโปรแกรมประมวลผลและสคริปต์สร้างรายงาน จึงควรอ่าน README ของงานก่อนเลือกคำสั่ง

## รายงานและการทำซ้ำ

- [รายงานโครงงาน PDF พร้อมซอร์สโค้ดในภาคผนวก](project/Term_Project_Report.pdf)
- [รายงาน Word ที่แก้ไขได้](project/Term_Project_Report.docx)
- [ค่าพารามิเตอร์โครงงาน](project/configs.json)
- [ผลลัพธ์รายขั้นและตารางข้อมูล](project/output/)
- [รายการตรวจตามข้อกำหนดใบงาน](project/ASSIGNMENT_CHECKLIST.md)

โครงงานทดสอบด้วย Python 3.14; dependency สำหรับประมวลผลอยู่ใน `project/requirements.txt` และ dependency สร้างเอกสารอยู่ใน `project/requirements-report.txt` รายละเอียดการสร้าง PDF/Word และชุดส่งงานอยู่ใน [README โครงงาน](project/README.md)

## ขอบเขตไฟล์ใน repository

รวมซอร์สโค้ด ภาพตัวอย่าง ผลการทดลอง และรายงานของผู้จัดทำ ไม่รวม virtual environment, cache, ไฟล์ชั่วคราว, รายงานอ้างอิงของเพื่อน และสำเนารายงานเก่า โค้ดกับ input ของ HW1–HW4 คงไว้ตามงานเดิม การตรวจสอบล่าสุดที่กล่าวถึงข้างต้นเป็นของโครงงานมะนาว
