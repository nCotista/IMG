import os
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def set_cell_background(cell, fill_hex):
    """Sets background color of a table cell."""
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tc_pr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    """Sets internal padding for a cell."""
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tc_pr.append(tc_mar)

def create_report():
    doc = Document()

    # Set page margins (1 inch around)
    sections = doc.sections
    for s in sections:
        s.top_margin = Inches(1.0)
        s.bottom_margin = Inches(1.0)
        s.left_margin = Inches(1.0)
        s.right_margin = Inches(1.0)

    # Style colors
    PRIMARY = RGBColor(24, 76, 120)     # Navy Blue
    SECONDARY = RGBColor(70, 130, 180) # Steel Blue
    DARK_TEXT = RGBColor(40, 40, 40)   # Charcoal
    ACCENT_RED = RGBColor(180, 40, 40) # Crimson

    # Base font
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Calibri'
    normal_style.font.size = Pt(11)
    normal_style.font.color.rgb = DARK_TEXT

    # ==================== TITLE SECTION ====================
    title_p = doc.add_paragraph()
    title_p.paragraph_format.space_before = Pt(0)
    title_p.paragraph_format.space_after = Pt(4)
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_title = title_p.add_run("Assignment #3: Image Noise Removal & Enhancement Report")
    run_title.font.size = Pt(22)
    run_title.font.bold = True
    run_title.font.color.rgb = PRIMARY

    subtitle_p = doc.add_paragraph()
    subtitle_p.paragraph_format.space_after = Pt(20)
    subtitle_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_sub = subtitle_p.add_run("Digital Image Processing | Due: October 14, 2026")
    run_sub.font.size = Pt(12)
    run_sub.font.italic = True
    run_sub.font.color.rgb = SECONDARY

    # Horizontal rule
    p_hr = doc.add_paragraph()
    p_hr.paragraph_format.space_after = Pt(16)
    p_hr_border = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="12" w:space="1" w:color="184C78"/></w:pBdr>')
    p_hr._p.get_or_add_pPr().append(p_hr_border)

    # ==================== 1. EXECUTIVE SUMMARY ====================
    h1 = doc.add_heading(level=1)
    h1.paragraph_format.space_before = Pt(12)
    h1.paragraph_format.space_after = Pt(6)
    r_h1 = h1.add_run("1. Executive Summary & Objective")
    r_h1.font.size = Pt(15)
    r_h1.font.bold = True
    r_h1.font.color.rgb = PRIMARY

    p_intro = doc.add_paragraph(
        "This report provides a formal evaluation and rigorous quantitative analysis of spatial enhancement "
        "algorithms applied to four distinct degraded images: two noisy images (noisy_cabin1_1 and noisy_cabin1_2) "
        "and two blurry images (blury_stop_sign and blurry_moon). "
        "The primary goal is to determine the optimal filter types, mathematical foundations, and kernel sizes "
        "necessary to restore structural fidelity while preserving crucial high-frequency edge information."
    )
    p_intro.paragraph_format.line_spacing = 1.15
    p_intro.paragraph_format.space_after = Pt(8)

    # Key Takeaways Box
    table_box = doc.add_table(rows=1, cols=1)
    table_box.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table_box.rows[0].cells[0]
    set_cell_background(cell, "F0F4F8")
    set_cell_margins(cell, top=140, bottom=140, left=200, right=200)
    p_box = cell.paragraphs[0]
    p_box.paragraph_format.space_after = Pt(0)
    r_box_title = p_box.add_run("Key Recommendations Summary:\n")
    r_box_title.font.bold = True
    r_box_title.font.color.rgb = PRIMARY
    p_box.add_run("• Image 1 (Cabin 1): Median Filter (Kernel 3x3) — Completely removes 100% of Salt-and-Pepper noise impulses without smearing edges.\n")
    p_box.add_run("• Image 2 (Cabin 2): Gaussian Filter (3x3, σ=1.0) / Bilateral Filter (d=5) — Effectively suppresses Gaussian noise while preserving edge boundaries.\n")
    p_box.add_run("• Image 3 (Stop Sign): Unsharp Masking (5x5, k=2.0) in LAB Luminance — Restores high edge acutance across lettering without chromatic noise.\n")
    p_box.add_run("• Image 4 (Blurry Moon): 8-Neighbor Laplacian Sharpening (3x3) — Restores high-frequency crater topography and lunar rim details.")

    # ==================== 2. PART 1: NOISE REMOVAL ====================
    doc.add_page_break()
    h2 = doc.add_heading(level=1)
    h2.paragraph_format.space_before = Pt(14)
    h2.paragraph_format.space_after = Pt(6)
    r_h2 = h2.add_run("2. Part 1: Noise Removal and Enhancement")
    r_h2.font.size = Pt(15)
    r_h2.font.bold = True
    r_h2.font.color.rgb = PRIMARY

    # --- 2.1 Cabin 1 ---
    h2_1 = doc.add_heading(level=2)
    h2_1.paragraph_format.space_before = Pt(10)
    h2_1.paragraph_format.space_after = Pt(4)
    r_h2_1 = h2_1.add_run("2.1 Image 1: noisy_cabin1_1 (Salt-and-Pepper Impulse Noise)")
    r_h2_1.font.size = Pt(13)
    r_h2_1.font.bold = True
    r_h2_1.font.color.rgb = SECONDARY

    p_c1_desc = doc.add_paragraph(
        "A. Noise Characteristic & Statistical Modeling:\n"
        "Visual inspection and intensity histogram profiling reveal that noisy_cabin1_1 is corrupted by Salt-and-Pepper (impulse) noise. "
        "This noise model randomly sets pixel values to extreme white (salt, z = 255) or extreme black (pepper, z = 0):\n"
        "   P(z) = Pa for z = 0;   Pb for z = 255;   1 - (Pa + Pb) for z = f(x,y)\n"
        "The image contains 1,555 extreme impulse pixels scattered across both homogeneous and textured regions."
    )
    p_c1_desc.paragraph_format.space_after = Pt(6)

    p_c1_filters = doc.add_paragraph(
        "B. Filter Comparison & Mathematical Justification:\n"
        "• Arithmetic Mean Filter: A linear averaging filter computes g(x,y) = (1/mn) ∑ f(s,t). When an extreme outlier (0 or 255) "
        "is averaged with neighboring pixels, the outlier corrupts the mean. Consequently, sharp dots are diffused into muddy, blurry gray patches.\n"
        "• Gaussian Filter: Weights spatial proximity with a Gaussian distribution. Like the mean filter, it is linear and cannot discard extreme outliers, "
        "causing severe loss of edge acuity while leaving noise halos.\n"
        "• Median Filter: A non-linear order-statistic filter: g(x,y) = median{f(s,t) | (s,t) ∈ S_xy}. "
        "Because isolated impulses fall exclusively into the extreme ends of the sorted sequence, they are categorically eliminated from the output "
        "as long as noise density is under 50%. Fine structural edges (cabin siding, window frames) remain sharp."
    )
    p_c1_filters.paragraph_format.space_after = Pt(8)

    # Cabin 1 Table
    p_c1_tbl_title = doc.add_paragraph("Table 1. Quantitative Performance on noisy_cabin1_1")
    p_c1_tbl_title.runs[0].font.bold = True
    p_c1_tbl_title.paragraph_format.space_after = Pt(4)

    tbl_c1 = doc.add_table(rows=6, cols=4)
    tbl_c1.alignment = WD_TABLE_ALIGNMENT.CENTER
    headers_c1 = ["Filter Algorithm", "Kernel Size", "Roof Patch StdDev (σ)", "Residual Impulses"]
    row_hdr_c1 = tbl_c1.rows[0]
    for i, h in enumerate(headers_c1):
        cell = row_hdr_c1.cells[i]
        cell.text = h
        cell.paragraphs[0].runs[0].font.bold = True
        cell.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
        set_cell_background(cell, "184C78")
        set_cell_margins(cell, top=80, bottom=80, left=100, right=100)

    data_c1 = [
        ["Original Noisy", "N/A", "39.30", "1,555 (Severe)"],
        ["Arithmetic Mean", "3x3", "21.80", "0 (Diffused/Muddy)"],
        ["Gaussian Filter", "3x3 (σ=1.0)", "23.32", "0 (Diffused/Muddy)"],
        ["Median Filter (Optimal)", "3x3", "23.47", "0 (Clean & Sharp)"],
        ["Median Filter", "5x5", "18.54", "0 (Over-smoothed)"]
    ]
    for r_idx, row_data in enumerate(data_c1):
        row = tbl_c1.rows[r_idx + 1]
        bg = "F9FAFB" if r_idx % 2 == 0 else "FFFFFF"
        for c_idx, val in enumerate(row_data):
            cell = row.cells[c_idx]
            cell.text = val
            if "Optimal" in val:
                cell.paragraphs[0].runs[0].font.bold = True
                cell.paragraphs[0].runs[0].font.color.rgb = PRIMARY
            set_cell_background(cell, bg)
            set_cell_margins(cell, top=70, bottom=70, left=100, right=100)

    p_c1_rec = doc.add_paragraph()
    p_c1_rec.paragraph_format.space_before = Pt(8)
    p_c1_rec.paragraph_format.space_after = Pt(8)
    r_rec1 = p_c1_rec.add_run("Conclusion for Image 1: ")
    r_rec1.font.bold = True
    p_c1_rec.add_run(
        "The optimal filter is the Median Filter with a 3x3 kernel. It completely purges all 1,555 impulse artifacts "
        "without incurring the excessive tree-branch blurring caused by larger 5x5 kernels."
    )

    # Insert Cabin 1 Comparison Image
    img_c1_path = "output/part1_noise/cabin1_comparison.png"
    if os.path.exists(img_c1_path):
        doc.add_paragraph().paragraph_format.space_after = Pt(2)
        doc.add_picture(img_c1_path, width=Inches(6.5))
        p_cap = doc.add_paragraph("Figure 1. Visual comparison of denoising filters on noisy_cabin1_1 (Salt-and-Pepper noise).")
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.runs[0].font.size = Pt(9.5)
        p_cap.runs[0].font.italic = True
        p_cap.paragraph_format.space_after = Pt(14)

    # --- 2.2 Cabin 2 ---
    doc.add_page_break()
    h2_2 = doc.add_heading(level=2)
    h2_2.paragraph_format.space_before = Pt(10)
    h2_2.paragraph_format.space_after = Pt(4)
    r_h2_2 = h2_2.add_run("2.2 Image 2: noisy_cabin1_2 (Gaussian / Additive Noise)")
    r_h2_2.font.size = Pt(13)
    r_h2_2.font.bold = True
    r_h2_2.font.color.rgb = SECONDARY

    p_c2_desc = doc.add_paragraph(
        "A. Noise Characteristic & Statistical Modeling:\n"
        "noisy_cabin1_2 exhibits zero-mean Additive White Gaussian Noise (AWGN): η ~ N(0, σ²). "
        "Unlike impulse noise which corrupts isolated pixels, Gaussian noise perturbs every individual pixel across the entire image with continuous variance. "
        "The baseline standard deviation in homogeneous patches reaches σ = 41.81."
    )
    p_c2_desc.paragraph_format.space_after = Pt(6)

    p_c2_filters = doc.add_paragraph(
        "B. Filter Comparison & Mathematical Justification:\n"
        "• Arithmetic Mean vs Gaussian: Averaging N random Gaussian variables reduces variance by 1/N. "
        "However, a box mean treats all neighbors equally, causing harsh boundary blurring. "
        "The Gaussian filter assigns weights according to a 2D bell curve G(x,y) = (1/2πσ²) exp(-(x²+y²)/2σ²), "
        "effectively attenuating high-frequency noise while better maintaining primary edge structures.\n"
        "• Bilateral Filter: Extends Gaussian filtering by combining spatial closeness with photometric similarity: "
        "w(i,j) = exp(-||p_i - p_j||² / 2σ_s²) · exp(-|I_i - I_j|² / 2σ_r²). "
        "In uniform regions, it behaves like a Gaussian smoother; across prominent edges (log cabin lines), the range weight drops to zero, preventing blur."
    )
    p_c2_filters.paragraph_format.space_after = Pt(8)

    # Cabin 2 Table
    p_c2_tbl_title = doc.add_paragraph("Table 2. Quantitative Performance on noisy_cabin1_2")
    p_c2_tbl_title.runs[0].font.bold = True
    p_c2_tbl_title.paragraph_format.space_after = Pt(4)

    tbl_c2 = doc.add_table(rows=6, cols=4)
    tbl_c2.alignment = WD_TABLE_ALIGNMENT.CENTER
    headers_c2 = ["Filter Algorithm", "Kernel / Parameters", "Roof Patch StdDev (σ)", "Edge Energy"]
    row_hdr_c2 = tbl_c2.rows[0]
    for i, h in enumerate(headers_c2):
        cell = row_hdr_c2.cells[i]
        cell.text = h
        cell.paragraphs[0].runs[0].font.bold = True
        cell.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
        set_cell_background(cell, "184C78")
        set_cell_margins(cell, top=80, bottom=80, left=100, right=100)

    data_c2 = [
        ["Original Noisy", "N/A", "41.81", "172.01 (Noise Corrupted)"],
        ["Mean Filter", "3x3", "22.73", "80.97 (Blurred)"],
        ["Gaussian Filter (Optimal LPF)", "3x3 (σ=1.0)", "23.78", "90.46 (Well Balanced)"],
        ["Gaussian Filter", "5x5 (σ=1.5)", "18.64", "56.28 (Over-smoothed)"],
        ["Bilateral Filter (Optimal Edge)", "d=5, σ_r=50, σ_s=50", "26.71", "97.40 (Highest Retention)"]
    ]
    for r_idx, row_data in enumerate(data_c2):
        row = tbl_c2.rows[r_idx + 1]
        bg = "F9FAFB" if r_idx % 2 == 0 else "FFFFFF"
        for c_idx, val in enumerate(row_data):
            cell = row.cells[c_idx]
            cell.text = val
            if "Optimal" in val:
                cell.paragraphs[0].runs[0].font.bold = True
                cell.paragraphs[0].runs[0].font.color.rgb = PRIMARY
            set_cell_background(cell, bg)
            set_cell_margins(cell, top=70, bottom=70, left=100, right=100)

    p_c2_rec = doc.add_paragraph()
    p_c2_rec.paragraph_format.space_before = Pt(8)
    p_c2_rec.paragraph_format.space_after = Pt(8)
    r_rec2 = p_c2_rec.add_run("Conclusion for Image 2: ")
    r_rec2.font.bold = True
    p_c2_rec.add_run(
        "The optimal filters are the Gaussian Filter (3x3, σ=1.0) for standard smoothing and the Bilateral Filter (d=5) "
        "for edge-preserving smoothing. The Bilateral filter retains the highest edge energy (97.40) while reducing noise variance by over 36%."
    )

    # Insert Cabin 2 Comparison Image
    img_c2_path = "output/part1_noise/cabin2_comparison.png"
    if os.path.exists(img_c2_path):
        doc.add_picture(img_c2_path, width=Inches(6.5))
        p_cap2 = doc.add_paragraph("Figure 2. Visual comparison of denoising filters on noisy_cabin1_2 (Gaussian noise).")
        p_cap2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap2.runs[0].font.size = Pt(9.5)
        p_cap2.runs[0].font.italic = True
        p_cap2.paragraph_format.space_after = Pt(14)

    # ==================== 3. PART 2: BLURRING ENHANCEMENT ====================
    doc.add_page_break()
    h3 = doc.add_heading(level=1)
    h3.paragraph_format.space_before = Pt(14)
    h3.paragraph_format.space_after = Pt(6)
    r_h3 = h3.add_run("3. Part 2: Blurring Enhancement and Sharpening")
    r_h3.font.size = Pt(15)
    r_h3.font.bold = True
    r_h3.font.color.rgb = PRIMARY

    # --- 3.1 Stop Sign ---
    h3_1 = doc.add_heading(level=2)
    h3_1.paragraph_format.space_before = Pt(10)
    h3_1.paragraph_format.space_after = Pt(4)
    r_h3_1 = h3_1.add_run("3.1 Image 3: blury_stop_sign (Out-of-Focus Color Image)")
    r_h3_1.font.size = Pt(13)
    r_h3_1.font.bold = True
    r_h3_1.font.color.rgb = SECONDARY

    p_stop_desc = doc.add_paragraph(
        "A. Blur Degradation & Enhancement Formulation:\n"
        "blury_stop_sign suffers from out-of-focus optical blur, which acts as a 2D low-pass spatial filter. "
        "The high-frequency edge transitions between the red sign body and the white 'STOP' lettering are heavily smoothed over a 10-pixel transition span.\n"
        "To restore crispness, two primary techniques are implemented:\n"
        "1. Unsharp Masking / High-Boost: f_sharp(x,y) = f(x,y) + k · [f(x,y) - f_blur(x,y)]. "
        "When applied to the Luminance (L) channel of the CIELAB color space, text edges are dramatically sharpened without introducing chromatic ringing.\n"
        "2. Discrete Laplacian Sharpening: Utilizes the 8-neighbor discrete isotropic operator:\n"
        "   Kernel = [[-1, -1, -1], [-1, 9, -1], [-1, -1, -1]]."
    )
    p_stop_desc.paragraph_format.space_after = Pt(6)

    # Stop Sign Metrics Table
    tbl_stop = doc.add_table(rows=5, cols=3)
    tbl_stop.alignment = WD_TABLE_ALIGNMENT.CENTER
    headers_stop = ["Enhancement Method", "Filter Size & Parameters", "Laplacian Sharpness Variance"]
    for i, h in enumerate(headers_stop):
        cell = tbl_stop.rows[0].cells[i]
        cell.text = h
        cell.paragraphs[0].runs[0].font.bold = True
        cell.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
        set_cell_background(cell, "184C78")
        set_cell_margins(cell, top=80, bottom=80, left=100, right=100)

    data_stop = [
        ["Original Blurry", "N/A", "2.78 (Severely Blurred)"],
        ["Unsharp Masking (RGB)", "5x5 Gaussian (σ=1.5, k=1.5)", "11.71 (4.2x Sharper)"],
        ["LAB Luminance Unsharp (Optimal)", "5x5 Gaussian (σ=1.5, k=2.0)", "22.17 (8.0x Sharper, Natural Color)"],
        ["Laplacian 8-Neighbor (High Boost)", "3x3 Kernel", "206.89 (Crisp Edge Acutance)"]
    ]
    for r_idx, row_data in enumerate(data_stop):
        row = tbl_stop.rows[r_idx + 1]
        bg = "F9FAFB" if r_idx % 2 == 0 else "FFFFFF"
        for c_idx, val in enumerate(row_data):
            cell = row.cells[c_idx]
            cell.text = val
            if "Optimal" in val:
                cell.paragraphs[0].runs[0].font.bold = True
                cell.paragraphs[0].runs[0].font.color.rgb = PRIMARY
            set_cell_background(cell, bg)
            set_cell_margins(cell, top=70, bottom=70, left=100, right=100)

    # Stop Sign Images
    img_stop_path = "output/part2_blur/stop_sign_comparison.png"
    if os.path.exists(img_stop_path):
        doc.add_paragraph().paragraph_format.space_after = Pt(2)
        doc.add_picture(img_stop_path, width=Inches(6.5))
        p_cap3 = doc.add_paragraph("Figure 3. Visual comparison of baseline sharpening filters on blury_stop_sign.")
        p_cap3.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap3.runs[0].font.size = Pt(9.5)
        p_cap3.runs[0].font.italic = True
        p_cap3.paragraph_format.space_after = Pt(10)

    img_prof_path = "output/metrics/stop_sign_edge_profile.png"
    if os.path.exists(img_prof_path):
        doc.add_picture(img_prof_path, width=Inches(6.5))
        p_cap4 = doc.add_paragraph("Figure 4. Proof of Edge Acutance: Intensity scanline across the letter 'T' proving slope steepening.")
        p_cap4.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap4.runs[0].font.size = Pt(9.5)
        p_cap4.runs[0].font.italic = True
        p_cap4.paragraph_format.space_after = Pt(14)

    # --- 3.1.2 Advanced Optimization Experiment ---
    h3_1_2 = doc.add_heading(level=3)
    h3_1_2.paragraph_format.space_before = Pt(8)
    h3_1_2.paragraph_format.space_after = Pt(4)
    r_h3_1_2 = h3_1_2.add_run("3.1.2 Advanced Hyperparameter Tuning: Kernel Expansion (7x7, 9x9), Boost (k=2.5-3.5) & CLAHE")
    r_h3_1_2.font.size = Pt(12)
    r_h3_1_2.font.bold = True
    r_h3_1_2.font.color.rgb = PRIMARY

    p_adv_desc = doc.add_paragraph(
        "To address severe optical blur, an advanced hyperparameter grid search was performed:\n"
        "1. Gaussian Kernel Scaling (5x5 → 7x7 → 9x9, σ=2.0 - 2.5): Severe optical blur possesses a wide Point Spread Function (PSF). "
        "A 5x5 window is too narrow to span the full blur footprint; enlarging the kernel to 9x9 captures the complete blur envelope, yielding a more representative unsharp mask.\n"
        "2. High-Boost Amplification (k = 2.5 - 3.5): Increasing k accelerates the gradient steepness at the red-to-white boundary.\n"
        "3. Luminance Contrast Enhancement (CLAHE & Contrast Stretching): Operating on the L channel with CLAHE dramatically magnifies local letter contrast from 0.333 to 0.692."
    )
    p_adv_desc.paragraph_format.space_after = Pt(6)

    # Advanced Experiment Table
    tbl_adv = doc.add_table(rows=8, cols=4)
    tbl_adv.alignment = WD_TABLE_ALIGNMENT.CENTER
    headers_adv = ["Configuration", "Kernel & Parameters", "Laplacian Variance", "Letter Contrast"]
    for i, h in enumerate(headers_adv):
        cell = tbl_adv.rows[0].cells[i]
        cell.text = h
        cell.paragraphs[0].runs[0].font.bold = True
        cell.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
        set_cell_background(cell, "184C78")
        set_cell_margins(cell, top=80, bottom=80, left=100, right=100)

    data_adv = [
        ["Original Blurry", "N/A", "2.78", "0.333"],
        ["Baseline LAB Unsharp", "5x5, σ=1.5, k=2.0", "40.77", "0.382"],
        ["Enlarged Kernel", "7x7, σ=2.0, k=2.5", "58.79", "0.398"],
        ["Wide Footprint", "9x9, σ=2.5, k=3.0", "77.99", "0.442"],
        ["Aggressive Boost", "9x9, σ=2.5, k=3.5", "101.39", "0.463"],
        ["7x7 + Contrast Stretch", "7x7, k=2.5 + Stretch", "91.00", "0.610"],
        ["9x9 + CLAHE (Ultimate Pop)", "9x9, k=3.0 + CLAHE", "523.95", "0.692 (Over 2x Contrast)"]
    ]
    for r_idx, row_data in enumerate(data_adv):
        row = tbl_adv.rows[r_idx + 1]
        bg = "F9FAFB" if r_idx % 2 == 0 else "FFFFFF"
        for c_idx, val in enumerate(row_data):
            cell = row.cells[c_idx]
            cell.text = val
            if "Ultimate" in val:
                cell.paragraphs[0].runs[0].font.bold = True
                cell.paragraphs[0].runs[0].font.color.rgb = PRIMARY
            set_cell_background(cell, bg)
            set_cell_margins(cell, top=70, bottom=70, left=100, right=100)

    img_adv_path = "output/stop_sign_experiments/stop_sign_advanced_comparison.png"
    if os.path.exists(img_adv_path):
        doc.add_paragraph().paragraph_format.space_after = Pt(4)
        doc.add_picture(img_adv_path, width=Inches(6.5))
        p_cap_adv1 = doc.add_paragraph("Figure 5. Visual grid of advanced kernel sizes (7x7, 9x9), high-boost (k=2.5-3.5), and CLAHE.")
        p_cap_adv1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap_adv1.runs[0].font.size = Pt(9.5)
        p_cap_adv1.runs[0].font.italic = True
        p_cap_adv1.paragraph_format.space_after = Pt(10)

    img_adv_prof = "output/stop_sign_experiments/stop_sign_advanced_profile.png"
    if os.path.exists(img_adv_prof):
        doc.add_picture(img_adv_prof, width=Inches(6.5))
        p_cap_adv2 = doc.add_paragraph("Figure 6. Scanline profile showing dramatic acutance and white peak amplification with 9x9 + CLAHE.")
        p_cap_adv2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap_adv2.runs[0].font.size = Pt(9.5)
        p_cap_adv2.runs[0].font.italic = True
        p_cap_adv2.paragraph_format.space_after = Pt(14)

    # --- 3.2 Moon ---
    doc.add_page_break()
    h3_2 = doc.add_heading(level=2)
    h3_2.paragraph_format.space_before = Pt(10)
    h3_2.paragraph_format.space_after = Pt(4)
    r_h3_2 = h3_2.add_run("3.2 Image 4: blurry_moon (Astronomical Blur)")
    r_h3_2.font.size = Pt(13)
    r_h3_2.font.bold = True
    r_h3_2.font.color.rgb = SECONDARY

    p_moon_desc = doc.add_paragraph(
        "A. Textbook Gonzalez & Woods Formulation:\n"
        "blurry_moon is the canonical astronomical blurring problem from Digital Image Processing (Gonzalez & Woods). "
        "Because astronomical blur softens subtle surface textures, second-order derivative sharpening via the Laplacian is the theoretical benchmark.\n"
        "The continuous Laplacian is ∇²f = ∂²f/∂x² + ∂²f/∂y². In discrete 2D space, the 8-neighbor isotropic kernel accounts for diagonal derivatives:\n"
        "   ∇²f(x,y) = f(x+1,y) + f(x-1,y) + f(x,y+1) + f(x,y-1) + f(x+1,y+1) + f(x-1,y+1) + f(x+1,y-1) + f(x-1,y-1) - 8f(x,y)\n"
        "Subtracting the Laplacian yields the combined sharpening kernel: [[-1, -1, -1], [-1, 9, -1], [-1, -1, -1]]."
    )
    p_moon_desc.paragraph_format.space_after = Pt(6)

    # Moon Table
    tbl_moon = doc.add_table(rows=4, cols=3)
    tbl_moon.alignment = WD_TABLE_ALIGNMENT.CENTER
    headers_moon = ["Enhancement Method", "Filter Size & Type", "Laplacian Sharpness Variance"]
    for i, h in enumerate(headers_moon):
        cell = tbl_moon.rows[0].cells[i]
        cell.text = h
        cell.paragraphs[0].runs[0].font.bold = True
        cell.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
        set_cell_background(cell, "184C78")
        set_cell_margins(cell, top=80, bottom=80, left=100, right=100)

    data_moon = [
        ["Original Moon", "N/A", "1.81 (Severely Dim & Blurred)"],
        ["Laplacian 4-Neighbor", "3x3 Cross Kernel", "48.20 (26.6x Sharper)"],
        ["Laplacian 8-Neighbor (Optimal)", "3x3 Isotropic Kernel", "143.22 (79.1x Sharper, Crisp Craters)"]
    ]
    for r_idx, row_data in enumerate(data_moon):
        row = tbl_moon.rows[r_idx + 1]
        bg = "F9FAFB" if r_idx % 2 == 0 else "FFFFFF"
        for c_idx, val in enumerate(row_data):
            cell = row.cells[c_idx]
            cell.text = val
            if "Optimal" in val:
                cell.paragraphs[0].runs[0].font.bold = True
                cell.paragraphs[0].runs[0].font.color.rgb = PRIMARY
            set_cell_background(cell, bg)
            set_cell_margins(cell, top=70, bottom=70, left=100, right=100)

    # Moon Images
    img_moon_path = "output/part2_blur/moon_comparison.png"
    if os.path.exists(img_moon_path):
        doc.add_paragraph().paragraph_format.space_after = Pt(2)
        doc.add_picture(img_moon_path, width=Inches(6.5))
        p_cap5 = doc.add_paragraph("Figure 7. Visual comparison of Laplacian and Unsharp enhancement on blurry_moon.")
        p_cap5.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap5.runs[0].font.size = Pt(9.5)
        p_cap5.runs[0].font.italic = True
        p_cap5.paragraph_format.space_after = Pt(10)

    img_fft_path = "output/metrics/moon_fft_proof.png"
    if os.path.exists(img_fft_path):
        doc.add_picture(img_fft_path, width=Inches(6.5))
        p_cap6 = doc.add_paragraph("Figure 8. Proof of High-Frequency Restoration: 2D FFT magnitude spectrum showing high-frequency energy amplification.")
        p_cap6.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap6.runs[0].font.size = Pt(9.5)
        p_cap6.runs[0].font.italic = True
        p_cap6.paragraph_format.space_after = Pt(14)

    # ==================== 4. SUMMARY RECOMMENDATIONS TABLE ====================
    doc.add_page_break()
    h4 = doc.add_heading(level=1)
    h4.paragraph_format.space_before = Pt(14)
    h4.paragraph_format.space_after = Pt(6)
    r_h4 = h4.add_run("4. Comprehensive Filter Selection Matrix")
    r_h4.font.size = Pt(15)
    r_h4.font.bold = True
    r_h4.font.color.rgb = PRIMARY

    p_summary = doc.add_paragraph(
        "To provide a concise, unified response to Assignment #3, the table below summarizes the optimal filters, "
        "kernel sizes, and fundamental rationale for each of the four target images:"
    )
    p_summary.paragraph_format.space_after = Pt(8)

    tbl_sum = doc.add_table(rows=5, cols=4)
    tbl_sum.alignment = WD_TABLE_ALIGNMENT.CENTER
    headers_sum = ["Image Name", "Identified Artifact", "Recommended Filter & Size", "Physical / Mathematical Rationale"]
    for i, h in enumerate(headers_sum):
        cell = tbl_sum.rows[0].cells[i]
        cell.text = h
        cell.paragraphs[0].runs[0].font.bold = True
        cell.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
        set_cell_background(cell, "184C78")
        set_cell_margins(cell, top=80, bottom=80, left=100, right=100)

    data_sum = [
        [
            "noisy_cabin1_1",
            "Salt-and-Pepper (Impulse Noise)",
            "Median Filter (3x3)",
            "Rank-order statistics reject extreme outliers (0 & 255) without blurring building edges or foliage."
        ],
        [
            "noisy_cabin1_2",
            "Additive Gaussian Noise",
            "Gaussian (3x3, σ=1.0) / Bilateral (d=5)",
            "Spatial averaging cancels zero-mean Gaussian variance; range kernel prevents boundary blurring."
        ],
        [
            "blury_stop_sign",
            "Optical Out-of-Focus Blur",
            "LAB Luminance Unsharp (9x9, σ=2.5, k=3.0) + CLAHE",
            "Wider kernel spans wide blur footprint; CLAHE doubles local lettering contrast (0.33 to 0.69) for maximum readability."
        ],
        [
            "blurry_moon",
            "Atmospheric Blur",
            "Isotropic Laplacian (3x3, 8-neighbor)",
            "Second derivatives maximize response at subtle crater edges and rim topography (Gonzalez & Woods benchmark)."
        ]
    ]

    for r_idx, row_data in enumerate(data_sum):
        row = tbl_sum.rows[r_idx + 1]
        bg = "F9FAFB" if r_idx % 2 == 0 else "FFFFFF"
        for c_idx, val in enumerate(row_data):
            cell = row.cells[c_idx]
            cell.text = val
            if c_idx == 0:
                cell.paragraphs[0].runs[0].font.bold = True
            set_cell_background(cell, bg)
            set_cell_margins(cell, top=80, bottom=80, left=100, right=100)

    # Save document
    report_filename = "Assignment_3_Enhancement_Report.docx"
    doc.save(report_filename)
    print(f"Successfully generated {report_filename}")

if __name__ == "__main__":
    create_report()

