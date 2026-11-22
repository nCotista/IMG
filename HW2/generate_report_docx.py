"""Script to generate a comprehensive Thai DOCX report for HW2 Image Enhancement.
"""

import os
import sys
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def create_report():
    doc = Document()

    # Configure Margins (1 inch all around)
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    # Palette
    COLOR_PRIMARY = RGBColor(0, 51, 102)     # Deep Navy
    COLOR_SECONDARY = RGBColor(70, 80, 95)   # Slate
    COLOR_TEXT = RGBColor(34, 34, 34)        # Charcoal Body Text
    COLOR_ACCENT = RGBColor(180, 40, 40)     # Muted Red for highlights
    HEX_PRIMARY = "003366"
    HEX_LIGHT_BG = "F4F6F9"
    HEX_CODE_BG = "F8F9FA"
    HEX_BORDER = "CCCCCC"

    # Base Styles
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'TH Sarabun New'
    normal_style.font.size = Pt(12)
    normal_style.font.color.rgb = COLOR_TEXT

    def set_run_font(run, name="TH Sarabun New", size=12, bold=False, italic=False, color=COLOR_TEXT):
        run.font.name = name
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = color
        # Ensure complex script (Thai) font is also set
        rPr = run._r.get_or_add_rPr()
        rFonts = rPr.get_or_add_rFonts()
        rFonts.set(qn('w:cs'), name)
        rFonts.set(qn('w:eastAsia'), name)

    def add_title(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(text)
        set_run_font(run, name="TH Sarabun New", size=24, bold=True, color=COLOR_PRIMARY)

    def add_subtitle(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(16)
        run = p.add_run(text)
        set_run_font(run, name="TH Sarabun New", size=14, bold=False, color=COLOR_SECONDARY)

    def add_heading_1(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        set_run_font(run, name="TH Sarabun New", size=16, bold=True, color=COLOR_PRIMARY)
        # Add bottom accent line
        pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="12" w:space="4" w:color="{HEX_PRIMARY}"/></w:pBdr>')
        p._p.get_or_add_pPr().append(pBdr)

    def add_heading_2(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        set_run_font(run, name="TH Sarabun New", size=13.5, bold=True, color=COLOR_SECONDARY)

    def add_heading_3(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        set_run_font(run, name="TH Sarabun New", size=12, bold=True, color=COLOR_TEXT)

    def add_body_p(text, bold_prefix=None, space_after=4):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = 1.15
        if bold_prefix:
            run_b = p.add_run(bold_prefix)
            set_run_font(run_b, name="TH Sarabun New", size=12, bold=True, color=COLOR_TEXT)
        run = p.add_run(text)
        set_run_font(run, name="TH Sarabun New", size=12, bold=False, color=COLOR_TEXT)
        return p

    def add_bullet(text, bold_prefix=None):
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.15
        if bold_prefix:
            run_b = p.add_run(bold_prefix)
            set_run_font(run_b, name="TH Sarabun New", size=12, bold=True, color=COLOR_TEXT)
        run = p.add_run(text)
        set_run_font(run, name="TH Sarabun New", size=12, bold=False, color=COLOR_TEXT)

    def set_cell_background(cell, fill_hex):
        tcPr = cell._tc.get_or_add_tcPr()
        shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
        tcPr.append(shd)

    def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
        tcPr = cell._tc.get_or_add_tcPr()
        tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/><w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/></w:tcMar>')
        tcPr.append(tcMar)

    def add_callout(text, bold_title="ข้อสังเกตสำคัญ: "):
        tbl = doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = tbl.cell(0, 0)
        set_cell_background(cell, HEX_LIGHT_BG)
        set_cell_margins(cell, top=120, bottom=120, left=180, right=180)
        
        tcPr = cell._tc.get_or_add_tcPr()
        borders = parse_xml(f'<w:tcBorders {nsdecls("w")}><w:left w:val="single" w:sz="24" w:space="0" w:color="{HEX_PRIMARY}"/><w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/></w:tcBorders>')
        tcPr.append(borders)
        
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.15
        
        run_t = p.add_run(bold_title)
        set_run_font(run_t, name="TH Sarabun New", size=11.5, bold=True, color=COLOR_PRIMARY)
        
        run_m = p.add_run(text)
        set_run_font(run_m, name="TH Sarabun New", size=11.5, bold=False, color=COLOR_TEXT)
        
        p_sp = doc.add_paragraph()
        p_sp.paragraph_format.space_before = Pt(0)
        p_sp.paragraph_format.space_after = Pt(4)

    def add_image_with_caption(img_path, caption_text, width_inches=5.8):
        if not os.path.exists(img_path):
            add_body_p(f"[ไม่พบไฟล์ภาพ: {img_path}]")
            return
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(6)
        p_img.paragraph_format.space_after = Pt(2)
        run_img = p_img.add_run()
        run_img.add_picture(img_path, width=Inches(width_inches))
        
        p_cap = doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.space_before = Pt(0)
        p_cap.paragraph_format.space_after = Pt(8)
        run_cap = p_cap.add_run(caption_text)
        set_run_font(run_cap, name="TH Sarabun New", size=10.5, bold=False, italic=True, color=COLOR_SECONDARY)

    def add_code_block(code_text):
        tbl = doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = tbl.cell(0, 0)
        set_cell_background(cell, HEX_CODE_BG)
        set_cell_margins(cell, top=100, bottom=100, left=140, right=140)
        
        tcPr = cell._tc.get_or_add_tcPr()
        borders = parse_xml(f'<w:tcBorders {nsdecls("w")}><w:left w:val="single" w:sz="18" w:space="0" w:color="{HEX_PRIMARY}"/><w:top w:val="single" w:sz="4" w:space="0" w:color="{HEX_BORDER}"/><w:right w:val="single" w:sz="4" w:space="0" w:color="{HEX_BORDER}"/><w:bottom w:val="single" w:sz="4" w:space="0" w:color="{HEX_BORDER}"/></w:tcBorders>')
        tcPr.append(borders)
        
        lines = code_text.strip().split('\n')
        for i, line in enumerate(lines):
            if i == 0:
                p = cell.paragraphs[0]
            else:
                p = cell.add_paragraph()
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(line)
            run.font.name = "Consolas"
            run.font.size = Pt(8.5)
            run.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
            # Complex script font
            rPr = run._r.get_or_add_rPr()
            rFonts = rPr.get_or_add_rFonts()
            rFonts.set(qn('w:cs'), "Consolas")
        
        p_spacer = doc.add_paragraph()
        p_spacer.paragraph_format.space_before = Pt(0)
        p_spacer.paragraph_format.space_after = Pt(4)

    cwd = "/Users/ncotista/Documents/localproject/IMG/HW2"
    orig_img_path = os.path.join(cwd, "Filament_6a9252b810bb3.jpg")
    fig1_path = os.path.join(cwd, "results/01_global_histogram_equalization.png")
    fig2_path = os.path.join(cwd, "results/02_local_stats_enhancement.png")
    fig3_path = os.path.join(cwd, "results/03_global_gamma_correction.png")
    fig4_path = os.path.join(cwd, "results/04_local_gamma_correction.png")
    fig5_path = os.path.join(cwd, "results/05_comprehensive_comparison.png")

    # ==============================================================================
    # Document Header
    # ==============================================================================
    add_title("รายงานการทดลอง: การเพิ่มคุณภาพภาพดิจิทัล (HW2)")
    add_subtitle("การเปรียบเทียบเทคนิคการเพิ่มคุณภาพภาพไส้หลอดทังสเตนเพื่อดึงรายละเอียดในเงามืด\n(Tungsten Filament Image Enhancement Report)")

    # Metadata Info Box
    p_meta = doc.add_paragraph()
    p_meta.paragraph_format.space_before = Pt(0)
    p_meta.paragraph_format.space_after = Pt(10)
    p_meta.paragraph_format.line_spacing = 1.15
    run_meta = p_meta.add_run("รายวิชา: การประมวลผลภาพดิจิทัล (Digital Image Processing)  |  ไฟล์ภาพทดสอบ: Filament_6a9252b810bb3.jpg")
    set_run_font(run_meta, name="TH Sarabun New", size=11, bold=True, color=COLOR_SECONDARY)

    # ==============================================================================
    # 1. บทนำและวัตถุประสงค์
    # ==============================================================================
    add_heading_1("1. บทนำและวัตถุประสงค์ (Introduction & Problem Analysis)")

    add_body_p(
        "ภาพทดสอบในงานชิ้นนี้คือภาพไส้หลอดทังสเตน (Tungsten Filament) ที่ถ่ายด้วยกล้องจุลทรรศน์อิเล็กตรอนแบบส่องกราด "
        "(Scanning Electron Microscope - SEM) กำลังขยายประมาณ 250 เท่า ซึ่งเป็นภาพคลาสสิกที่ปรากฏในตำรามาตรฐาน Digital Image Processing "
        "โดย Gonzalez & Woods (บทที่ 3: Spatial Filtering & Image Enhancement)"
    )

    add_body_p(
        "ปัญหาสำคัญของภาพต้นฉบับคือ สภาพแสงของวัตถุมีความแตกต่างของความสว่างสูงมาก (High Dynamic Range):",
        bold_prefix="การวิเคราะห์ปัญหาของภาพ: "
    )
    add_bullet("ขดลวดด้านหน้าและแกนหลักมีความสว่างสูงมาก (ความสว่างเฉลี่ย ~160-220 จาก 255) และมีรายละเอียดริ้วรอยบนพื้นผิวที่คมชัดอยู่แล้ว")
    add_bullet("บริเวณขวามือของภาพมีโครงสร้างของขดลวดด้านหลังที่ทอดตัวลงมา ซึ่งจมลึกอยู่ในเงามืด (ความสว่างเฉลี่ยเพียง ~48-90) ทำให้ดวงตามนุษย์แทบจะมองไม่เห็นรายละเอียดของโครงสร้างขดลวดส่วนนี้")
    add_bullet("พื้นหลัง (Background) เป็นพื้นที่สีดำสนิท ซึ่งไม่มีข้อมูลเนื้อภาพที่ต้องการเน้น")

    add_body_p(
        "วัตถุประสงค์หลักของการทดลองคือ การพัฒนาโปรแกรมด้วยภาษา Python เพื่อเพิ่มคุณภาพของภาพ โดยมุ่งเน้นการดึงรายละเอียดของขดลวดในเงามืดทางด้านขวาให้ปรากฏขึ้นมาชัดเจนที่สุด "
        "โดยทำการเปรียบเทียบวิธีการปรับปรุงภาพในโดเมนเชิงพื้นที่ (Spatial Domain) 4 วิธีการ ได้แก่:",
        bold_prefix="วัตถุประสงค์ของการทดลอง: "
    )
    add_bullet("วิธีที่ 1: การปรับฮิสโตแกรมให้เท่ากันแบบโกลบอล (Global Histogram Equalization)")
    add_bullet("วิธีที่ 2: การปรับปรุงภาพเฉพาะที่ด้วยสถิติฮิสโตแกรม (Local Histogram Statistics Enhancement) โดยทดสอบขนาด Neighborhood 3 ขนาด ได้แก่ 3x3, 7x7 และ 11x11 พร้อมทั้งหาค่าพารามิเตอร์ k0, k1, k2 ที่เหมาะสมที่สุด")
    add_bullet("วิธีที่ 3: การปรับแก้แกมมาแบบโกลบอล (Global Gamma Correction) พร้อมหาค่าแกมมาที่เหมาะสม")
    add_bullet("วิธีที่ 4: การปรับแก้แกมมาเฉพาะที่ (Local Gamma Correction) โดยการแบ่งภาพออกเป็น Subimages ขนาด 2x2 และ 3x3 พร้อมหาค่าแกมมาที่เหมาะสมของแต่ละบล็อกย่อย")
    add_bullet("การวิเคราะห์และสรุปผล: ตอบคำถามว่าวิธีใดมีประสิทธิภาพสูงสุดและเหมาะสมที่สุดสำหรับภาพนี้ พร้อมแสดงเหตุผลสนับสนุนทางเทคนิคและหลักฐานเชิงประจักษ์")

    # Image stats summary
    add_body_p("ค่าสถิติเชิงปริมาณของภาพต้นฉบับ (Original Image Statistics):", bold_prefix="ข้อมูลเชิงตัวเลขของภาพ: ")
    add_bullet("ขนาดภาพ (Resolution): 426 x 499 พิกเซล (กว้าง x สูง), ชนิด Grayscale 8-bit")
    add_bullet("จำนวนพิกเซลทั้งหมด: 212,574 พิกเซล")
    add_bullet("ค่าเฉลี่ยความสว่างทั้งภาพ (Global Mean: M): 125.68")
    add_bullet("ค่าส่วนเบี่ยงเบนมาตรฐานทั้งภาพ (Global Standard Deviation: D): 73.12")
    add_bullet("ช่วงระดับความสว่าง (Dynamic Range): ต่ำสุด = 0, สูงสุด = 235")

    add_image_with_caption(orig_img_path, "รูปที่ 1: ภาพไส้หลอดทังสเตนต้นฉบับ (Filament_6a9252b810bb3.jpg) สังเกตเงามืดด้านขวาที่มีโครงสร้างขดลวดซ่อนอยู่", width_inches=3.2)

    # ==============================================================================
    # 2. วิธีที่ 1: Global Histogram Equalization
    # ==============================================================================
    add_heading_1("2. วิธีที่ 1: การปรับฮิสโตแกรมให้เท่ากันแบบโกลบอล (Global Histogram Equalization)")

    add_body_p(
        "การปรับฮิสโตแกรมให้เท่ากันแบบโกลบอลมีหลักการคือ การกระจายระดับความสว่างของพิกเซลในภาพให้สม่ำเสมอทั่วทั้งช่วงระดับสี [0, L-1] "
        "โดยใช้ฟังก์ชันการแปลงที่สร้างขึ้นจากฟังก์ชันการแจกแจงสะสม (Cumulative Distribution Function - CDF) ของภาพทั้งหมด",
        bold_prefix="ทฤษฎีและหลักการทางคณิตศาสตร์: "
    )

    add_body_p(
        "1. คำนวณฟังก์ชันความหนาแน่นความน่าจะเป็น (Probability Density Function - PDF):\n"
        "   p_r(r_k) = n_k / (M * N)   เมื่อ k = 0, 1, ..., L-1\n"
        "2. คำนวณฟังก์ชันการแปลงสะสม (CDF) เพื่อสร้างตารางจับคู่ค่าความสว่างใหม่ (Lookup Table - LUT):\n"
        "   s_k = T(r_k) = round[ (L - 1) * sum_{j=0}^k p_r(r_j) ] = round[ ((L - 1) / (M * N)) * sum_{j=0}^k n_j ]\n"
        "   เมื่อ L = 256 สำหรับภาพ Grayscale 8-bit"
    )

    add_body_p("โค้ดการทำงานของฟังก์ชัน Global Histogram Equalization ในโปรแกรม:", bold_prefix="โค้ดภาษา Python (เขียนจากศูนย์ด้วย NumPy):")
    code_ghe = """def global_histogram_equalization(gray_img):
    \"\"\"ปรับฮิสโตแกรมให้เท่ากันแบบโกลบอลจากสูตร PDF และ CDF โดยตรง\"\"\"
    h, w = gray_img.shape
    num_pixels = h * w
    L = 256

    # 1. คำนวณความถี่ของแต่ละระดับความสว่าง (Histogram)
    hist = np.zeros(L, dtype=np.int64)
    for pixel in gray_img.ravel():
        hist[pixel] += 1

    # 2. คำนวณการแจกแจงสะสม (CDF)
    cdf = np.cumsum(hist)

    # 3. สร้างตารางแปลงระดับสี (Lookup Table: LUT)
    lut = np.round((L - 1) * cdf / num_pixels).astype(np.uint8)

    # 4. แปลงภาพเดิมผ่านตาราง Lookup Table
    equalized_img = lut[gray_img]
    return equalized_img, hist, lut, cdf"""
    add_code_block(code_ghe)

    add_image_with_caption(fig1_path, "รูปที่ 2: ผลลัพธ์จากการปรับฮิสโตแกรมให้เท่ากันแบบโกลบอล (Global Histogram Equalization) พร้อมกราฟฮิสโตแกรมเปรียบเทียบ", width_inches=5.8)

    add_body_p(
        "จากการทดลองพบว่า Global Histogram Equalization มีข้อดีและข้อจำกัดดังนี้:",
        bold_prefix="การวิเคราะห์ผลลัพธ์ของวิธีที่ 1:\n"
    )
    add_bullet("ข้อดี: โครงสร้างขดลวดในเงามืดด้านขวาเริ่มปรากฏขึ้นมาให้เห็นชัดขึ้น เนื่องจากช่วงระดับความสว่างในส่วนมืดถูกยืดขยายออก")
    add_bullet("ข้อเสียร้ายแรง 1 (Noise ในพื้นหลัง): พื้นหลังสีดำสนิท ซึ่งเดิมมีค่าความสว่าง 0-30 และไม่มีข้อมูล ถูกยืดความสว่างขึ้นมาอยู่ที่ระดับ 50-60 ทำให้พื้นหลังกลายเป็นสีเทาและเกิดเม็ดสัญญาณรบกวน (Mottled Background Noise) กระจายทั่วทั้งภาพ")
    add_bullet("ข้อเสียร้ายแรง 2 (Highlight Saturation): พิกเซลของขดลวดหลักด้านหน้าที่เดิมสว่างอยู่แล้ว ถูกดึงไปอัดแน่นที่ระดับความสว่างสูงสุด ทำให้เกิดอาการสว่างจ้าเกินไป (Washed-out) สูญเสียความเปรียบต่างเฉพาะที่ของริ้วรอยขดลวด")
    add_bullet("ข้อเสียร้ายแรง 3 (False Contouring): กราฟฮิสโตแกรมหลังการปรับ (ขวาล่าง) แสดงให้เห็นช่องว่างของระดับสี (Histogram Spikes & Gaps) ส่งผลให้เกิดเส้นชั้นความสว่างหลอกบนพื้นผิวขดลวด")

    # ==============================================================================
    # 3. วิธีที่ 2: Local Histogram Statistics Enhancement
    # ==============================================================================
    add_heading_1("3. วิธีที่ 2: การปรับปรุงภาพเฉพาะที่ด้วยสถิติฮิสโตแกรม (Local Histogram Statistics Enhancement)")

    add_body_p(
        "วิธีนี้อ้างอิงจากตำรามาตรฐาน Digital Image Processing โดย Gonzalez & Woods (หัวข้อ 3.3.4 'Using Histogram Statistics for Local Enhancement') "
        "เป็นเทคนิคที่ออกแบบมาเป็นพิเศษสำหรับแก้ปัญหาภาพที่มีโครงสร้างซ่อนอยู่ในเงามืด โดยอาศัย 'สถิติเฉพาะที่' (Local Mean และ Local Standard Deviation) "
        "เปรียบเทียบกับ 'สถิติภาพรวม' (Global Statistics) เพื่อคัดกรองว่าพิกเซลใดคือบริเวณเงามืดที่มีรายละเอียด แล้วจึงเพิ่มความสว่างเฉพาะพิกเซลเหล่านั้น",
        bold_prefix="ทฤษฎีและหลักการทางคณิตศาสตร์: "
    )

    add_body_p(
        "สูตรการแปลงความสว่างของภาพ (Gonzalez & Woods Formulation):\n"
        "g(x, y) = E * f(x, y)   ถ้า  m_{Sxy} <= k0 * M   และ   k1 * D <= sigma_{Sxy} <= k2 * D\n"
        "g(x, y) = f(x, y)       ในกรณีอื่นทั้งหมด\n\n"
        "โดยที่:\n"
        "- f(x, y) คือความสว่างของภาพเดิมที่พิกเซล (x, y)\n"
        "- g(x, y) คือความสว่างของภาพหลังการปรับปรุง\n"
        "- m_{Sxy} คือค่าเฉลี่ยเฉพาะที่ (Local Mean) ในหน้าต่างย่านใกล้เคียง Sxy ขนาด ksize x ksize\n"
        "- sigma_{Sxy} คือค่าส่วนเบี่ยงเบนมาตรฐานเฉพาะที่ (Local Standard Deviation) ในหน้าต่าง Sxy\n"
        "- M คือค่าเฉลี่ยทั้งภาพ (Global Mean = 125.68)\n"
        "- D คือส่วนเบี่ยงเบนมาตรฐานทั้งภาพ (Global Standard Deviation = 73.12)\n"
        "- E คือตัวคูณอัตราการขยายความสว่าง (Enhancement Gain Constant กำหนด E = 4.0)"
    )

    add_heading_2("การค้นหาและกำหนดค่าพารามิเตอร์ k0, k1, k2 ที่เหมาะสมที่สุด")
    add_body_p(
        "จากการทดลองและปรับจูนพารามิเตอร์อย่างเป็นระบบ ได้ข้อสรุปค่าพารามิเตอร์ที่เหมาะสมที่สุด ดังนี้:",
        bold_prefix="ค่าพารามิเตอร์ที่เหมาะสมที่สุด: k0 = 0.40, k1 = 0.06, k2 = 0.40, E = 4.0\n"
    )

    # Parameter Table
    tbl_p = doc.add_table(rows=5, cols=4)
    tbl_p.alignment = WD_TABLE_ALIGNMENT.CENTER
    headers = ["พารามิเตอร์", "ค่าที่เลือก", "เกณฑ์ตัวเลขเชิงคำนวณ", "เหตุผลทางเทคนิคและการทำงาน"]
    for col_idx, h_text in enumerate(headers):
        cell = tbl_p.cell(0, col_idx)
        set_cell_background(cell, HEX_PRIMARY)
        set_cell_margins(cell, top=100, bottom=100, left=120, right=120)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(h_text)
        set_run_font(run, name="TH Sarabun New", size=11, bold=True, color=RGBColor(255, 255, 255))

    params_data = [
        ("k0", "0.40", "m_Sxy <= 0.40 * 125.68 = 50.27", "คัดกรองเฉพาะ 'บริเวณที่มืด' ของภาพ โดยค่าเฉลี่ยเฉพาะที่ต้องไม่เกิน 50.27 ทำให้พิกเซลของขดลวดหลักด้านหน้า (ซึ่งสว่าง > 150) ไม่ถูกแตะต้องเลย"),
        ("k1", "0.06", "sigma_Sxy >= 0.06 * 73.12 = 4.39", "เกณฑ์ขอบล่างของส่วนเบี่ยงเบนมาตรฐาน ทำหน้าที่ 'ตัดสัญญาณรบกวนในพื้นหลังสีดำ' ซึ่งเป็นบริเวณเรียบที่มีค่าเบี่ยงเบนมาตรฐานต่ำมาก (< 4.39) ป้องกันไม่ให้พื้นหลังเกิด Noise (ในตำราใช้ 0.02 แต่พบว่า 0.06 ทำให้พื้นหลังดำสนิท 100%)"),
        ("k2", "0.40", "sigma_Sxy <= 0.40 * 73.12 = 29.25", "เกณฑ์ขอบบนของส่วนเบี่ยงเบนมาตรฐาน ใช้เจาะจงเฉพาะ 'บริเวณที่มีความเปรียบต่างต่ำ' (Low-contrast textures) เช่น ร่องและลายของขดลวดในเงามืด"),
        ("E", "4.00", "g(x,y) = clip(4.0 * f(x,y), 0, 255)", "อัตราการขยายความสว่าง 4 เท่า ดึงพิกเซลในเงามืด (ระดับสี 15-50) ขึ้นมาอยู่ในระดับที่มองเห็นได้ชัดเจนมาก (60-200)"),
    ]

    for row_idx, data in enumerate(params_data, start=1):
        bg = HEX_LIGHT_BG if row_idx % 2 == 1 else "FFFFFF"
        for col_idx, val in enumerate(data):
            cell = tbl_p.cell(row_idx, col_idx)
            set_cell_background(cell, bg)
            set_cell_margins(cell, top=80, bottom=80, left=100, right=100)
            p = cell.paragraphs[0]
            run = p.add_run(val)
            is_bold = (col_idx == 0 or col_idx == 1)
            set_run_font(run, name="TH Sarabun New", size=10.5, bold=is_bold, color=COLOR_TEXT)

    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(4)
    p_sp.paragraph_format.space_after = Pt(6)

    add_heading_2("การเปรียบเทียบขนาด Neighborhood ทั้ง 3 ขนาด: 3x3, 7x7, และ 11x11")
    add_body_p(
        "เมื่อประยุกต์ใช้เกณฑ์ k0=0.40, k1=0.06, k2=0.40 กับขนาดหน้าต่างย่านใกล้เคียงทั้ง 3 ขนาด ได้ผลลัพธ์เชิงสถิติดังนี้:",
        bold_prefix="ผลการเปรียบเทียบขนาดหน้าต่างย่านใกล้เคียง:\n"
    )

    # Neighborhood comparison table
    tbl_nb = doc.add_table(rows=4, cols=4)
    tbl_nb.alignment = WD_TABLE_ALIGNMENT.CENTER
    nb_headers = ["ขนาดหน้าต่าง", "พิกเซลที่ปรับปรุง", "สัดส่วนของภาพ (%)", "ลักษณะภาพและคุณภาพเชิงประจักษ์"]
    for col_idx, h_text in enumerate(nb_headers):
        cell = tbl_nb.cell(0, col_idx)
        set_cell_background(cell, HEX_PRIMARY)
        set_cell_margins(cell, top=100, bottom=100, left=120, right=120)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(h_text)
        set_run_font(run, name="TH Sarabun New", size=11, bold=True, color=RGBColor(255, 255, 255))

    nb_data = [
        ("3 x 3", "9,324 พิกเซล", "4.39 %", "ตอบสนองต่อรายละเอียดที่เล็กมาก เส้นริ้วของขดลวดมีความคมและบางมาก แต่อาจมีลักษณะเป็นเส้นประไม่ต่อเนื่องในบางช่วง และอาจไวต่อเม็ดสัญญาณรบกวนเดี่ยว"),
        ("7 x 7 (ดีที่สุด)", "16,896 พิกเซล", "7.95 %", "เหมาะสมที่สุด (Optimal): ให้โครงสร้างขดลวดที่ต่อเนื่อง เชื่อมต่อกันเป็นแผ่นเนื้อเดียวกันอย่างสมบูรณ์ ขอบเขตคมชัด และไม่มีสัญญาณรบกวนในพื้นหลังเลย"),
        ("11 x 11", "19,911 พิกเซล", "9.37 %", "ครอบคลุมพื้นที่กว้างขึ้น สว่างต่อเนื่องดีมาก แต่เนื่องจากขนาดหน้าต่างใหญ่เกินไป จึงเริ่มเกิดผลกระทบขอบเบลอเรืองแสง (Haloing) รอบแนวรอยต่อความสว่างสูง"),
    ]

    for row_idx, data in enumerate(nb_data, start=1):
        bg = "#FFF2E6" if row_idx == 2 else (HEX_LIGHT_BG if row_idx % 2 == 1 else "FFFFFF")
        for col_idx, val in enumerate(data):
            cell = tbl_nb.cell(row_idx, col_idx)
            set_cell_background(cell, bg.replace("#", ""))
            set_cell_margins(cell, top=80, bottom=80, left=100, right=100)
            p = cell.paragraphs[0]
            run = p.add_run(val)
            is_bold = (row_idx == 2 or col_idx == 0)
            text_color = COLOR_PRIMARY if row_idx == 2 else COLOR_TEXT
            set_run_font(run, name="TH Sarabun New", size=10.5, bold=is_bold, color=text_color)

    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(4)
    p_sp.paragraph_format.space_after = Pt(6)

    add_body_p("โค้ดการทำงานของฟังก์ชัน Local Histogram Statistics Enhancement ในโปรแกรม:", bold_prefix="โค้ดภาษา Python (Vectorized BoxFilter เพื่อความรวดเร็วสูงสุด):")
    code_local = """def local_histogram_stats_enhancement(gray_img, ksize=7, k0=0.40, k1=0.06, k2=0.40, E=4.0):
    \"\"\"ปรับปรุงรายละเอียดเฉพาะที่ในเงามืดด้วยสถิติฮิสโตแกรม (Gonzalez & Woods)\"\"\"
    img_f = gray_img.astype(np.float64)
    M = np.mean(img_f)  # Global Mean
    D = np.std(img_f)   # Global Standard Deviation

    # คำนวณค่าเฉลี่ยเฉพาะที่ m_Sxy ด้วย boxFilter
    local_mean = cv2.boxFilter(img_f, cv2.CV_64F, (ksize, ksize), borderType=cv2.BORDER_REFLECT)

    # คำนวณส่วนเบี่ยงเบนมาตรฐานเฉพาะที่ sigma_Sxy: Var = E[X^2] - (E[X])^2
    local_mean_sq = cv2.boxFilter(img_f ** 2, cv2.CV_64F, (ksize, ksize), borderType=cv2.BORDER_REFLECT)
    local_var = np.maximum(local_mean_sq - local_mean ** 2, 0)
    local_std = np.sqrt(local_var)

    # ตรวจสอบเงื่อนไข 2 ข้อ:
    # 1. บริเวณต้องมีความมืด: local_mean <= k0 * M
    # 2. ต้องมีคอนทราสต์ของโครงสร้าง: k1 * D <= local_std <= k2 * D
    mean_condition = local_mean <= (k0 * M)
    std_condition = (local_std >= (k1 * D)) & (local_std <= (k2 * D))
    enhancement_mask = mean_condition & std_condition

    # ปรับปรุงเฉพาะพิกเซลที่ตรงตามเงื่อนไข
    enhanced_f = img_f.copy()
    enhanced_f[enhancement_mask] = img_f[enhancement_mask] * E
    enhanced_img = np.clip(enhanced_f, 0, 255).astype(np.uint8)

    return enhanced_img, enhancement_mask"""
    add_code_block(code_local)

    add_image_with_caption(fig2_path, "รูปที่ 3: ผลลัพธ์จากการปรับปรุงภาพเฉพาะที่ด้วยสถิติฮิสโตแกรม ขนาด 3x3, 7x7 และ 11x11 แถวล่างแสดงมาสก์พื้นที่ที่ถูกปรับปรุง (สีแดง)", width_inches=5.8)

    add_callout(
        "สังเกตภาพมาสก์แถวล่าง (สีแดง) ในรูปที่ 3: อัลกอริทึมมีความแม่นยำสูงมากในการชี้เป้าเฉพาะขดลวดในเงามืดทางขวา "
        "โดยไม่เข้าไปรบกวนขดลวดหลักด้านหน้าเลย และไม่ถูกกระตุ้นในพื้นหลังสีดำ ส่งผลให้ภาพคงความเปรียบต่างและรายละเอียดเดิมไว้ได้อย่างสมบูรณ์แบบ 100%",
        bold_title="จุดเด่นสำคัญของวิธีที่ 2: "
    )

    # --------------------------------------------------------------------------
    # หัวข้อย่อยเพิ่มเติม: การทดลองแปรผันค่าพารามิเตอร์ k0, k1, k2 อย่างละเอียด
    # --------------------------------------------------------------------------
    add_heading_2("การทดลองเชิงลึก: ผลกระทบจากการแปรผันค่าพารามิเตอร์ k0, k1, k2 (Variants of k)")
    add_body_p(
        "เพื่อศึกษาพฤติกรรมของอัลกอริทึม Local Enhancement อย่างถ่องแท้ ได้ทำการสร้างชุดภาพทดสอบพิเศษในโฟลเดอร์ results/k_variants "
        "โดยแยกตัวแปรทดลองทีละตัว (Control Variables) ครอบคลุมทั้งสิ้น 69 ภาพ สรุปผลการทดลองได้ดังนี้:",
        bold_prefix="การวิเคราะห์การแปรผันค่าพารามิเตอร์: "
    )
    add_bullet(
        "การแปรผันค่า k0 (0.10 ถึง 0.60): ควบคุมเกณฑ์ความมืด หาก k0 ต่ำเกินไป (< 0.30) จะตรวจจับได้เฉพาะปลายขดลวดส่วนที่มืดที่สุด "
        "ที่ k0 = 0.40 จะครอบคลุมขดลวดในเงามืดครบถ้วนพอดี แต่หาก k0 สูงเกินไป (>= 0.45) อัลกอริทึมจะเริ่มเข้าใจผิดว่าเงามืดใต้ขดลวดหน้าเป็นพื้นที่เป้าหมาย "
        "ทำให้เกิดเส้นขอบสีขาวแปลกปลอม (False Artifacts) ปรากฏขึ้นใต้ขดลวดด้านหน้า"
    )
    add_bullet(
        "การแปรผันค่า k1 (0.01 ถึง 0.15): ควบคุมการตัดสัญญาณรบกวนพื้นหลัง ที่ k1 = 0.01 - 0.02 (ค่าเริ่มต้นในตำรา) จะพบสัญญาณรบกวนพื้นหลังด้านบนซ้ายอย่างชัดเจน "
        "แต่เมื่อปรับเพิ่มเป็น k1 = 0.06 สัญญาณรบกวนจะถูกกำจัดออกไป 100% โดยที่เส้นขดลวดไม่สูญหาย แต่หากตั้ง k1 สูงเกินไป (>= 0.10) "
        "รอยริ้วของขดลวดที่มีความเปรียบต่างต่ำจะเริ่มขาดหายไป"
    )
    add_bullet(
        "การแปรผันค่า k2 (0.10 ถึง 1.00): ควบคุมขอบเขตคอนทราสต์บน การเพิ่ม k2 จาก 0.20 ถึง 0.40 ช่วยให้เก็บรายละเอียดร่องขดลวดได้หนาแน่นขึ้น "
        "และเมื่อ k2 >= 0.40 ผลลัพธ์จะเริ่มอิ่มตัว (Saturate) เนื่องจากความแปรปรวนของเนื้อขดลวดในเงามืดส่วนใหญ่อยู่ต่ำกว่า 29.25"
    )

    k_summary_img = os.path.join(cwd, "results/k_variants/00_summary_k_variants_overview.png")
    add_image_with_caption(
        k_summary_img,
        "รูปที่ 4: สรุปภาพรวมผลกระทบของการแปรผันค่าพารามิเตอร์ k0, k1, k2 และขนาดหน้าต่าง Kernel (ภาพต้นฉบับความละเอียดสูงถูกจัดเก็บใน results/k_variants)",
        width_inches=5.8
    )

    # ==============================================================================
    # 4. วิธีที่ 3: Global Gamma Correction
    # ==============================================================================
    add_heading_1("4. วิธีที่ 3: การปรับแก้แกมมาแบบโกลบอล (Global Gamma Correction)")

    add_body_p(
        "การแปลงแกมมา (Power-law Transformation หรือ Gamma Correction) เป็นการแปลงความสว่างแบบไม่เชิงเส้น (Non-linear Transformation) "
        "ตามสมการพื้นฐาน: s = c * r^gamma",
        bold_prefix="ทฤษฎีและหลักการทางคณิตศาสตร์: "
    )
    add_body_p(
        "เมื่อนำมาแปลงกับพิกเซลระดับสี 8-bit [0, 255]:\n"
        "s = 255 * (r / 255)^gamma\n"
        "- กรณี gamma < 1: เส้นกราฟการแปลงจะโค้งขึ้น เป็นการ 'ขยายช่วงความสว่างในส่วนมืด' (Brighten dark tones) ทำให้บริเวณเงามืดสว่างขึ้น\n"
        "- กรณี gamma > 1: เส้นกราฟจะโค้งลง เป็นการบีบอัดส่วนมืดและขยายส่วนสว่าง ทำให้ภาพมืดลง\n"
        "- กรณี gamma = 1: การแปลงเชิงเส้นคงเดิม (Identity mapping)"
    )

    add_body_p(
        "โปรแกรมได้ทำการทดลองเปรียบเทียบค่าแกมมาครอบคลุมช่วง gamma in [0.30, 0.40, 0.45, 0.50, 0.60, 0.75, 1.50] ดังนี้:",
        bold_prefix="การทดลองหาค่าแกมมาแบบโกลบอลที่เหมาะสมที่สุด:\n"
    )
    add_bullet("gamma >= 0.60: ขดลวดในเงามืดยังคงมืดเกินไป ไม่สามารถมองเห็นรายละเอียดได้ชัดเจน")
    add_bullet("gamma = 0.45 (ค่าที่ดีที่สุดในระดับโกลบอล): ขดลวดในเงามืดเริ่มปรากฏขึ้นมาค่อนข้างชัดเจน โดยเป็นจุดสมดุลที่ดีที่สุดก่อนที่ส่วนสว่างจะสูญเสียคอนทราสต์ไปทั้งหมด")
    add_bullet("gamma <= 0.35: แม้ว่าขดลวดในเงามืดจะสว่างชัดเจนมาก แต่ขดลวดหลักด้านหน้าเกิดการสว่างจ้าจนรายละเอียดเส้นใยถูกกลืนหายไป (Highlight Blowout / Blown Highlights)")

    add_body_p("โค้ดการทำงานของฟังก์ชัน Global Gamma Correction ในโปรแกรม:", bold_prefix="โค้ดภาษา Python:")
    code_gamma = """def global_gamma_correction(gray_img, gamma=0.45):
    \"\"\"การแปลงแกมมาแบบโกลบอล (Power-law Transformation)\"\"\"
    normalized = gray_img.astype(np.float64) / 255.0
    corrected = np.power(normalized, gamma)
    enhanced_img = np.clip(corrected * 255.0, 0, 255).astype(np.uint8)
    return enhanced_img"""
    add_code_block(code_gamma)

    add_image_with_caption(fig3_path, "รูปที่ 4: การเปรียบเทียบผลลัพธ์การปรับแก้แกมมาแบบโกลบอลที่ค่า gamma ต่างๆ (ค่าที่เหมาะสมที่สุดในระดับโกลบอลคือ gamma = 0.45)", width_inches=5.8)

    # ==============================================================================
    # 5. วิธีที่ 4: Local Gamma Correction (2x2 และ 3x3 Subimages)
    # ==============================================================================
    add_heading_1("5. วิธีที่ 4: การปรับแก้แกมมาเฉพาะที่แบบแบ่งส่วนภาพ (Local Gamma Correction: 2x2 และ 3x3 Subimages)")

    add_body_p(
        "เนื่องจากการปรับแก้แกมมาแบบโกลบอลใช้ฟังก์ชันการแปลงเพียงฟังก์ชันเดียวกับทุกพิกเซล ทำให้ไม่สามารถแก้ปัญหาการสูญเสียรายละเอียดในส่วนสว่างได้ "
        "แนวทางแก้ปัญหาคือ การแบ่งภาพออกเป็นภาพย่อย (Subimages) ตามพิกัดเชิงพื้นที่ แล้วปรับค่าแกมมาของแต่ละภาพย่อยอย่างอิสระตามสภาพแสงของบริเวณนั้นๆ",
        bold_prefix="หลักการทำงานของการแบ่งภาพย่อย (Spatial Grid Tiling): "
    )

    add_heading_2("1) การแบ่งภาพย่อยแบบ 2x2 (4 บล็อกย่อย)")
    add_body_p(
        "ภาพถูกแบ่งออกเป็น 2 แถว x 2 คอลัมน์ (ขนาดบล็อกละประมาณ 213 x 249 พิกเซล) โดยวิเคราะห์ค่าเฉลี่ยความสว่างและกำหนดค่าแกมมาที่เหมาะสมได้ดังนี้:",
        bold_prefix="ค่าแกมมาที่เหมาะสมสำหรับตาราง 2x2:\n"
    )
    add_bullet("บล็อก (0,0) บน-ซ้าย (Mean = 107.1): พื้นหลังและยอดขดลวด สภาพแสงพอดีแล้ว กำหนด gamma = 1.00 (คงเดิม)")
    add_bullet("บล็อก (0,1) บน-ขวา (Mean = 133.5): ขดลวดท่อนบนและพื้นหลัง กำหนด gamma = 0.85 เพื่อเพิ่มความสว่างช่วงบนเล็กน้อย")
    add_bullet("บล็อก (1,0) ล่าง-ซ้าย (Mean = 162.9): ขดลวดหลักด้านหน้า สว่างมากอยู่แล้ว กำหนด gamma = 1.00 เพื่อป้องกันแสงจ้าแตก")
    add_bullet("บล็อก (1,1) ล่าง-ขวา (Mean = 99.2): บริเวณขดลวดในเงามืดที่ต้องการเน้น กำหนด gamma = 0.45 เพื่อดึงรายละเอียดขดลวดขึ้นมา")

    add_heading_2("2) การแบ่งภาพย่อยแบบ 3x3 (9 บล็อกย่อย)")
    add_body_p(
        "ภาพถูกแบ่งออกเป็น 3 แถว x 3 คอลัมน์ (ขนาดบล็อกละประมาณ 142 x 166 พิกเซล) การแบ่งละเอียดขึ้นทำให้สามารถเจาะจงเฉพาะตำแหน่งขดลวดในเงามืดได้อย่างแม่นยำขึ้น:",
        bold_prefix="ค่าแกมมาที่เหมาะสมสำหรับตาราง 3x3:\n"
    )
    add_bullet("บล็อก (0,0), (0,1), (1,0), (1,1), (2,0), (2,1): เป็นบริเวณพื้นหลังและขดลวดสว่างด้านหน้า กำหนด gamma = 1.00 ทั้งหมด")
    add_bullet("บล็อก (0,2) บน-ขวา (Mean = 151.9): ปลายขดลวดบน กำหนด gamma = 0.85")
    add_bullet("บล็อก (1,2) กลาง-ขวา (Mean = 92.7): ขดลวดด้านหลังช่วงกลางที่มืด กำหนด gamma = 0.45")
    add_bullet("บล็อก (2,2) ล่าง-ขวา (Mean = 48.3): บริเวณที่มืดที่สุดในภาพซึ่งมีขดลวดทอดผ่าน กำหนด gamma = 0.40")

    add_body_p("โค้ดการทำงานของฟังก์ชัน Local Gamma Correction ในโปรแกรม:", bold_prefix="โค้ดภาษา Python:")
    code_local_gamma = """def local_gamma_correction(gray_img, grid_shape=(2, 2), gamma_matrix=None):
    \"\"\"แบ่งภาพเป็นบล็อกย่อยตาม grid_shape และแปลงแกมมาแยกตามแต่ละบล็อก\"\"\"
    h, w = gray_img.shape
    rows, cols = grid_shape
    row_splits = np.linspace(0, h, rows + 1, dtype=int)
    col_splits = np.linspace(0, w, cols + 1, dtype=int)

    enhanced_img = np.zeros_like(gray_img)
    for r in range(rows):
        for c in range(cols):
            r0, r1 = row_splits[r], row_splits[r + 1]
            c0, c1 = col_splits[c], col_splits[c + 1]
            sub_img = gray_img[r0:r1, c0:c1].astype(np.float64) / 255.0
            g = gamma_matrix[r, c]
            sub_enhanced = np.clip(np.power(sub_img, g) * 255.0, 0, 255).astype(np.uint8)
            enhanced_img[r0:r1, c0:c1] = sub_enhanced

    return enhanced_img, row_splits, col_splits"""
    add_code_block(code_local_gamma)

    add_image_with_caption(fig4_path, "รูปที่ 5: ผลลัพธ์ Local Gamma Correction ตาราง 2x2 (ซ้าย) และ 3x3 (ขวา) พร้อมแสดงเส้นแบ่งและค่าแกมมาของแต่ละบล็อก", width_inches=5.8)

    add_callout(
        "การแบ่งภาพแบบบล็อกคงที่ (Block Tiling) แม้ว่าจะช่วยแยกการปรับแสงในแต่ละโซนได้ดีกว่าวิธี Global Gamma "
        "แต่ก่อให้เกิด 'ข้อจำกัดทางกายภาพที่หลีกเลี่ยงไม่ได้' คือ รอยต่อระหว่างขอบบล็อก (Blocking Artifacts / Seams) "
        "เนื่องจากฟังก์ชันการแปลงความสว่างมีความไม่ต่อเนื่อง (Discontinuous) ที่แนวเส้นรอยต่อ ทำให้ภาพแลดูผิดธรรมชาติอย่างเห็นได้ชัด",
        bold_title="การวิเคราะห์ข้อจำกัดของ Local Gamma แบบแบ่งบล็อก: "
    )

    # ==============================================================================
    # 6. การเปรียบเทียบและการตอบคำถาม: วิธีใดดีที่สุด?
    # ==============================================================================
    add_heading_1("6. การเปรียบเทียบผลลัพธ์และการสรุปผล (Comprehensive Evaluation & Recommendation)")

    add_body_p(
        "เพื่อตอบคำถามของโจทย์ที่ว่า 'What do you think is the best method to use for this image?' "
        "ได้ทำการเปรียบเทียบผลลัพธ์ของทั้ง 4 วิธีอย่างเป็นรูปธรรม ทั้งในมุมมองภาพรวมและภาพขยายเจาะลึกบริเวณขดลวดในเงามืด (ROI Zoom)",
        bold_prefix="การประเมินเปรียบเทียบเชิงวิชาการ: "
    )

    add_image_with_caption(fig5_path, "รูปที่ 6: การเปรียบเทียบทุกวิธีแบบเคียงข้างกัน (แถวบน) และภาพซูมขยายบริเวณขดลวดในเงามืด (แถวล่าง กรอบสี่เหลี่ยมสีเขียว)", width_inches=5.8)

    # Comparison Matrix Table
    tbl_comp = doc.add_table(rows=5, cols=5)
    tbl_comp.alignment = WD_TABLE_ALIGNMENT.CENTER
    comp_headers = ["วิธีการ", "การดึงรายละเอียดเงามืด", "การรักษาส่วนสว่างด้านหน้า", "สัญญาณรบกวนพื้นหลัง", "รอยต่อและสิ่งแปลกปลอม"]
    for col_idx, h_text in enumerate(comp_headers):
        cell = tbl_comp.cell(0, col_idx)
        set_cell_background(cell, HEX_PRIMARY)
        set_cell_margins(cell, top=100, bottom=100, left=100, right=100)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(h_text)
        set_run_font(run, name="TH Sarabun New", size=11, bold=True, color=RGBColor(255, 255, 255))

    comp_rows = [
        ("1. Global Histogram Eq.", "ปานกลาง (เห็นริ้วรอย)", "แย่ (แสงจ้า แตกเป็นชั้น)", "แย่มาก (พื้นหลังกลายเป็นสีเทา)", "ไม่มีรอยต่อบล็อก"),
        ("2. Local Stats (7x7)", "ดีเยี่ยม (คมชัด ต่อเนื่อง)", "ดีเยี่ยม (คงเดิม 100%)", "ดีเยี่ยม (ดำสนิท ไม่มี Noise)", "ไม่มีรอยต่อบล็อก (ไร้รอยต่อ)"),
        ("3. Global Gamma (0.45)", "ปานกลาง-ดี", "พอใช้-แย่ (สว่างจ้าเกินไป)", "พอใช้ (พื้นหลังสว่างขึ้นเล็กน้อย)", "ไม่มีรอยต่อบล็อก"),
        ("4. Local Gamma (2x2 / 3x3)", "ดี (สว่างเฉพาะจุด)", "ดี (ไม่กระทบส่วนหน้า)", "ดี (ไม่รบกวนพื้นหลังอื่น)", "แย่มาก (เห็นรอยต่อตะเข็บบล็อกชัดเจน)"),
    ]

    for row_idx, data in enumerate(comp_rows, start=1):
        bg = "#E6F4EA" if row_idx == 2 else (HEX_LIGHT_BG if row_idx % 2 == 1 else "FFFFFF")
        for col_idx, val in enumerate(data):
            cell = tbl_comp.cell(row_idx, col_idx)
            set_cell_background(cell, bg.replace("#", ""))
            set_cell_margins(cell, top=80, bottom=80, left=90, right=90)
            p = cell.paragraphs[0]
            run = p.add_run(val)
            is_bold = (row_idx == 2 or col_idx == 0)
            color = COLOR_PRIMARY if row_idx == 2 else COLOR_TEXT
            set_run_font(run, name="TH Sarabun New", size=10, bold=is_bold, color=color)

    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(4)
    p_sp.paragraph_format.space_after = Pt(8)

    add_heading_2("คำตอบสรุปและข้อเสนอแนะวิธีที่ดีที่สุด")
    add_body_p(
        "วิธีที่ 2: Local Histogram Statistics Enhancement โดยใช้ Neighborhood ขนาด 7x7 "
        "(พารามิเตอร์ k0 = 0.40, k1 = 0.06, k2 = 0.40, E = 4.0)",
        bold_prefix="วิธีที่ดีที่สุดสำหรับภาพนี้คือ: "
    )

    add_body_p(
        "เหตุผลสนับสนุนทางเทคนิค 5 ประการที่ยืนยันว่าวิธีที่ 2 มีประสิทธิภาพสูงสุดอย่างเด็ดขาด:",
        bold_prefix="เหตุผลสนับสนุนทางวิชาการ (Justification):\n"
    )

    add_bullet("1. การเลือกพื้นที่เป้าหมายได้อย่างแม่นยำสูง (Targeted Spatial Discrimination): วิธีนี้ใช้อนุพันธ์สถิติอันดับหนึ่ง (ค่าเฉลี่ย m_Sxy) และสถิติอันดับสอง (ส่วนเบี่ยงเบนมาตรฐาน sigma_Sxy) ร่วมกัน ทำให้สามารถระบุพิกเซลที่เป็น 'ขดลวดในเงามืด' ได้อย่างแท้จริง ต่างจากวิธี Global ที่ส่งผลกระทบต่อทุกพิกเซลเท่ากันหมด")
    add_bullet("2. การรักษารายละเอียดในส่วนสว่างได้ 100% (Preservation of Bright Coils): พิกเซลของขดลวดหลักด้านหน้าที่มีค่าเฉลี่ยสูงกว่า k0 * M จะถูกข้ามไปโดยสิ้นเชิง จึงไม่มีปัญหาแสงจ้า (Highlight blowout) หรือการสูญเสียคอนทราสต์ริ้วรอยเหมือนวิธี Global Histogram Equalization และ Global Gamma Correction")
    add_bullet("3. พื้นหลังดำสนิท ปราศจากสัญญาณรบกวน (Clean Black Background): ด้วยการตั้งค่าขอบล่าง k1 = 0.06 พื้นหลังสีดำที่มีความแปรปรวนต่ำมาก (< 4.39) จะถูกคัดออก 100% จึงไม่เกิดฝ้าหมอกสีเทาหรือสัญญาณรบกวนเหมือนวิธี GHE")
    add_bullet("4. ปราศจากรอยต่อบล็อก (Seamless Artifact-Free Output): เนื่องจากทำงานด้วยหน้าต่างเคลื่อนที่แบบต่อเนื่อง (Sliding Window) จึงไม่มีการแบ่งกระเบื้องบล็อก ทำให้ภาพเนียนตาเป็นเนื้อเดียวกัน ปราศจากรอยต่อเส้นกริดที่ทำลายความสวยงามในวิธี Local Gamma Correction")
    add_bullet("5. ขนาด 7x7 เป็นขนาดที่ลงตัวที่สุด (Optimal Spatial Scale): เมื่อเทียบกับ 3x3 ที่เส้นบางและอาจติด Noise และ 11x11 ที่เริ่มมีเงาเรืองแสง (Haloing) ขนาด 7x7 ให้การผสานโครงสร้างขดลวดที่ต่อเนื่อง แน่นหนา มีมิติ และมองเห็นแนวเกลียวขดลวดได้อย่างสมบูรณ์แบบที่สุด")

    # ==============================================================================
    # 7. ภาคผนวก: ซอร์สโค้ดฉบับเต็ม
    # ==============================================================================
    add_heading_1("7. ภาคผนวก: ซอร์สโค้ดโปรแกรมฉบับสมบูรณ์ (Full Python Code)")
    add_body_p("ไฟล์ซอร์สโค้ดหลัก: enhance_filament.py", bold_prefix="ไฟล์โปรแกรม: ")

    # Read the full source code from enhance_filament.py
    script_path = os.path.join(cwd, "enhance_filament.py")
    if os.path.exists(script_path):
        with open(script_path, "r", encoding="utf-8") as f:
            full_code = f.read()
        add_code_block(full_code)

    # Save Document
    out_docx_path = os.path.join(cwd, "รายงานการเพิ่มคุณภาพภาพ_HW2.docx")
    out_docx_en = os.path.join(cwd, "Report_HW2_Image_Enhancement.docx")
    doc.save(out_docx_path)
    doc.save(out_docx_en)
    print(f"Report saved successfully to: {out_docx_path}")
    print(f"Copy also saved to: {out_docx_en}")

if __name__ == "__main__":
    create_report()
