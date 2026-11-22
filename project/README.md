# โครงงานนับผลมะนาวจากภาพต้นมะนาว

ผู้จัดทำ: นายธนกฤต บุญญาวรกุล รหัสนิสิต 6734423923

## Repository และซอร์สโค้ด

- Repository รวม HW1–HW4: https://github.com/nCotista/IMG
- โครงงานมะนาว: https://github.com/nCotista/IMG/tree/main/project
- โปรแกรมหลัก: https://github.com/nCotista/IMG/blob/main/project/lemon_counter.py

## แฟ้มสำหรับส่ง

- `Term_Project_Report.pdf` รายงานเนื้อหาหลักแบบกระชับ พร้อมตารางพารามิเตอร์ ภาพทุกขั้น และซอร์สโค้ดในภาคผนวก
- `Term_Project_Report.docx` รายงานฉบับแก้ไขได้
- `lemon_counter.py` โปรแกรมตรวจหาและนับอัตโนมัติฉบับเต็ม
- `configs.json` ค่าเริ่มต้นและค่ารายภาพ
- `digital-image-processing-skill/scripts/dip_toolkit.py` เครื่องมือที่โปรแกรมนำเข้า ฉบับเต็ม
- `assignment/Term_Project.pdf` ใบงานต้นฉบับ
- `SHA256SUMS.txt` ค่าแฮชของแฟ้มในชุดส่งงาน

ชุดนี้จัดเตรียมสำหรับผู้จัดทำอัปโหลด PDF และซอร์สโค้ดผ่าน MyCourseVille ยังไม่ได้ส่งผ่านระบบรายวิชาโดยอัตโนมัติ

## การติดตั้งและรันโปรแกรม

ทดสอบด้วย Python 3.14 และไลบรารีตาม `requirements.txt` สร้างสภาพแวดล้อมใหม่ในโฟลเดอร์นี้ เช่น บน macOS/Linux:

```sh
python3 -m venv venv
./venv/bin/python -m pip install -r requirements.txt
./venv/bin/python lemon_counter.py --all
```

บน Windows ใช้ `venv\Scripts\python.exe` แทน `./venv/bin/python` ไม่มีการใช้ข้อมูลเฉลยหรือไฟล์ผลเก่าเป็นข้อมูลเข้าของการตรวจหา
ทุกภาพเรียก `process_lemon_image(image, params)` เดียวกัน เปลี่ยนค่ารายภาพได้ที่ `configs.json`

```sh
./venv/bin/python lemon_counter.py --image lemon_tree2_6a924be2db8e0.jpg
./venv/bin/python validate_reference.py
./venv/bin/python -m unittest test_lemon_counter -v
```

ผลที่ทดสอบได้คือ 7, 26, 14 และ 166 วัตถุ กรณีอ้างอิงในภาพที่ 2 ผ่านสี่เงื่อนไข แต่ยังไม่มีเฉลยอิสระครบทุกภาพ
จึงไม่อ้างความแม่นยำ 100% และไม่แทนจำนวนจริงที่ไม่ทราบด้วยคำตอบของโปรแกรม

## สร้างรายงานใหม่

```sh
./venv/bin/python -m pip install -r requirements-report.txt
./venv/bin/python lemon_counter.py --all
./venv/bin/python validate_reference.py
./venv/bin/python generate_report.py --style submission
./venv/bin/python export_word.py
./venv/bin/python build_submission.py
```

การสร้าง PDF ตัวอย่างใช้ Google Chrome บน macOS ตาม `CHROME_PATH` ใน `generate_report.py`
หากไม่มี Chrome ตามเส้นทางนั้น ให้ใช้ `--html-only` แล้วเปิด `output/report.html` เพื่อพิมพ์เป็น PDF ด้วยเบราว์เซอร์
การตรวจหาและนับไม่ได้พึ่ง Chrome หรือไลบรารีสำหรับสร้าง Word

รูปแบบ `submission` เป็นรายงานสั้นตามใบงานและมีโค้ดเต็มในภาคผนวก
`--style narrative` เป็นฉบับเล่ารายละเอียดการพัฒนา และ `--style formal` เป็นโครงสร้างเชิงวิชาการเดิม
ต้องสร้างแบบ submission ก่อนจัด ZIP ด้วย `build_submission.py`

## ข้อมูลตรวจสอบและประวัติการทดลอง

`review_feedback.json` เป็นข้อมูลตรวจทานสำหรับตัวประเมินภายนอก ไม่ใช้ระหว่างตรวจหา
`output/before_automatic_refinement/` เก็บหลักฐานก่อนปรับปรุงที่ใช้เปรียบเทียบและทดสอบกรอบวัตถุ
`output/report_trials/history.json` บันทึกชุดค่าที่ทำซ้ำกับซอร์สก่อนปรับปรุง พร้อมแฮชระบุแหล่งที่มา
ไฟล์ของเพื่อน สภาพแวดล้อม venv และข้อมูลส่วนบุคคลของบุคคลอื่นไม่รวมในชุดส่งงาน


## วิธีทำงานโดยสรุป

1. ตรวจภาพและกรองค่าเฉลี่ยแยกช่อง RGB
2. แปลงเป็น HSI และปรับความเข้มด้วย gamma
3. สร้างหน้ากากสีเหลือง เพิ่มส่วนแสงสะท้อน/เงา และตรวจผลสีเขียว
4. ปรับหน้ากากด้วยสัณฐานวิทยา แล้วใช้ distance transform กับ Sobel ช่วยแยกกลุ่ม
5. รวมชิ้นส่วน คัดกรองรูปร่าง ตรวจความสว่างของบริเวณเล็ก และกู้คืนส่วนผลที่ถูกบดบังตามเกณฑ์
6. นับวัตถุที่ผ่านเกณฑ์และบันทึกหมายเลข ภาพขั้นตอน CSV และ JSON

ค่าปรับได้ครบ 42 รายการอยู่ใน `configs.json` และ `output/parameters.csv` ฟังก์ชันเดียวกันใช้กับทั้งสี่ภาพ
รายละเอียดอยู่ใน [EVALUATION.md](EVALUATION.md) และ [PDF](Term_Project_Report.pdf)

## ผลการทดลองปัจจุบัน

| ภาพ | ความละเอียด | จำนวนที่ตรวจพบ |
| --- | --- | ---: |
| lemon_tree1 | 612 × 408 | 7 |
| lemon_tree2 | 557 × 359 | 26 |
| lemon_tree3 | 780 × 438 | 14 |
| lemon_tree4 | 1280 × 853 | 166 |

ค่าจำนวนจริงยังไม่ยืนยันครบทุกภาพ กรณีอ้างอิงสี่กรณีของภาพที่ 2 และชุดทดสอบห้ากรณีผ่าน
การคูณความสว่างภาพที่ 2 ด้วย 0.9 และ 1.1 ยังทำให้จำนวนเป็น 25 และ 28 ตามลำดับ จึงยังมีข้อจำกัดเรื่องแสง


## ซอร์สโค้ดเวอร์ชันที่อ้างอิงในรายงาน

รายงานระบุ commit [`e4aa16628ba8`](https://github.com/nCotista/IMG/blob/e4aa16628ba82b9033c4691cb3f957885ac6aae8/project/lemon_counter.py) สำหรับโปรแกรมตรวจหา เพื่อให้เปิดดูโค้ดที่ตรงกับการทดลองได้ แม้มีการปรับเอกสารภายหลัง
