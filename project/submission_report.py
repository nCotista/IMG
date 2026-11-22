"""Concise assignment report with complete detector source in PDF appendices."""

import ast
import hashlib
import json
import math
from pathlib import Path

from bs4 import BeautifulSoup

from formal_report import esc, picture, section, table
from narrative_report import MEANINGS, build_narrative_html


def used_toolkit_source(root):
    path = root / "digital-image-processing-skill/scripts/dip_toolkit.py"
    text = path.read_text()
    tree = ast.parse(text)
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    used = {"inspect_image", "color_smooth", "rgb_to_hsi", "gamma_transform", "segment_hsi", "edge_detect_gradient"}
    while True:
        required = used | {call.func.id for name in used for call in ast.walk(functions[name])
                           if isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
                           and call.func.id in functions}
        if required == used:
            break
        used = required
    imports = [ast.get_source_segment(text, n) for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
    nodes = sorted((functions[name] for name in used), key=lambda n: n.lineno)
    return "\n".join(imports) + "\n\n" + "\n\n".join(ast.get_source_segment(text, n) for n in nodes) + "\n"


def build_submission_html(config, metrics, default_counts, output_dir):
    root, output = Path(__file__).resolve().parent, Path(output_dir)
    # Reuse the detailed report's settings, reference and trial provenance checks.
    detailed = BeautifulSoup(build_narrative_html(config, metrics, default_counts, output), "html.parser")
    css = detailed.style.get_text()
    members = json.loads((root / "report_members.json").read_text())["members"]
    if not 1 <= len(members) <= 2:
        raise ValueError("The assignment permits one or two members")
    check = json.loads((output / "automatic_validation.json").read_text())[0]
    history = json.loads((output / "report_trials/history.json").read_text())
    by_name = {m['image']: m for m in metrics}
    image2 = output / Path(check['image']).stem
    pages = []

    def gallery(items, caption, height=39):
        return (f'<div class="diagnostic-grid" data-image-height="{height}">' +
                ''.join(picture(path, label) for path, label in items) + '</div>' +
                f'<p class="figure-title">{esc(caption)}</p>')

    def four(filename, caption, height=43):
        return gallery([(output/Path(m['image']).stem/filename, f'ภาพที่ {i}')
                        for i, m in enumerate(metrics, 1)], caption, height)

    author = '<br>'.join(f'{esc(m["name"])} &nbsp; รหัสนิสิต {esc(m["student_id"])}' for m in members)
    pages.append(f'''<section class="sheet cover" id="cover"><div class="cover-kicker">รายงานโครงงาน</div>
      <h1>โปรแกรมนับจำนวนผลมะนาว<br>จากภาพต้นมะนาวด้วยการประมวลผลภาพ</h1>
      <p class="english-title">Classical Image Processing for Lemon Detection and Counting</p>
      <p class="authors"><strong>ผู้จัดทำ</strong><br>{author}</p>
      <div class="cover-bottom">รายงานตามข้อกำหนด Term Project<br>
      เนื้อหาหลัก · ค่าพารามิเตอร์ · ภาพขั้นตอน · ซอร์สโค้ด</div></section>''')

    pages.append(section('1. บทนำ วัตถุประสงค์ และภาพรวม', '''
      <p>โครงงานนี้พัฒนาโปรแกรมอ่านภาพต้นมะนาว ปรับแต่งภาพ และนับผลที่มีส่วนปรากฏในภาพ
      โดยเริ่มจากข้อมูลสี แล้วใช้รูปร่าง ระยะทางถึงขอบ และความสว่างประกอบการแยกผลออกจากใบและพื้นหลัง
      ภาพตัวอย่างมีทั้งผลสีเขียว แสงสะท้อน ผลในเงา ผลที่ซ้อนกัน และผลขนาดเล็กในพุ่มหนาแน่น</p>
      ''' + four('01_original.jpg', 'รูปที่ 1 ภาพต้นฉบับทั้งสี่ภาพ') + '''
      <p class="pipeline">อ่านภาพ → กรองค่าเฉลี่ย → HSI และแกมมา → หน้ากากสีและการเติบโตของบริเวณ →
      สัณฐานวิทยา → ระยะทางและ Sobel → รวม/แยกบริเวณ → คัดกรอง → นับและกำกับหมายเลข</p>
      <p>ใช้ฟังก์ชัน <code>process_lemon_image(image, params)</code> เดียวกันทุกภาพ
      ส่วน <code>resolve_params</code> เลือกและรวมเฉพาะค่าพารามิเตอร์ก่อนเรียกฟังก์ชันนี้
      ไม่มีการเลือกกระบวนวิธีจากชื่อภาพหรือใช้พิกัดเฉลยระหว่างตรวจหา
      ผู้ใช้เปลี่ยนค่ารายภาพใน <code>configs.json</code> ได้โดยไม่แก้ซอร์สโค้ดของกระบวนการหลัก</p>
      <p>รายงานนับเฉพาะวัตถุที่มองเห็นบางส่วนในภาพ ผลที่ถูกบังทั้งหมดอยู่นอกขอบเขต
      ยังไม่มีจำนวนจริงที่ตรวจทานอย่างอิสระครบทุกภาพ จึงแยกจำนวนที่ตรวจพบออกจากจำนวนจริง</p>
    ''', 'introduction'))

    pages.append(section('2. ขั้นตอนการประมวลผล: การเตรียมภาพและแบ่งส่วนสี', '''
      <h3>ขั้นตอนที่ 1 อ่านและตรวจสอบภาพ</h3>
      <p>ใช้ <code>cv2.imread</code> และ <code>dip.inspect_image</code> ตรวจขนาดและชนิดข้อมูล
      ประมวลผลที่ขนาดเดิม คือ 612×408, 557×359, 780×438 และ 1280×853 พิกเซลตามลำดับ
      จึงกำหนดเกณฑ์ขนาดตามลักษณะผลของแต่ละภาพ</p>
      <h3>ขั้นตอนที่ 2 กรองค่าเฉลี่ย และขั้นตอนที่ 3 แปลง HSI/ปรับแกมมา</h3>
      <p>ใช้ <code>dip.color_smooth</code> กรองแต่ละช่อง RGB ด้วยหน้าต่าง 3 หรือ 5 พิกเซล
      เพื่อลดรายละเอียดเล็กก่อนแยกสี แล้วใช้ <code>dip.rgb_to_hsi</code> แยก H, S และ I
      ปรับเฉพาะความเข้มด้วย <code>I′ = I<sup>γ</sup></code> เพื่อยกระดับส่วนมืด
      ค่านี้ช่วยการคัดเลือกพิกเซล แต่ไม่กู้คืนข้อมูลผลที่ถูกบดบังทั้งหมด</p>
      <h3>ขั้นตอนที่ 4 เมล็ดสีเหลือง และขั้นตอนที่ 5 ส่วนแสงสะท้อน/เงา</h3>
      <p>เลือกช่วง H ร่วมกับ S ความเข้ม และเกณฑ์ R−B, G−B, R/G
      จากนั้นขยายเมล็ดเข้าสู่หน้ากากแสงสะท้อนที่ผ่อนปรนด้วย <code>binary_propagation</code>
      ส่วนตรวจเงาใช้เกณฑ์แยกและหลีกเลี่ยงการเพิ่มขอบรอบบริเวณสว่างขนาดใหญ่
      เพื่อไม่ให้การลดเกณฑ์ทั้งภาพนำใบและพื้นหลังเข้ามามากเกินไป</p>
      ''' + gallery([(image2/'02_preprocessed_blur.jpg','ภาพที่ 2 หลังกรองค่าเฉลี่ย'),
                      (image2/'03_hsv_mask.jpg','ภาพรวม HSI/แกมมา'),
                      (image2/'04_lab_mask.jpg','เมล็ดสีและส่วนเงา'),
                      (image2/'05_combined_color_mask.jpg','หน้ากากหลังขยายบริเวณ')],
                     'รูปที่ 2 ตัวอย่างผลขั้นตอนที่ 2–5; ชื่อแฟ้ม hsv/lab เป็นชื่อเดิม แต่รุ่นนี้ใช้ HSI') + '''
      <p class="note">รายละเอียดความหมายและค่าครบทั้ง 42 รายการแสดงในภาคผนวก ก
      ภาพทุกขั้นของภาพทั้งสี่แสดงในภาคผนวก ข</p>
    ''', 'method-color'))

    tree1 = output / Path(metrics[0]['image']).stem
    pages.append(section('2. ขั้นตอนการประมวลผล: หน้ากากและการแยกกลุ่ม', '''
      <h3>ขั้นตอนที่ 6 ตรวจผลสีเขียว</h3>
      <p>เพิ่มส่วนตรวจสีเขียวก่อนรวมหน้ากาก โดยใช้ HSI ร่วมกับความกลม Solidity อัตราส่วนด้าน
      และสหสัมพันธ์ระหว่างระยะถึงขอบกับช่อง G เพื่อช่วยลดบริเวณใบ
      ขั้นตอนนี้ทำให้ผลสีเขียวในภาพที่ 1 เข้าสู่การนับด้วย</p>
      <h3>ขั้นตอนที่ 7 Opening, Closing และการเติมรู</h3>
      <p>ใช้เคอร์เนลรูปวงรีเปิดเพื่อลดจุดเล็กและส่วนบาง แล้วปิดเพื่อเชื่อมรอยแยกแคบ
      เติมรูเฉพาะบริเวณแม่ที่มีพื้นที่ไม่เกินเกณฑ์ เพื่อจำกัดการเติมช่องว่างระหว่างผลที่อยู่ใกล้กัน
      ภาพที่ 4 ใช้เคอร์เนลขนาดเล็กเพื่อจำกัดการสูญเสียส่วนของผลขนาดเล็ก</p>
      <h3>ขั้นตอนที่ 8 ระยะทาง เมล็ด และการแผ่บริเวณ</h3>
      <p>ใช้ <code>cv2.distanceTransform</code> หายอดเฉพาะที่ในหน้าต่าง 9×9 และลดเมล็ดที่อยู่ใกล้กัน
      บริเวณที่มีขนาดและรูปร่างเหมือนผลเดี่ยวได้รับการป้องกันไม่ให้แยกโดยไม่จำเป็น
      ส่วนกลุ่มใหญ่ใช้การแผ่บริเวณจากเมล็ดด้วยคิวลำดับความสำคัญตามแนวคิดวอเตอร์เชด
      และตรวจร่องมืดด้วย Sobel สำหรับส่วนย่อยที่ยังมีลักษณะรวมหลายผล</p>
      ''' + gallery([(tree1/'11_green_fruit_mask.jpg','หน้ากากผลสีเขียวของภาพที่ 1'),
                      (image2/'06_morphological_mask.jpg','หน้ากากหลังสัณฐานวิทยา'),
                      (image2/'07_distance_transform_peaks.jpg','ระยะทางและจุดเริ่มต้น'),
                      (image2/'08_watershed_segments.jpg','ผลแบ่งกลุ่มก่อนคัดกรองสุดท้าย')],
                     'รูปที่ 3 ตัวอย่างผลขั้นตอนที่ 6–8') + '''
      <p class="note">ฟังก์ชันเครื่องมือที่ถูกเรียกใช้แสดงในภาคผนวก ค พร้อมซอร์สโปรแกรมหลักฉบับเต็ม</p>
    ''', 'method-separation'))

    pages.append(section('2. ขั้นตอนการประมวลผล: การคัดกรองและการนับ', '''
      <h3>ขั้นตอนที่ 9 รวมชิ้นส่วนและกู้คืนส่วนย่อยของกลุ่ม</h3>
      <p>ผลที่ถูกใบพาดอาจแตกเป็นหลายส่วน จึงรวมเฉพาะชิ้นส่วนที่ระยะห่าง ขนาดเปลือกนูน
      ความกลม และสัดส่วนเติมเต็มผ่านเงื่อนไข โดยไม่ย้อนรวมส่วนที่เกิดจากการแยกในองค์ประกอบเดิม
      สำหรับกลุ่มขนาดใหญ่ที่เปิด <code>recover_occluded_lobes</code>
      โปรแกรมรักษาเมล็ดของแกนหลัก แล้วค้นหาเมล็ดรองภายนอกแกนหลักหลังตรวจร่องเงา</p>
      <h3>ขั้นตอนที่ 10 รูปร่างและความสว่าง</h3>
      <p>ตรวจจำนวนพิกเซล พื้นที่เส้นรอบรูป ความกลม <code>C=4πA/P²</code>
      <code>Solidity=A/A_hull</code> และอัตราส่วนด้าน
      วัตถุเล็กมีเกณฑ์แยกที่เข้มงวดขึ้น ในภาพที่ 2 เพิ่มการตรวจสหสัมพันธ์ระยะถึงขอบกับความเข้ม
      และกู้คืนแกนสว่างขนาดเล็กจากบริเวณผิดรูปที่มีพิกเซลใบติดอยู่
      กฎเหล่านี้คำนวณจากภาพ ไม่ใช้การเพิ่มจุดตรวจพบด้วยมือ</p>
      <h3>ขั้นตอนที่ 11 นับและกำกับหมายเลข</h3>
      <p>แต่ละบริเวณที่ผ่านเกณฑ์นับเป็นหนึ่งวัตถุ กำกับด้วยหมายเลขจำนวนเต็ม
      แยกสีเหลืองกับสีเขียว และส่งออกภาพ ตาราง CSV และรายละเอียด JSON
      ภาพที่ 2 เรียงหมายเลขจากบนลงล่างเพื่อให้ตรวจตำแหน่งได้ง่าย</p>
      ''' + gallery([(image2/'10_shape_filter_keep_reject.jpg','ภาพที่ 2: รับสีน้ำเงิน/ม่วง ปฏิเสธสีแดง'),
                      (image2/'09_final_counted.jpg','ภาพที่ 2: ผลอัตโนมัติ 26 วัตถุ')],
                     'รูปที่ 4 การคัดกรองและผลสุดท้ายของภาพที่ 2', height=62) + '''
      <p>ทุกภาพเรียกกระบวนการเดียวกัน โดยเปิด/ปิดส่วนเสริมและปรับเกณฑ์ผ่านค่าที่ระบุในตารางพารามิเตอร์
      ไม่เพิ่มเงื่อนไขพิกัดหรือชื่อภาพในฟังก์ชันตรวจหา</p>
    ''', 'method-count'))

    result_rows = [[str(i),str(default_counts[m['image']]),str(m['n_yellow']),str(m['n_green']),str(m['count'])]
                   for i,m in enumerate(metrics,1)]
    counts = ', '.join(str(m['count']) for m in metrics)
    pages.append(section('3. ผลการทดลอง', '''
      <p>ตารางที่ 1 แสดงจำนวนที่โปรแกรมตรวจพบ ไม่ใช่จำนวนจริงที่ยืนยันแล้ว
      ชุดค่าเริ่มต้นใช้ร่วมกันทุกภาพ ส่วนชุดค่ารายภาพเป็นค่าหลังปรับบนภาพชุดพัฒนาเดียวกัน</p>
      <p class="table-caption">ตารางที่ 1 ผลการนับอัตโนมัติ</p>
      ''' + table(['ภาพ','ค่าเริ่มต้น','สีเหลือง','สีเขียว','ค่ารายภาพ: รวม'],result_rows,'numeric') +
      four('09_final_counted.jpg','รูปที่ 5 ผลตรวจหาอัตโนมัติทั้งสี่ภาพ',height=41) + f'''
      <p>ค่ารายภาพให้ผล {counts} วัตถุ รวม {sum(m['count'] for m in metrics)} วัตถุ
      การเปลี่ยนจำนวนเพียงอย่างเดียวไม่ยืนยันความถูกต้อง จึงตรวจข้อผิดพลาดรายตำแหน่งในภาพที่ 2 เพิ่มเติม
      จำนวนจริงยังเป็นค่าว่างและไม่คำนวณค่าความคลาดเคลื่อนหรือ F1 เมื่อไม่มีเฉลยอิสระครบตามที่ต้องใช้</p>
    ''','results'))

    trials = [[r['label'],str(r['count']),
               {'baseline':'ยังมีใบสองบริเวณและผลขาดหายสองผล',
                'color_gate':'ตัดใบเดิม 19 แต่ข้อผิดพลาดอื่นยังไม่ครบ',
                'aggressive_split':'ผลเดี่ยวถูกแบ่งเป็นหลายบริเวณ'}[r['key']]] for r in history['trials']]
    cases = [[str(c['source_id']),
              'คัดใบออก' if c['action']=='reject' else 'ผลอ้างอิงต้องแยกกัน',
              ', '.join(str(v) if v else 'คัดออก' for v in c['automatic_ids']),
              'ผ่าน' if c['passed'] else 'ไม่ผ่าน'] for c in check['cases']]
    pages.append(section('4. สิ่งที่ทดลอง ปัญหาที่พบ และการปรับปรุง', '''
      <p>ก่อนปรับปรุง ภาพที่ 2 นับได้ 26 แต่หมายเลขเดิม 19 และ 26 อยู่บนใบ
      กลุ่มเดิม 15 รวมสองผล และมีผลอีกผลเหนือบริเวณเดิม 22 ที่ไม่ถูกนับ
      จึงลองเพิ่ม R/G เป็น 1.16 และลองลดระยะห่างเมล็ดเป็น 12 ค่าระยะต่ำสุดเป็น 4 และเกณฑ์ผลเดี่ยวเป็น 1600
      การทำซ้ำกับซอร์สก่อนปรับปรุงให้ผลดังตารางที่ 2</p>
      <p class="table-caption">ตารางที่ 2 บันทึกการทดลองระหว่างพัฒนา</p>
      ''' + table(['สิ่งที่ทดลอง','นับได้','สิ่งที่พบจากการตรวจภาพ'],trials,'small') + '''
      <p>จึงไม่เลือกค่าจากจำนวนรวมเพียงอย่างเดียว แต่แยกแก้ด้วยการตรวจความสว่างของวัตถุเล็ก
      การรักษาแกนหลักของผล และการกู้คืนแกนสว่าง หลังปรับปรุงยังนับได้ 26
      แต่ใบสองบริเวณถูกคัดออกและผลสองผลที่ขาดหายได้รับการตรวจพบอัตโนมัติ</p>
      <p class="table-caption">ตารางที่ 3 ผลตรวจสอบกรณีอ้างอิงหลังปรับปรุง</p>
      ''' + table(['หมายเลขเดิม','เงื่อนไข','หมายเลขปัจจุบัน','ผล'],cases,'small') + '''
      <p>ชุดทดสอบตรวจการแยกผลและปฏิเสธใบ รวมทั้งการเลื่อนภาพ การกลับภาพแนวนอน
      การคงกรอบของวัตถุอื่น และจำนวนของอีกสามภาพ ส่วนพิกัดเฉลยอ่านโดยตัวประเมินภายนอก
      ไม่ถูกอ่านระหว่าง <code>process_lemon_image</code> ทำงาน</p>
      <p>ข้อจำกัดที่พบคือเมื่อคูณความสว่างภาพที่ 2 ด้วย 0.9 และ 1.1 ผลเปลี่ยนเป็น 25 และ 28
      จึงยังไม่อ้างความไม่แปรผันต่อแสงหรือความแม่นยำ 100% และต้องทดสอบกับภาพชุดอิสระเพิ่มเติม</p>
    ''','development'))

    criteria = [
        ['สมาชิกกลุ่ม 1–2 คน',f'ระบุผู้จัดทำ {len(members)} คนบนหน้าปก'],
        ['อ่านและปรับแต่งภาพเพื่อนับผล','อธิบายกระบวนการ 11 ขั้นในหัวข้อที่ 2 และแสดงผลในหัวข้อที่ 3'],
        ['รายงานสั้น อธิบายขั้นตอนและพารามิเตอร์','เนื้อหาหลักแยกจากภาคผนวก; ภาคผนวก ก มีความหมายและค่าทุกพารามิเตอร์'],
        ['ภาพผลลัพธ์แต่ละขั้น','ตัวอย่างในเนื้อหาหลักและภาพครบทุกภาพในภาคผนวก ข'],
        ['รายงาน PDF พร้อมซอร์สโค้ด','โค้ดหลักเต็มและค่าตั้งต้นในภาคผนวก ค; แฟ้มต้นฉบับพร้อมรันในชุดส่งงาน'],
        ['ใช้โปรแกรมเดียว ปรับเฉพาะพารามิเตอร์','ใช้ process_lemon_image ร่วมกัน; เปลี่ยนค่าที่ configs.json'],
    ]
    pages.append(section('5. สรุปและการจัดเตรียมงานตามข้อกำหนด', '''
      <p>ระบบใช้กระบวนการเดียวกับภาพทั้งสี่และแก้กรณีอ้างอิงในภาพที่ 2 ได้แล้ว
      แต่ยังใช้การปรับค่ารายภาพและไม่มีเฉลยอิสระครบทุกผล
      งานต่อไปควรจัดทำตำแหน่งอ้างอิงรายผล แยกชุดพัฒนากับชุดทดสอบ และปรับเกณฑ์ขนาดให้สัมพันธ์กับขนาดผลที่ประมาณได้</p>
      ''' + table(['ข้อกำหนดจากใบงาน','ตำแหน่งหลักฐาน/สิ่งที่จัดเตรียม'],criteria,'small') + '''
      <h3>แฟ้มสำหรับส่งและการเรียกใช้</h3>
      <p>ชุดส่งงานประกอบด้วย PDF ซอร์สโค้ดและไฟล์พารามิเตอร์ ภาพต้นฉบับ ผลลัพธ์ และคำแนะนำ
      ผู้จัดทำนำชุดนี้ส่งผ่าน MyCourseVille ตามช่องทางของรายวิชา</p>
      <pre>python -m pip install -r requirements.txt
python lemon_counter.py --all
python validate_reference.py
python -m unittest test_lemon_counter -v</pre>
      <h3>เอกสารประกอบหลักการ</h3>
      <p class="note">[1] ชุดเครื่องมือ dip_toolkit.py และ formulas_and_theory.md ภายในโครงการ<br>
      [2] OpenCV, <a href="https://docs.opencv.org/4.x/d9/d61/tutorial_py_morphological_ops.html">Morphological Transformations</a><br>
      [3] SciPy, <a href="https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.binary_propagation.html">binary_propagation</a><br>
      [4] OpenCV, <a href="https://docs.opencv.org/4.x/d2/dbd/tutorial_distance_transform.html">Distance Transform and Watershed</a></p>
    ''','requirements'))

    groups = [
        ('การเตรียมภาพและสี',['smooth_k','gamma','h_min_deg','h_max_deg','s_min','i_min','rb_diff','gb_diff',
                              'rg_ratio','s_glare_min','s_shadow_min','h_shadow_max_deg','i_shadow_min','rg_shadow_ratio']),
        ('หน้ากากและการแยก/รวม',['detect_green_fruit','open_k','close_k','max_hole_fill_parent','min_peak_dist','min_dist_val','single_max_area',
                                'sobel_split_thresh','frag_gap','frag_circ','frag_fill','frag_max','frag_ref_area','recover_occluded_lobes']),
        ('การคัดกรองและแสดงผล',['min_area','max_area','min_circularity','min_solidity','max_aspect','small_min_area',
                               'small_min_circularity','small_min_solidity','small_max_aspect','small_shading_max_area',
                               'small_shading_min_correlation','bright_fragment_min_area','bright_fragment_intensity','number_top_to_bottom']),
    ]
    for i,(title,keys) in enumerate(groups,1):
        rows=[]
        def display(value):
            return 'อัตโนมัติ' if value is None else ('เปิด' if value else 'ปิด') if isinstance(value,bool) else esc(value)
        for key in keys:
            default=config['default'].get(key)
            cells=[f'<td><code>{esc(key).replace("_", "_\u200b")}</code></td>',f'<td>{esc(MEANINGS[key])}</td>',f'<td>{display(default)}</td>']
            for m in metrics:
                value=m['params'].get(key)
                cls=' class="changed"' if value!=default else ''
                cells.append(f'<td{cls}>{display(value)}</td>')
            rows.append('<tr>'+''.join(cells)+'</tr>')
        headers=['พารามิเตอร์','ความหมาย','เริ่มต้น']+[f'ภาพ {j}' for j in range(1,5)]
        markup='<table class="parameter-explanation"><thead><tr>'+''.join(f'<th>{h}</th>' for h in headers)+'</tr></thead><tbody>'+''.join(rows)+'</tbody></table>'
        pages.append(section(f'ภาคผนวก ก ค่าพารามิเตอร์ ({i}/3)',f'<h3>{title}</h3><p class="note">ช่องแรเงาต่างจากค่าเริ่มต้น พื้นที่และระยะเป็นพิกเซล มุมสีเป็นองศา '
          'อัตโนมัติหมายถึงใช้ค่าคำนวณภายใน ไม่ใช่ศูนย์ ค่าทั้งหมดรวมอยู่ใน configs.json และ parameters.csv</p>'+markup,f'parameters-{i}'))

    constants = [
        ['segment_hsi','S > s_min × max(S); H ใช้สเกล 0–360 องศา'],
        ['ส่วนแสงสะท้อน','ขยายช่วง H จากค่าหลัก −8/+12 ภายใน 10–72; I≥155, R≥175, G≥145, R≥0.90G, G−B≥30'],
        ['ส่วนเงา','ระยะเว้นรอบส่วนสว่าง: เคอร์เนล 7×7; Closing ส่วนเงา 5×5; C≥0.42, Solidity≥0.72'],
        ['ผลสีเขียว','H 75–125; G−R≥40; G−B≥55; G≥105; C≥0.65; Solidity≥0.90; aspect≤1.35; corr≥0.40'],
        ['ขนาดผลสีเขียว','พื้นที่เส้นรอบรูป≥max(400,min_area); Opening 5×5 และ Closing 9×9'],
        ['เมล็ด/ระยะทาง','หน้าต่างยอด 9×9; Gaussian 5×5; ค่าคงที่การตัดเศษแสดงครบใน find_valid_peaks'],
        ['กู้คืนผลด้านหลัง','Sobel≥110, I≤185, ระยะดิบ≥4.5; ยอดรอง≥max(4.5,0.25r), ระยะจากแกนหลัก>1.2r; aspect≤2, Solidity≥0.70'],
        ['แกนสว่างขนาดเล็ก','Closing 3×3; C≥0.40; Solidity≥0.70; aspect≤2.2; เกณฑ์ขนาดและความเข้มอยู่ในตาราง'],
    ]
    pages.append(section('ภาคผนวก ก เงื่อนไขคงที่ภายในโปรแกรม',
      '<p>ตารางก่อนหน้าแสดงค่าปรับได้ครบ 42 รายการ ตารางนี้สรุปค่าคงที่สำคัญเพิ่มเติม '
      'สมการ เงื่อนไขย่อย และค่าทั้งหมดที่ใช้จริงตรวจสอบได้จากซอร์สโค้ดเต็มในภาคผนวก ค</p>'+
      table(['ส่วนของโปรแกรม','เงื่อนไขคงที่สำคัญ'],constants,'small'),'constants'))

    for i,m in enumerate(metrics,1):
        folder=output/Path(m['image']).stem
        content=f'<p>ภาพที่ {i}: <code>{esc(m["image"])}</code> ตรวจพบ {m["count"]} วัตถุ '
        content+='แผง 1–9 แสดงต้นฉบับ การกรอง ข้อมูลสี เมล็ดสี หน้ากาก ระยะทาง การแบ่งบริเวณ และผลสุดท้ายตามลำดับ</p>'
        content+=picture(folder/'pipeline_montage.jpg',f'รูป ข.{i} ภาพครบทุกขั้นของภาพที่ {i}','montage-figure')
        content+=gallery([(folder/'10_shape_filter_keep_reject.jpg','ภาพตรวจการรับ/ปฏิเสธบริเวณ'),
                          (folder/'11_green_fruit_mask.jpg','หน้ากากผลสีเขียว')], 'ผลวินิจฉัยเพิ่มเติม',height=38)
        pages.append(section(f'ภาคผนวก ข ภาพขั้นตอนครบทั้งชุด: ภาพที่ {i}',content,f'pipeline-{i}'))

    sources=[('lemon_counter.py',(root/'lemon_counter.py').read_text(),'โปรแกรมตรวจหาและนับฉบับเต็ม'),
             ('configs.json',(root/'configs.json').read_text(),'ค่าพารามิเตอร์และข้อมูลประกอบฉบับเต็ม'),
             ('dip_toolkit.py — used functions',used_toolkit_source(root),'ฟังก์ชันเครื่องมือที่ถูกเรียกใช้ รวมฟังก์ชันที่เรียกต่อ')]
    for file_index,(name,source,description) in enumerate(sources,1):
        lines=source.splitlines(keepends=True)
        for chunk_index,start in enumerate(range(0,len(lines),56),1):
            code=''.join(lines[start:start+56])
            info=(f'<p class="note">{esc(description)} · ส่วนที่ {chunk_index}/{math.ceil(len(lines)/56)} '
                  f'· บรรทัด {start+1}–{min(start+56,len(lines))}</p>')
            if chunk_index==1:
                digest=hashlib.sha256(source.encode()).hexdigest()
                info+=f'<p class="source-digest">SHA-256: {digest}</p>'
                if file_index==3:
                    info+='<p class="note">ส่วนนี้แสดงนิยามที่ใช้จริงจาก toolkit ตามลำดับในแฟ้ม; ไฟล์ toolkit ฉบับเต็มแนบใน ZIP เพื่อให้ import ได้โดยตรง</p>'
            pages.append(section(f'ภาคผนวก ค.{file_index} {esc(name)}',info+
              f'<pre class="source-code" data-source-file="{esc(name)}" data-start="{start+1}">{esc(code)}</pre>',
              f'source-{file_index}-{chunk_index}','source-page'))

    css+='''
      .authors{text-align:center;margin-top:20mm;line-height:2}.montage-figure img{height:135mm;width:100%}
      .diagnostic-grid[data-image-height="39"] img{height:39mm}.diagnostic-grid[data-image-height="41"] img{height:41mm}
      .diagnostic-grid[data-image-height="38"] img{height:38mm}.diagnostic-grid[data-image-height="62"] img{height:62mm}
      .source-code{font-family:Menlo,monospace;font-size:7.2pt;line-height:1.22;padding:2mm;
      white-space:pre-wrap;overflow-wrap:anywhere;word-break:normal;background:#f6f6f6;tab-size:4}
      .source-page h2{font-size:11pt}.source-page .note{font-size:8pt;margin:1mm 0}
      .source-digest{font-family:Menlo,monospace;font-size:6.5pt;overflow-wrap:anywhere;margin:1mm 0}
      .parameter-explanation{font-size:7.7pt;line-height:1.35}.parameter-explanation th,.parameter-explanation td{padding:1.3mm}
    '''
    author_text='; '.join(m['name'] for m in members)
    return '<!doctype html><html lang="th"><head><meta charset="utf-8"><meta name="author" content="'+esc(author_text)+'">'+\
      '<title>รายงานโครงงานนับผลมะนาว พร้อมซอร์สโค้ด</title><style>'+css+'</style></head><body class="narrative submission">'+''.join(pages)+'</body></html>'
