"""Formal Thai academic report built from saved, provenance-checked results."""

import base64
import hashlib
import html
import json
import platform
from pathlib import Path

import cv2
import numpy as np
import scipy


def esc(value):
    return html.escape(str(value))


def picture(path, caption, class_name=""):
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return (f'<figure class="{class_name}"><img src="data:image/jpeg;base64,{data}" '
            f'alt="{esc(caption)}"><figcaption>{esc(caption)}</figcaption></figure>')


def section(title, content, anchor, class_name=""):
    return f'<section class="sheet {class_name}" id="{anchor}"><h2>{title}</h2>{content}</section>'


def table(headers, rows, class_name=""):
    head = ''.join(f'<th>{h}</th>' for h in headers)
    body = ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in row) + '</tr>' for row in rows)
    return f'<table class="{class_name}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def build_formal_html(config, metrics_list, default_counts, output_dir):
    root = Path(__file__).resolve().parent
    output_dir = Path(output_dir)
    labels = {m["image"]: f'ภาพที่ {i}' for i, m in enumerate(metrics_list, 1)}
    for m in metrics_list:
        expected = {k: v for k, v in config["default"].items() if k != "description"}
        expected.update(config["images"][m["image"]].get("params", {}))
        if expected != m["params"]:
            raise ValueError("Saved metrics do not match configs.json. Run lemon_counter.py --all first.")

    validations = []
    validation_path = output_dir / "automatic_validation.json"
    if validation_path.exists():
        validations = json.loads(validation_path.read_text())
        for check in validations:
            name = check["image"]
            metrics_path = output_dir / Path(name).stem / "metrics.json"
            if (hashlib.sha256(metrics_path.read_bytes()).hexdigest() != check["metrics_sha256"]
                    or hashlib.sha256((root / name).read_bytes()).hexdigest() != check["image_sha256"]):
                raise ValueError("Automatic validation is stale. Run validate_reference.py first.")

    counts = '、 '.join(str(m["count"]) for m in metrics_list)
    total = sum(m["count"] for m in metrics_list)
    passed = sum(c["passed"] for v in validations for c in v["cases"])
    checked = sum(len(v["cases"]) for v in validations)
    validation_abstract = (f'การตรวจสอบข้อผิดพลาดที่ระบุในภาพที่ 2 จำนวน {checked} กรณี '
                           f'พบว่าระบบผ่านเงื่อนไข {passed} กรณี' if checked else
                           'ยังไม่มีข้อมูลผลการตรวจสอบข้อผิดพลาดรายวัตถุที่ผ่านการตรวจสอบแหล่งที่มา')

    pages = []
    pages.append('''<section class="sheet cover" id="cover">
      <div class="cover-kicker">รายงานโครงงานการประมวลผลภาพดิจิทัล</div>
      <h1>การตรวจหาและนับผลมะนาวจากภาพถ่าย<br>ด้วยการประมวลผลภาพดิจิทัลแบบดั้งเดิม</h1>
      <p class="english-title">Lemon Detection and Counting in Photographs<br>Using Classical Digital Image Processing</p>
      <div class="cover-rule"></div>
      <p>การแบ่งส่วนภาพด้วยข้อมูลสี การประมวลผลเชิงสัณฐานวิทยา<br>
      การแยกวัตถุด้วยระยะทางและเกรเดียนต์ และการคัดกรองลักษณะบริเวณ</p>
      <div class="cover-bottom">ฉบับปรับปรุงรูปแบบรายงาน<br>ระบบประมวลผลด้วย Python, OpenCV, NumPy และ SciPy</div>
    </section>''')

    pages.append(section('บทคัดย่อ', f'''
      <p>โครงงานนี้มีวัตถุประสงค์เพื่อพัฒนาระบบตรวจหาและนับผลมะนาวที่ปรากฏในภาพถ่าย
      โดยใช้การประมวลผลภาพดิจิทัลแบบดั้งเดิม กระบวนการประกอบด้วยการปรับภาพเรียบ
      การแปลงปริภูมิสี RGB เป็น HSI การแบ่งส่วนภาพจากข้อมูลสีและการเติบโตของบริเวณ
      การปรับหน้ากากด้วยสัณฐานวิทยา การแยกกลุ่มวัตถุด้วยการแปลงระยะทางและเกรเดียนต์ Sobel
      และการคัดกรองบริเวณด้วยลักษณะทางเรขาคณิต ระบบใช้กระบวนการหลักร่วมกัน
      แต่กำหนดพารามิเตอร์เฉพาะสำหรับภาพแต่ละภาพ โดยไม่ใช้แบบจำลองการเรียนรู้ของเครื่อง</p>
      <p>การทดลองใช้ภาพถ่ายจำนวน {len(metrics_list)} ภาพ ระบบตรวจพบวัตถุที่จัดเป็นผลมะนาวจำนวน
      {counts} วัตถุ ตามลำดับ รวม {total} วัตถุ {validation_abstract}
      อย่างไรก็ตาม ยังไม่มีข้อมูลจำนวนจริงและตำแหน่งผลมะนาวที่ตรวจสอบอย่างอิสระครบทุกภาพ
      จึงไม่รายงานค่าความแม่นยำ ความเที่ยง การเรียกคืน หรือ F1 ผลการทดลองแสดงความสามารถ
      ในการแก้ไขข้อผิดพลาดเฉพาะที่ตรวจสอบแล้ว และยังต้องประเมินเพิ่มเติมกับภาพชุดใหม่</p>
      <p class="keywords"><strong>คำสำคัญ:</strong> การนับผลมะนาว; การแบ่งส่วนภาพ; ปริภูมิสี HSI;
      การแปลงระยะทาง; การประมวลผลเชิงสัณฐานวิทยา</p>
      <h2 class="subheading">สารบัญ</h2>
      <nav><ol>
        <li><a href="#introduction">บทนำ</a></li><li><a href="#method">หลักการและวิธีดำเนินงาน</a></li>
        <li><a href="#experiment">การออกแบบการทดลอง</a></li><li><a href="#results">ผลการทดลอง</a></li>
        <li><a href="#discussion">อภิปรายผลและข้อจำกัด</a></li><li><a href="#conclusion">สรุปผลและข้อเสนอแนะ</a></li>
        <li><a href="#references">เอกสารอ้างอิง</a></li>
      </ol><p><a href="#parameters">ภาคผนวก ก ค่าพารามิเตอร์</a><br>
      <a href="#image-1">ภาคผนวก ข ภาพผลลัพธ์และขั้นตอนการประมวลผล</a><br>
      <a href="#reproduction">ภาคผนวก ค แฟ้มข้อมูลและการทำซ้ำผลการทดลอง</a></p></nav>
    ''', 'abstract'))

    pages.append(section('1. บทนำ', '''
      <h3>1.1 ความเป็นมาและความสำคัญ</h3>
      <p>การตรวจนับผลไม้จากภาพถ่ายเป็นปัญหาที่เกี่ยวข้องกับการแยกวัตถุออกจากฉากหลัง
      ภาพต้นมะนาวมีความซับซ้อนจากใบไม้ที่มีสีใกล้เคียงผล ความแปรผันของแสงและเงา
      การสะท้อนแสงบนผิวเปลือก ตลอดจนการซ้อนทับและการบดบังบางส่วน
      การแบ่งส่วนภาพจากสีเพียงอย่างเดียวจึงอาจทำให้เกิดการนับใบไม้เป็นผลมะนาว
      การรวมหลายผลเป็นวัตถุเดียว หรือการไม่ตรวจพบผลที่ปรากฏเพียงบางส่วน</p>
      <h3>1.2 วัตถุประสงค์</h3>
      <ol><li>พัฒนากระบวนการตรวจหาและนับผลมะนาวจากภาพถ่ายด้วยเทคนิคการประมวลผลภาพแบบดั้งเดิม</li>
      <li>แสดงผลขั้นตอนกลางและกำกับหมายเลขวัตถุ เพื่อให้สามารถตรวจสอบข้อผิดพลาดรายตำแหน่งได้</li>
      <li>ประเมินผลการปรับปรุงต่อข้อผิดพลาดที่มีข้อมูลอ้างอิง และระบุข้อจำกัดของผลการทดลองอย่างชัดเจน</li></ol>
      <h3>1.3 ขอบเขตการศึกษา</h3>
      <p>ใช้ภาพถ่ายต้นมะนาว 4 ภาพที่จัดเก็บในโครงการ ตรวจนับเฉพาะผลที่มีส่วนปรากฏในภาพ
      ผลที่ถูกบดบังทั้งหมดอยู่นอกขอบเขต การกำหนดพารามิเตอร์ดำเนินการบนภาพชุดเดียวกับที่รายงานผล
      จึงถือเป็นผลการพัฒนาระบบบนชุดตัวอย่าง ไม่ใช่การประเมินกับชุดทดสอบอิสระ
      รายงานฉบับนี้แยกจำนวนวัตถุที่ระบบตรวจพบออกจากจำนวนผลมะนาวจริงที่ยังไม่ยืนยัน</p>
      <h3>1.4 ผลลัพธ์ของโครงงาน</h3>
      <p>ผลลัพธ์ประกอบด้วยโปรแกรมหลัก แฟ้มพารามิเตอร์ ภาพแสดงขั้นตอนการประมวลผล
      ภาพกำกับหมายเลขวัตถุ ตารางผลลัพธ์ แฟ้มรายละเอียดการตรวจพบ และชุดทดสอบข้อผิดพลาดที่ระบุไว้
      ภาพผลลัพธ์ปัจจุบันสร้างจากระบบอัตโนมัติ ส่วนข้อมูลตรวจทานด้วยบุคคลใช้เป็นข้อมูลอ้างอิงสำหรับพัฒนาและประเมินระบบเท่านั้น</p>
    ''', 'introduction'))

    pages.append(section('2. หลักการและวิธีดำเนินงาน', '''
      <p>กระบวนการหลักอ้างอิงชุดเครื่องมือการประมวลผลภาพที่จัดเก็บในโครงการ [1]
      และแนวทางการประมวลผลเชิงสัณฐานวิทยา การเติบโตของบริเวณ และการแปลงระยะทาง [2–4]
      โดยดำเนินการตามลำดับดังนี้</p>
      <div class="pipeline">ปรับภาพเรียบ → แปลงปริภูมิสี → แบ่งส่วนสี → ปรับหน้ากาก → แยกกลุ่มวัตถุ → คัดกรองและนับ</div>
      <h3>2.1 การเตรียมภาพและการแปลงปริภูมิสี</h3>
      <p>อ่านภาพสีและตรวจสอบขนาด ชนิดข้อมูล และช่วงค่าพิกเซล จากนั้นใช้ตัวกรองค่าเฉลี่ยแยกแต่ละช่องสี
      ผ่านฟังก์ชัน <code>color_smooth</code> เพื่อลดรายละเอียดขนาดเล็กก่อนแปลงเป็น HSI
      สำหรับค่าช่องสีที่ปรับให้อยู่ในช่วง 0–1 นิยามความเข้มและความอิ่มตัวของสีเป็น</p>
      <div class="equation">I = (R + G + B) / 3 &nbsp;&nbsp;&nbsp; S = 1 − 3 min(R, G, B) / (R + G + B)</div>
      <p>กรณีผลรวมช่องสีเป็นศูนย์ต้องจัดการเป็นกรณีพิเศษเพื่อหลีกเลี่ยงการหารด้วยศูนย์
      การปรับแกมมาดำเนินการกับช่องความเข้มด้วยความสัมพันธ์ <span class="math">I′ = I<sup>γ</sup></span>
      เมื่อ γ &lt; 1 ค่าความเข้มระดับต่ำจะสูงขึ้นในภาพที่ปรับแล้ว แต่ไม่สามารถกู้ข้อมูลวัตถุที่มองไม่เห็นในต้นฉบับได้</p>
      <h3>2.2 การแบ่งส่วนภาพจากข้อมูลสี</h3>
      <p>กำหนดช่วงมุมสีสำหรับสีเหลืองร่วมกับเกณฑ์ความอิ่มตัวและความเข้ม
      ฟังก์ชัน <code>segment_hsi</code> ใช้เกณฑ์ความอิ่มตัวแบบสัมพัทธ์ต่อค่าสูงสุดของภาพ
      และใช้เงื่อนไข R−B, G−B และ R/G เพิ่มเติมเพื่อลดบริเวณที่มีสีใกล้เคียงใบไม้
      ส่วนบริเวณแสงสะท้อนใช้การเติบโตจากจุดเริ่มต้นสีเหลืองไปยังหน้ากากสีที่ผ่อนปรนกว่า
      ด้วย <code>binary_propagation</code> [3] โดยกำหนดการเชื่อมต่อแบบ 8 ทิศทาง</p>
      <h3>2.3 การประมวลผลเชิงสัณฐานวิทยา</h3>
      <p>ใช้การเปิดเพื่อลดส่วนยื่นขนาดเล็ก และการปิดเพื่อเชื่อมรอยแยกแคบของหน้ากาก [2]
      การเติมรูภายในจำกัดตามขนาดของบริเวณแม่ เพื่อลดการเชื่อมช่องว่างระหว่างผลที่อยู่ใกล้กัน
      ขนาดเคอร์เนลและจำนวนพิกเซลที่ใช้เป็นเกณฑ์กำหนดไว้ในแฟ้มพารามิเตอร์</p>
      <h3>2.4 การแยกกลุ่มวัตถุ</h3>
      <p>คำนวณระยะทางของพิกเซลภายในวัตถุไปยังพื้นหลังด้วย <code>distanceTransform</code>
      แล้วหาจุดสูงสุดเฉพาะที่เพื่อใช้เป็นจุดเริ่มต้นการแบ่งบริเวณ แนวคิดดังกล่าวสัมพันธ์กับการแบ่งส่วนแบบวอเตอร์เชด [4]
      โปรแกรมนี้ใช้การกระจายบริเวณผ่านคิวลำดับความสำคัญที่พัฒนาขึ้นในโครงการ
      และใช้เกรเดียนต์ Sobel ร่วมกับบริเวณมืดภายในสำหรับกลุ่มที่อาจยังมีผลซ้อนทับ</p>
    ''', 'method'))

    pages.append(section('2. หลักการและวิธีดำเนินงาน (ต่อ)', '''
      <h3>2.5 การคัดกรองลักษณะบริเวณ</h3>
      <p>บริเวณที่ได้จากการแบ่งส่วนถูกประเมินด้วยพื้นที่ ความกลม ความทึบแน่นเชิงนูน
      และอัตราส่วนด้านของกรอบล้อมรอบ โดยนิยามตัวอธิบายหลักเป็น</p>
      <div class="equation">C = 4πA / P² &nbsp;&nbsp;&nbsp; Solidity = A / A<sub>hull</sub></div>
      <p>เมื่อ A เป็นพื้นที่ภายในเส้นรอบรูป P เป็นความยาวเส้นรอบรูป และ A<sub>hull</sub>
      เป็นพื้นที่ของเปลือกนูน ทั้งนี้ การคัดกรองขนาดของโปรแกรมใช้จำนวนพิกเซลในหน้ากาก
      ซึ่งอาจไม่เท่ากับพื้นที่ที่คำนวณจากเส้นรอบรูปโดยตรง
      เกณฑ์ของวัตถุขนาดเล็กกำหนดแยกจากเกณฑ์ทั่วไป เพื่อรองรับผลที่อยู่ไกลหรือปรากฏเพียงบางส่วน</p>
      <h3>2.6 การปรับปรุงการตรวจหาผลที่ถูกบดบังในภาพที่ 2</h3>
      <p>จากข้อมูลตรวจทานรายวัตถุ พบการนับใบไม้สองบริเวณ การรวมผลสองผลเป็นบริเวณเดียว
      และการไม่ตรวจพบผลที่ถูกใบไม้บดบัง จึงเพิ่มกลไกอัตโนมัติสามส่วน ได้แก่</p>
      <ol><li><strong>การตรวจสอบลักษณะความสว่างของบริเวณขนาดเล็ก:</strong>
      คำนวณสหสัมพันธ์ระหว่างระยะทางถึงขอบหน้ากากกับความเข้มของพิกเซล
      บริเวณที่มีค่าต่ำกว่าเกณฑ์จะถูกคัดออก วิธีนี้เป็นเกณฑ์เชิงประจักษ์และอาจได้รับผลจากทิศทางแสง</li>
      <li><strong>การค้นหาส่วนย่อยของกลุ่มขนาดใหญ่:</strong>
      รักษาจุดเริ่มต้นของแกนหลักจากแผนที่ระยะทาง แล้วค้นหาจุดเริ่มต้นเพิ่มเติมภายนอกรัศมีแกนหลัก
      หลังตัดแนวร่องเงาด้วย Sobel โดยตรวจสอบขนาดและความกระชับของบริเวณย่อยก่อนยอมรับการแยก</li>
      <li><strong>การกู้คืนส่วนเปลือกที่มีความสว่างสูง:</strong>
      สำหรับบริเวณขนาดเล็กที่ไม่ผ่านเกณฑ์ความทึบแน่นเชิงนูน
      แยกแกนที่มีความสว่างสูงออกจากพิกเซลมืดที่ติดอยู่ และยอมรับเฉพาะแกนที่มีขนาดและรูปร่างผ่านเงื่อนไข</li></ol>
      <p>กลไกดังกล่าวรับเฉพาะข้อมูลภาพและพารามิเตอร์ ไม่รับพิกัดอ้างอิง หมายเลขวัตถุเดิม
      หรือจำนวนเป้าหมายเข้าสู่ขั้นตอนตรวจหา พิกัดตรวจทานใช้เฉพาะการทดสอบภายนอกโปรแกรมตรวจหา</p>
      <h3>2.7 การตรวจหาผลสีเขียวและการแสดงผล</h3>
      <p>ผลสีเขียวใช้ช่วงสี รูปร่าง และสหสัมพันธ์ระหว่างระยะทางถึงขอบกับความเข้มช่องสีเขียวประกอบกัน
      เงื่อนไขนี้เป็นเกณฑ์ช่วยคัดกรอง มิใช่ข้อพิสูจน์ว่าวัตถุที่ผ่านทุกบริเวณเป็นผลมะนาว
      ภาพสุดท้ายแสดงเส้นขอบและหมายเลขจำนวนเต็มของวัตถุที่ผ่านเกณฑ์
      สำหรับภาพที่ 2 กำหนดการเรียงหมายเลขจากด้านบนลงด้านล่าง</p>
    ''', 'method-detail'))

    data_rows = []
    for m in metrics_list:
        info = m["inspection"]
        data_rows.append([labels[m["image"]], f'<code>{esc(m["image"])}</code>',
                          f'{info["cols_N"]} × {info["rows_M"]}', 'ภาพสี 8 บิตต่อช่อง'])
    pages.append(section('3. การออกแบบการทดลอง', '''
      <h3>3.1 ข้อมูลภาพ</h3>
      <p>ใช้ภาพที่จัดเก็บในโครงการจำนวน 4 ภาพ ความละเอียดในตารางที่ 1 อ่านจากแฟ้มภาพจริงผ่านข้อมูลผลการประมวลผล
      ไม่ใช้ความละเอียดที่ระบุในข้อความบรรยายเดิม</p>
      <p class="table-caption">ตารางที่ 1 รายการภาพที่ใช้ในการทดลอง</p>
      ''' + table(['รหัสภาพ', 'ชื่อแฟ้ม', 'กว้าง × สูง (พิกเซล)', 'ลักษณะข้อมูล'], data_rows, 'small') + '''
      <h3>3.2 การกำหนดค่าการทดลอง</h3>
      <p>เปรียบเทียบการใช้ชุดพารามิเตอร์เริ่มต้นร่วมกันกับชุดพารามิเตอร์ที่ปรับเฉพาะภาพ
      โดยใช้กระบวนการหลักเดียวกัน การปรับปรุงในภาพที่ 2 อาศัยข้อมูลตรวจทานจากภาพนั้น
      จึงต้องพิจารณาผลเป็นการประเมินบนข้อมูลที่ใช้พัฒนาระบบ ค่าพารามิเตอร์แสดงในภาคผนวก ก</p>
      <h3>3.3 วิธีตรวจสอบผล</h3>
      <p>รายงานจำนวนวัตถุที่ผ่านเกณฑ์และแยกผลสีเหลืองกับสีเขียว
      ตรวจสอบข้อผิดพลาดที่มีข้อมูลอ้างอิงในภาพที่ 2 ด้วยหน้ากากหมายเลขวัตถุ
      โดยกำหนดให้ผลที่ระบุแยกกันต้องได้หมายเลขต่างกัน และพิกเซลอ้างอิงของใบไม้ต้องไม่อยู่ในบริเวณที่ยอมรับ
      ชุดทดสอบยังตรวจสอบกรณีเลื่อนภาพ กลับภาพแนวนอน การคงอยู่ของกรอบวัตถุเดิม
      และจำนวนวัตถุในอีกสามภาพ</p>
      <p>ไม่มีข้อมูลตำแหน่งจริงครบทุกผลที่ตรวจสอบอย่างอิสระ
      จึงไม่คำนวณความคลาดเคลื่อนของจำนวนจริง ความเที่ยง การเรียกคืน และ F1
      จำนวนรวมที่ตรงกับค่าประมาณหรือข้อมูลรายงานจากบุคคลไม่ถือเป็นหลักฐานว่าตรวจพบทุกวัตถุอย่างถูกต้อง</p>
      <h3>3.4 สภาพแวดล้อมการประมวลผล</h3>
      ''' + table(['ซอฟต์แวร์', 'รุ่นที่ใช้สร้างรายงาน'], [
          ['Python', esc(platform.python_version())], ['OpenCV', esc(cv2.__version__)],
          ['NumPy', esc(np.__version__)], ['SciPy', esc(scipy.__version__)]], 'compact'), 'experiment'))

    result_rows = []
    for m in metrics_list:
        result_rows.append([labels[m["image"]], str(default_counts[m["image"]]), str(m["n_yellow"]),
                            str(m["n_green"]), f'<strong>{m["count"]}</strong>', 'ยังไม่ยืนยัน'])
    pages.append(section('4. ผลการทดลอง', '''
      <h3>4.1 ผลการตรวจนับบนภาพตัวอย่าง</h3>
      <p>ตารางที่ 2 เปรียบเทียบจำนวนวัตถุที่ตรวจพบเมื่อใช้พารามิเตอร์เริ่มต้นและพารามิเตอร์เฉพาะภาพ
      ตัวเลขเป็นผลของโปรแกรม ไม่ใช่จำนวนผลมะนาวจริงที่ยืนยันแล้ว</p>
      <p class="table-caption">ตารางที่ 2 ผลการตรวจนับจากระบบอัตโนมัติ</p>
      ''' + table(['ภาพ', 'ค่าเริ่มต้น', 'สีเหลือง', 'สีเขียว', 'รวมหลังปรับค่า', 'จำนวนจริง'], result_rows, 'numeric') + f'''
      <p>ระบบที่ปรับค่ารายภาพตรวจพบรวม {total} วัตถุ การเพิ่มหรือลดจำนวนเมื่อเทียบกับค่าเริ่มต้น
      สะท้อนการเปลี่ยนพฤติกรรมของเกณฑ์แบ่งส่วนและคัดกรอง แต่ยังไม่สามารถใช้สรุปว่าความแม่นยำสูงขึ้นทุกภาพได้</p>
      <h3>4.2 ลักษณะผลลัพธ์</h3>
      <p>ภาพที่ 1 มีวัตถุที่ระบบจำแนกเป็นผลสีเขียวร่วมกับผลสีเหลือง
      ภาพที่ 2 แสดงผลของการคัดออกใบไม้และการกู้คืนผลที่ปรากฏเพียงบางส่วน
      ภาพที่ 3 มีความท้าทายจากพื้นหลังสีอ่อนและแสงสะท้อน
      ส่วนภาพที่ 4 มีวัตถุจำนวนมากและความแตกต่างของขนาด
      ภาพผลลัพธ์อัตโนมัติพร้อมภาพขั้นตอนกลางของแต่ละภาพแสดงในภาคผนวก ข</p>
      <h3>4.3 สถานะการยืนยันผล</h3>
      <p>ค่าประมาณเดิมเก็บไว้เป็นข้อมูลประกอบเท่านั้น แฟ้มผลลัพธ์กำหนดจำนวนจริงเป็นค่าว่าง
      และไม่แสดงค่าความคลาดเคลื่อนเมื่อไม่มีข้อมูลอ้างอิงที่ยืนยันแล้ว
      การปรับปรุงภาพที่ 2 ประเมินจากข้อผิดพลาดรายตำแหน่งที่มีการตรวจทาน
      โดยไม่ขยายข้อสรุปเป็นความถูกต้องของทุกวัตถุในชุดข้อมูล</p>
    ''', 'results'))

    for index, check in enumerate(validations, 1):
        rows = []
        for case in check["cases"]:
            expectation = ('คัดบริเวณใบไม้ออกจากผลการนับ' if case['action'] == 'reject'
                           else 'ตรวจพบผลที่ระบุเป็นวัตถุแยกกัน')
            ids = ', '.join(str(v) if v else 'คัดออก' for v in case["automatic_ids"])
            rows.append([f'หมายเลขเดิม {case["source_id"]}', expectation, ids,
                         'ผ่าน' if case['passed'] else 'ไม่ผ่าน'])
        name = check["image"]
        pages.append(section('4. ผลการทดลอง (ต่อ)', f'''
          <h3>4.4 การตรวจสอบข้อผิดพลาดรายวัตถุใน{labels[name]}</h3>
          <p>ภาพที่ 1 แสดงผลอัตโนมัติปัจจุบันจำนวน {check['automatic_count']} วัตถุ
          ตำแหน่งและเส้นขอบทั้งหมดสร้างจากภาพและค่าพารามิเตอร์ ไม่มีการแก้ตำแหน่งด้วยมือในภาพผลลัพธ์นี้</p>
          ''' + picture(output_dir / Path(name).stem / '09_final_counted.jpg',
                        'ภาพที่ 1 ผลอัตโนมัติของภาพตัวอย่างที่ 2 หลังปรับปรุงกระบวนการ', 'validation-figure') + '''
          <p class="table-caption">ตารางที่ 3 ผลการตรวจสอบข้อผิดพลาดที่มีข้อมูลอ้างอิง</p>
          ''' + table(['บริเวณอ้างอิง', 'เงื่อนไขตรวจสอบ', 'หมายเลขปัจจุบัน', 'ผล'], rows, 'small') + '''
          <p class="note">หมายเลขเดิมใช้ระบุตำแหน่งในผลก่อนปรับปรุงเท่านั้น ส่วนหมายเลขปัจจุบันอ้างอิงภาพที่ 1
          การผ่านเงื่อนไขเป็นหลักฐานเฉพาะกรณีที่ตรวจสอบ ไม่ใช่อัตราความแม่นยำของภาพทั้งหมด</p>
        ''', f'validation-{index}'))

    stress_rows = [[labels[v['image']], str(s['brightness_multiplier']), str(s['count'])]
                   for v in validations for s in v['brightness_stress']]
    stress_table = ('''<p class="table-caption">ตารางที่ 4 จำนวนวัตถุเมื่อปรับความสว่างของภาพที่ 2</p>'''
                    + table(['ภาพ', 'ตัวคูณค่าพิกเซล', 'จำนวนที่ตรวจพบ'], stress_rows, 'numeric')) if stress_rows else ''
    pages.append(section('5. อภิปรายผลและข้อจำกัด', '''
      <h3>5.1 การประเมินรายวัตถุและการประเมินจากจำนวนรวม</h3>
      <p>กรณีภาพที่ 2 แสดงให้เห็นว่าจำนวนรวมเท่ากันอาจมีตำแหน่งตรวจพบต่างกัน
      ก่อนปรับปรุง การนับใบไม้สองบริเวณชดเชยกับการขาดหายของผลสองผล
      การตรวจสอบหลังปรับปรุงจึงพิจารณาหมายเลขวัตถุและตำแหน่งอ้างอิงร่วมกับจำนวนรวม
      การทดสอบคงกรอบของวัตถุอื่นช่วยตรวจสอบผลกระทบข้างเคียง แต่ไม่ยืนยันว่าวัตถุเหล่านั้นถูกจำแนกถูกต้องทั้งหมด</p>
      <h3>5.2 ความไวต่อแสงและพารามิเตอร์</h3>
      <p>การทดสอบความสว่างคูณค่าพิกเซลของต้นฉบับด้วยค่าที่กำหนดและจำกัดผลให้อยู่ในช่วง 0–255
      ผลในตารางที่ 4 แสดงว่าระบบยังไวต่อสภาพแสง แม้แก้ข้อผิดพลาดที่ระบุบนภาพต้นฉบับได้แล้ว</p>
      ''' + stress_table + '''
      <p>ความอิ่มตัวของ HSI คงเดิมภายใต้การคูณช่องสีทุกช่องด้วยสัดส่วนเดียวกันในแบบจำลองอุดมคติ
      แต่ภาพจริงมีการอิ่มตัวของสัญญาณ การเปลี่ยนสีของแสง และสัญญาณรบกวน
      อีกทั้งเกณฑ์ความต่างช่องสีและความเข้มยังขึ้นกับความสว่าง จึงไม่ควรอ้างว่าระบบไม่แปรผันต่อแสงทั้งหมด</p>
      <h3>5.3 ข้อจำกัดของข้อมูลและวิธีการ</h3>
      <p>ชุดข้อมูลมีเพียง 4 ภาพและใช้พารามิเตอร์เฉพาะภาพ จึงมีความเสี่ยงต่อการปรับค่าให้เข้ากับชุดตัวอย่าง
      เกณฑ์พื้นที่และระยะห่างเป็นหน่วยพิกเซล ทำให้ผลขึ้นกับขนาดภาพและระยะถ่าย
      ใบไม้ที่โค้งหรือมีลักษณะความสว่างคล้ายผลอาจผ่านเกณฑ์ ส่วนผลที่ถูกบดบังมากอาจไม่ผ่าน
      นอกจากนี้ยังไม่สามารถอนุมานจำนวนผลที่ถูกบดบังทั้งหมดหรือจำนวนผลทั้งต้นจากภาพมุมเดียวได้</p>
    ''', 'discussion'))

    pages.append(section('6. สรุปผลและข้อเสนอแนะ', f'''
      <h3>6.1 สรุปผลการดำเนินงาน</h3>
      <p>โครงงานได้พัฒนาระบบตรวจหาและนับผลมะนาวด้วยการประมวลผลภาพดิจิทัลแบบดั้งเดิม
      ซึ่งผสานข้อมูลสี ลักษณะบริเวณ และการแยกกลุ่มวัตถุ ระบบตรวจพบจำนวน {counts} วัตถุในภาพทั้งสี่ตามลำดับ
      การปรับปรุงภาพที่ 2 ผ่านเงื่อนไขตรวจสอบ {passed} จาก {checked} กรณีที่มีข้อมูลตรวจทาน
      โดยผลสุดท้ายได้จากกระบวนการอัตโนมัติ และไม่ใช้พิกัดอ้างอิงหรือจำนวนเป้าหมายในการตรวจหา</p>
      <p>ผลดังกล่าวสนับสนุนความสามารถในการแก้ไขข้อผิดพลาดเฉพาะกรณีบนข้อมูลพัฒนา
      ขณะที่การยืนยันสมรรถนะโดยรวมยังต้องอาศัยข้อมูลจำนวนจริงและการประเมินบนภาพชุดอิสระ</p>
      <h3>6.2 ข้อเสนอแนะสำหรับการพัฒนาต่อ</h3>
      <ol><li>จัดทำข้อมูลอ้างอิงรายผลโดยผู้ตรวจทานอิสระ และแยกกรณีที่เห็นชัดออกจากกรณีไม่แน่นอน</li>
      <li>แบ่งชุดพัฒนาและชุดทดสอบก่อนปรับพารามิเตอร์ และรายงานทั้งข้อผิดพลาดรายวัตถุและความคลาดเคลื่อนของจำนวน</li>
      <li>ปรับเกณฑ์พื้นที่และระยะทางให้สัมพันธ์กับขนาดผลที่ประมาณได้ แทนการใช้ค่าพิกเซลคงที่เพียงอย่างเดียว</li>
      <li>ทดสอบสภาพแสง ระดับการบดบัง ระยะถ่าย และความละเอียดที่หลากหลาย รวมถึงบันทึกกรณีที่ระบบล้มเหลว</li></ol>
    ''', 'conclusion'))

    pages.append(section('เอกสารอ้างอิง', '''
      <ol class="references">
      <li>ชุดเครื่องมือภายในโครงการ. <em>Digital Image Processing Toolkit และเอกสารสูตรประกอบ บทที่ 2–7.</em>
      แฟ้ม <code>digital-image-processing-skill/scripts/dip_toolkit.py</code> และ
      <code>digital-image-processing-skill/references/formulas_and_theory.md</code>.</li>
      <li>OpenCV. <em>Morphological Transformations.</em> เอกสารทางการ.
      <a href="https://docs.opencv.org/4.x/d9/d61/tutorial_py_morphological_ops.html">https://docs.opencv.org/4.x/d9/d61/tutorial_py_morphological_ops.html</a></li>
      <li>SciPy. <em>scipy.ndimage.binary_propagation.</em> เอกสารทางการ.
      <a href="https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.binary_propagation.html">https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.binary_propagation.html</a></li>
      <li>OpenCV. <em>Image Segmentation with Distance Transform and Watershed Algorithm.</em> เอกสารทางการ.
      <a href="https://docs.opencv.org/4.x/d2/dbd/tutorial_distance_transform.html">https://docs.opencv.org/4.x/d2/dbd/tutorial_distance_transform.html</a></li>
      </ol>
      <p class="note">เอกสารออนไลน์ตรวจสอบเมื่อวันที่ 21 พฤศจิกายน พ.ศ. 2569
      เอกสารดังกล่าวใช้ประกอบหลักการทั่วไป ส่วนพฤติกรรมของระบบและค่าผลการทดลองอ้างอิงจากซอร์สโค้ด
      และแฟ้มผลลัพธ์ภายในโครงการ ไม่มีการนำค่าประสิทธิภาพจากงานอื่นมาใช้แทนผลการทดลองของระบบนี้</p>
    ''', 'references'))

    parameter_groups = [
        ('การเตรียมภาพและการแบ่งส่วนสี', ['smooth_k','gamma','h_min_deg','h_max_deg','s_min','s_glare_min',
          'i_min','rb_diff','gb_diff','rg_ratio','s_shadow_min','h_shadow_max_deg','i_shadow_min','rg_shadow_ratio']),
        ('การปรับหน้ากากและการแยกวัตถุ', ['open_k','close_k','max_hole_fill_parent','min_peak_dist','min_dist_val',
          'single_max_area','sobel_split_thresh','frag_gap','frag_circ','frag_fill','frag_max','frag_ref_area']),
        ('การคัดกรองและการกู้คืนวัตถุ', ['min_area','max_area','min_circularity','min_solidity','max_aspect',
          'small_min_area','small_min_circularity','small_min_solidity','small_max_aspect','recover_occluded_lobes',
          'small_shading_max_area','small_shading_min_correlation','bright_fragment_min_area','bright_fragment_intensity',
          'number_top_to_bottom']),
    ]
    for group_index, (title, keys) in enumerate(parameter_groups, 1):
        rows = []
        for key in keys:
            default = config['default'].get(key)
            values = [m['params'].get(key) for m in metrics_list]
            if default is None and all(v is None for v in values):
                continue
            def show(v):
                if v is None:
                    return 'ไม่ระบุ'
                if isinstance(v, bool):
                    return 'เปิด' if v else 'ปิด'
                return esc(v)
            rows.append([f'<code>{esc(key)}</code>', show(default)] + [show(v) for v in values])
        pages.append(section(f'ภาคผนวก ก ค่าพารามิเตอร์ ({group_index}/{len(parameter_groups)})',
          f'<h3>{esc(title)}</h3><p>ตารางแสดงค่าที่ใช้จริงหลังรวมค่าเริ่มต้นกับค่ารายภาพ '
          'พื้นที่มีหน่วยพิกเซล ระยะทางมีหน่วยพิกเซล มุมสีมีหน่วยองศา และเกณฑ์ความเข้มที่ลงท้าย intensity อยู่ในช่วง 0–255 '
          'รายการที่ไม่ระบุใช้พฤติกรรมเริ่มต้นภายในฟังก์ชัน ไม่ตีความเป็นศูนย์</p>'
          + table(['พารามิเตอร์','ค่าเริ่มต้น'] + list(labels.values()), rows, 'parameters'),
          'parameters' if group_index == 1 else f'parameters-{group_index}'))

    stages = [('02_preprocessed_blur.jpg','การปรับภาพเรียบด้วยตัวกรองค่าเฉลี่ย'),
              ('03_hsv_mask.jpg','แผนภาพประกอบข้อมูล HSI และความเข้มที่ปรับแกมมา'),
              ('04_lab_mask.jpg','บริเวณเริ่มต้นจากข้อมูลสี'),
              ('05_combined_color_mask.jpg','หน้ากากสีหลังการเติบโตของบริเวณ'),
              ('06_morphological_mask.jpg','หน้ากากหลังประมวลผลเชิงสัณฐานวิทยา'),
              ('07_distance_transform_peaks.jpg','แผนที่ระยะทางและจุดเริ่มต้น'),
              ('08_watershed_segments.jpg','บริเวณหลังแยกกลุ่มวัตถุก่อนการคัดกรองสุดท้าย')]
    for i, m in enumerate(metrics_list, 1):
        folder = output_dir / Path(m['image']).stem
        info = m['inspection']
        figure_no = 2 + (i-1)*2
        body = (f'<p>แฟ้ม <code>{esc(m["image"])}</code> ขนาด {info["cols_N"]} × {info["rows_M"]} พิกเซล '
                f'ตรวจพบ {m["count"]} วัตถุ แบ่งเป็นสีเหลือง {m["n_yellow"]} วัตถุ และสีเขียว {m["n_green"]} วัตถุ</p>')
        body += picture(folder/'01_original.jpg', f'ภาพที่ {figure_no} ภาพต้นฉบับของภาพตัวอย่างที่ {i}', 'comparison-figure')
        body += picture(folder/'09_final_counted.jpg', f'ภาพที่ {figure_no+1} ผลตรวจหาอัตโนมัติของภาพตัวอย่างที่ {i}', 'comparison-figure')
        body += '<p class="note">เส้นขอบสีเขียวแสดงวัตถุที่จัดเป็นผลสีเหลือง ส่วนเส้นขอบสีม่วงแสดงวัตถุที่จัดเป็นผลสีเขียว หมายเลขเป็นรหัสวัตถุภายในภาพ</p>'
        pages.append(section(f'ภาคผนวก ข ผลการประมวลผลภาพที่ {i}', body, f'image-{i}'))
        cards = ''.join('<div class="diagnostic">'+picture(folder/fname, f'ขั้นตอนที่ {j}: {title}')+'</div>'
                        for j, (fname, title) in enumerate(stages, 2))
        pages.append(section(f'ภาคผนวก ข ขั้นตอนกลางของภาพที่ {i}',
          '<p>ภาพขั้นตอนกลางใช้ตรวจสอบการเปลี่ยนแปลงหน้ากากและการแยกวัตถุ '
          'ส่วนหมายเลขในภาพผลสุดท้ายอ้างอิงเฉพาะวัตถุที่ผ่านการคัดกรองแล้ว</p>'
          f'<div class="diagnostic-grid">{cards}</div>', f'stages-{i}'))

    pages.append(section('ภาคผนวก ค แฟ้มข้อมูลและการทำซ้ำผลการทดลอง', '''
      <p>ซอร์สโค้ดฉบับเต็มจัดเก็บเป็นแฟ้มประกอบโครงงาน เพื่อให้ตรวจสอบและนำกลับมาประมวลผลซ้ำได้
      รายงานไม่แทรกโค้ดทั้งโปรแกรมซึ่งจะทำให้เนื้อหาหลักและผลการทดลองแยกอ่านได้ยาก</p>
      ''' + table(['แฟ้ม', 'หน้าที่'], [
          ['<code>lemon_counter.py</code>','กระบวนการตรวจหาอัตโนมัติและบันทึกภาพผลลัพธ์'],
          ['<code>configs.json</code>','ค่าพารามิเตอร์เริ่มต้นและค่ารายภาพ'],
          ['<code>output/results.csv</code> และ <code>output/summary.json</code>','ตารางจำนวนและรายละเอียดผลการตรวจพบ'],
          ['<code>review_feedback.json</code>','ข้อมูลตรวจทานสำหรับการพัฒนาและประเมิน ไม่ใช้ระหว่างตรวจหา'],
          ['<code>validate_reference.py</code>','ตรวจสอบเงื่อนไขอ้างอิงและบันทึกผลการทดสอบความสว่าง'],
          ['<code>test_lemon_counter.py</code>','ชุดทดสอบการถดถอยของพฤติกรรมโปรแกรม'],
          ['<code>generate_report.py</code> และ <code>formal_report.py</code>','สร้างรายงานจากแฟ้มผลลัพธ์และตรวจสอบความสอดคล้องของข้อมูล'],
      ], 'small') + '''
      <h3>คำสั่งประมวลผลซ้ำ</h3>
      <pre>./venv/bin/python lemon_counter.py --all
./venv/bin/python validate_reference.py
./venv/bin/python -m unittest test_lemon_counter -v
./venv/bin/python generate_report.py</pre>
      <p>รันคำสั่งจากโฟลเดอร์โครงการ ผลลัพธ์รายงานอยู่ที่ <code>output/report.html</code>
      และ <code>Term_Project_Report.pdf</code> ข้อมูลตรวจสอบอ้างอิงผูกกับภาพและแฟ้มผลลัพธ์ด้วยค่าแฮช
      หากข้อมูลเปลี่ยนต้องประมวลผลและตรวจสอบใหม่ก่อนสร้างรายงาน</p>
    ''', 'reproduction'))

    return '''<!doctype html><html lang="th"><head><meta charset="utf-8">
    <title>รายงานโครงงาน: การตรวจหาและนับผลมะนาวด้วยการประมวลผลภาพดิจิทัล</title>
    <style>
    @page { size:A4; margin:18mm 20mm 19mm 22mm;
      @bottom-right {content:counter(page);font-family:"Thonburi",sans-serif;font-size:9pt;color:#555;} }
    @page:first { @bottom-right {content:none;} }
    *{box-sizing:border-box}body{margin:0;color:#20252b;font-family:"Thonburi","Sarabun",sans-serif;
      font-size:10.5pt;line-height:1.68}h1,h2,h3{color:#162b40;line-height:1.5;break-after:avoid}
    h1{font-size:23pt;font-weight:700;margin:12mm 0 8mm}h2{font-size:15pt;margin:0 0 6mm;
      border-bottom:1px solid #a2aeb8;padding-bottom:3mm}h3{font-size:11.5pt;margin:5mm 0 2mm}
    p{margin:2.4mm 0 3mm;text-align:justify}ol,ul{margin:2mm 0 4mm;padding-left:7mm}li{margin:1.5mm 0}
    a{color:#163b5c;text-decoration:none;overflow-wrap:anywhere}code{font-family:Menlo,monospace;font-size:8pt;overflow-wrap:anywhere}
    .sheet{break-before:page}.sheet:first-child{break-before:auto}.cover{min-height:255mm;text-align:center;position:relative;padding-top:37mm}
    .cover p{text-align:center}.cover-kicker{font-size:12pt;letter-spacing:.3pt}.english-title{font-size:12pt;line-height:1.7}
    .cover-rule{width:45mm;border-top:2px solid #284b63;margin:10mm auto}.cover-bottom{position:absolute;bottom:13mm;width:100%;font-size:10pt;line-height:1.8}
    .subheading{font-size:13pt;margin-top:8mm}.keywords{font-size:10pt}.pipeline,.equation{text-align:center;padding:4mm 2mm;
      margin:4mm 0;background:#f3f5f6;border:1px solid #d1d6db}.equation{font-family:Georgia,"Thonburi",serif;font-size:12pt}
    .note{font-size:9pt;color:#4b5560}.table-caption{font-size:9.5pt;margin-top:4mm;break-after:avoid}
    table{border-collapse:collapse;width:100%;margin:2mm 0 5mm;font-size:9.2pt;line-height:1.5;table-layout:auto}
    thead{display:table-header-group}tr{break-inside:avoid}th,td{border:1px solid #aeb6bd;padding:2mm;vertical-align:top}
    th{background:#edf1f4;font-weight:700;text-align:center}table.small{font-size:8.5pt}.numeric td{text-align:center}
    .compact{width:75%;margin-left:auto;margin-right:auto}.parameters{font-size:8.5pt}.parameters td:not(:first-child){text-align:center;white-space:nowrap}
    .parameters td:first-child{width:39%}.parameters code{font-size:7.7pt}figure{margin:3mm 0 4mm;text-align:center;break-inside:avoid}
    figure img{max-width:100%;object-fit:contain;display:block;margin:0 auto}figcaption{font-size:9pt;line-height:1.5;margin-top:2mm}
    .validation-figure img{height:83mm}.comparison-figure img{height:87mm}.diagnostic-grid{display:grid;
      grid-template-columns:1fr 1fr;gap:3mm 4mm}.diagnostic figure{margin:0}.diagnostic img{width:100%;height:41mm}
    .diagnostic figcaption{font-size:8pt;min-height:10mm;text-align:left}.references li{margin-bottom:6mm}
    pre{font-family:Menlo,monospace;font-size:8.3pt;line-height:1.7;padding:4mm;background:#f3f5f6;white-space:pre-wrap;overflow-wrap:anywhere}
    @media screen{body{background:#e8ebee}.sheet{max-width:210mm;min-height:297mm;padding:18mm 20mm 19mm 22mm;
      margin:10mm auto;background:white;box-shadow:0 1mm 4mm #bbc1c7}.cover{padding-top:55mm}.cover-bottom{left:0}}
    </style></head><body>''' + ''.join(pages) + '</body></html>'
