"""
Generates REPORT.docx matching REPORT.pdf exactly.
Allows hand-editing in Microsoft Word / Google Docs / LibreOffice.
"""
import json
import os

import docx
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "results")
M = json.load(open(os.path.join(R, "report", "metrics.json")))
P12 = M["parts_1_2"]
P3 = M["part3"]
CORR = M["part3_correlation"]
PARAMS = json.load(open(os.path.join(R, "part3", "parameters.json")))

COLOR_NAVY = RGBColor(0x1F, 0x4E, 0x79)
COLOR_BLUE = RGBColor(0x2E, 0x75, 0xB6)
COLOR_DARK = RGBColor(0x22, 0x22, 0x22)
COLOR_GRAY = RGBColor(0x55, 0x55, 0x55)
HEX_NAVY = "1F4E79"
HEX_LIGHT_GRAY = "F2F5F8"
HEX_BORDER = "CCCCCC"


def set_cell_margins(cell, top=80, bottom=80, left=120, right=120):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("w:top", top), ("w:bottom", bottom), ("w:left", left), ("w:right", right)]:
        node = OxmlElement(m)
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_cell_shading(cell, color_hex):
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shd)


def set_cell_border_bottom(cell, color_hex=HEX_BORDER, sz="4"):
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color_hex}"/>'
        f'</w:tcBorders>'
    )
    cell._tc.get_or_add_tcPr().append(borders)


def add_styled_table(doc, caption, headers, rows, col_widths=None, best_idx=None):
    # Caption
    cp = doc.add_paragraph()
    cp.paragraph_format.space_before = Pt(8)
    cp.paragraph_format.space_after = Pt(4)
    cp.paragraph_format.keep_with_next = True
    crun = cp.add_run(caption)
    crun.font.name = "Calibri"
    crun.font.size = Pt(9.5)
    crun.font.bold = True
    crun.font.color.rgb = COLOR_DARK

    table = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    # Header Row
    hdr_cells = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr_cells[i].text = h
        set_cell_shading(hdr_cells[i], HEX_NAVY)
        set_cell_margins(hdr_cells[i], top=100, bottom=100, left=120, right=120)
        p = hdr_cells[i].paragraphs[0]
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        for r in p.runs:
            r.font.name = "Calibri"
            r.font.size = Pt(8.5)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    # Data Rows
    for r_idx, r_data in enumerate(rows):
        row_cells = table.rows[r_idx + 1].cells
        is_alt = (r_idx % 2 == 1)
        is_best = (best_idx is not None and r_idx in (best_idx if isinstance(best_idx, (list, tuple)) else [best_idx]))

        for c_idx, cell_value in enumerate(r_data):
            row_cells[c_idx].text = str(cell_value)
            set_cell_margins(row_cells[c_idx], top=70, bottom=70, left=120, right=120)
            if is_alt:
                set_cell_shading(row_cells[c_idx], HEX_LIGHT_GRAY)
            set_cell_border_bottom(row_cells[c_idx], HEX_BORDER, sz="4")

            p = row_cells[c_idx].paragraphs[0]
            p.paragraph_format.space_before = Pt(1.5)
            p.paragraph_format.space_after = Pt(1.5)
            for run in p.runs:
                run.font.name = "Calibri"
                run.font.size = Pt(8.5)
                if c_idx == 0 and is_best:
                    run.font.bold = True
                    run.font.color.rgb = COLOR_NAVY
                elif c_idx == 0 and r_idx == 0:
                    run.font.bold = True
                    run.font.color.rgb = COLOR_DARK
                else:
                    run.font.color.rgb = COLOR_DARK

    # Column widths
    if col_widths:
        for row in table.rows:
            for i, w in enumerate(col_widths):
                row.cells[i].width = Inches(w)

    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return table


def add_image_figure(doc, img_path, caption, width_in=6.4):
    if not os.path.exists(img_path):
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    run = p.add_run()
    run.add_picture(img_path, width=Inches(width_in))

    cp = doc.add_paragraph()
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp.paragraph_format.space_before = Pt(1)
    cp.paragraph_format.space_after = Pt(6)
    crun = cp.add_run(caption)
    crun.font.name = "Calibri"
    crun.font.size = Pt(8.5)
    crun.font.italic = True
    crun.font.color.rgb = COLOR_DARK


def add_h1(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(15)
    r.font.bold = True
    r.font.color.rgb = COLOR_NAVY


def add_h2(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = COLOR_BLUE


def add_h3(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(10.5)
    r.font.bold = True
    r.font.color.rgb = COLOR_NAVY


def add_note(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(9.5)
    r.font.color.rgb = COLOR_DARK


# --------------------------------------------------------------------------
# Content helpers
# --------------------------------------------------------------------------
LP_OBS = {
    "flower1": {10: "Severe blur, only colour blobs remain",
                50: "Moderate blur, clouds and tree line visible",
                100: "Mild smoothing, most detail kept"},
    "animals": {10: "Severe blur, shapes barely recognisable",
                50: "Soft image, fur detail lost",
                100: "Almost identical to original"},
}
HP_OBS = {
    "flower1": {10: "Embossed look: keeps mid frequencies + edges",
                50: "Clean edge map of trees / clouds",
                100: "Only finest texture remains, weak edges"},
    "animals": {10: "Strong outlines of rabbit and chick",
                50: "Faint edges (small image, 95% of AC energy removed)",
                100: "Almost blank, only pixel-level noise"},
}


def build_docx():
    doc = docx.Document()

    # Page setup: A4 with 0.7 inch margins
    for sec in doc.sections:
        sec.page_width = Inches(8.27)
        sec.page_height = Inches(11.69)
        sec.top_margin = Inches(0.7)
        sec.bottom_margin = Inches(0.7)
        sec.left_margin = Inches(0.7)
        sec.right_margin = Inches(0.7)

    # ---------------- PAGE 1: TITLE ----------------
    tp = doc.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp.paragraph_format.space_before = Pt(180)
    tp.paragraph_format.space_after = Pt(12)
    r1 = tp.add_run("Assignment #4: Frequency-Domain Filtering &\nPeriodic Noise Removal Report")
    r1.font.name = "Calibri"
    r1.font.size = Pt(22)
    r1.font.bold = True
    r1.font.color.rgb = COLOR_NAVY

    doc.add_page_break()

    # ---------------- PART 1: NOTCH (IDEAL) FILTERS ----------------
    add_h1(doc, "1. Part 1: Notch (Ideal) Filters")
    add_note(doc, "Each image is transformed with F(u,v) = shift(DFT(f)), multiplied by H(u,v) "
                  "and transformed back with g = Re(IDFT(ishift(H·F))). Colour images are filtered per "
                  "channel. Ideal LPF: H = 1 if D(u,v) ≤ r, else 0. Ideal HPF: H = 0 if D(u,v) ≤ r, else 1. "
                  "D(u,v) is the distance from the centre of the spectrum.")

    # 1.1 flower1 - Ideal LPF
    add_h2(doc, "1.1 Image 1: flower1 – Ideal (Notch) Low-pass")
    o = P12["flower1"]["original"]
    rows = [["Original", "N/A", "100.00", "∞", f"{o['lap_var']:.2f}", "Reference"]]
    for r in (10, 50, 100):
        m = P12["flower1"][f"ideal_lowpass_r{r}"]
        rows.append(["Ideal (Notch) Low-pass" + (" (Optimal)" if r == 100 else ""),
                     f"r = {r}", f"{m['ac_energy_kept_%']:.2f}", f"{m['psnr_dB']:.2f}",
                     f"{m['lap_var']:.2f}", LP_OBS["flower1"][r]])
    add_styled_table(doc, "Table 1. Quantitative performance of the Ideal (Notch) low-pass filter on flower1",
                     ["Filter", "Parameter", "AC Energy Kept (%)", "PSNR vs Original (dB)",
                      "Laplacian Variance (Sharpness)", "Observation"], rows,
                     col_widths=[1.7, 0.8, 1.2, 1.2, 1.3, 1.6], best_idx=3)
    add_image_figure(doc, "results/part1/grid_flower1_ideal_lowpass.png",
                     "Figure 1. Ideal (Notch) low-pass results on flower1 (r = 10, 50, 100) with log spectrum and masks H(u,v).",
                     width_in=6.6)
    doc.add_page_break()

    # 1.2 flower1 - Ideal HPF
    add_h2(doc, "1.2 Image 1: flower1 – Ideal (Notch) High-pass")
    rows = [["Original", "N/A", "100.00", "N/A", "Reference"]]
    for r in (10, 50, 100):
        m = P12["flower1"][f"ideal_highpass_r{r}"]
        rows.append(["Ideal (Notch) High-pass" + (" (Optimal)" if r == 50 else ""),
                     f"r = {r}", f"{m['ac_energy_kept_%']:.2f}", f"{m['mean_abs_response']:.2f}",
                     HP_OBS["flower1"][r]])
    add_styled_table(doc, "Table 2. Quantitative performance of the Ideal (Notch) high-pass filter on flower1",
                     ["Filter", "Parameter", "AC Energy Passed (%)", "Mean |g| (Edge Strength)",
                      "Observation"], rows, col_widths=[2.0, 0.9, 1.4, 1.5, 2.0], best_idx=2)
    add_image_figure(doc, "results/part1/grid_flower1_ideal_highpass.png",
                     "Figure 2. Ideal (Notch) high-pass results on flower1 (r = 10, 50, 100). Outputs are min-max stretched for display.",
                     width_in=6.6)
    doc.add_page_break()

    # 1.3 animals - Ideal LPF
    add_h2(doc, "1.3 Image 2: animals – Ideal (Notch) Low-pass")
    o = P12["animals"]["original"]
    rows = [["Original", "N/A", "100.00", "∞", f"{o['lap_var']:.2f}", "Reference"]]
    for r in (10, 50, 100):
        m = P12["animals"][f"ideal_lowpass_r{r}"]
        rows.append(["Ideal (Notch) Low-pass" + (" (Optimal)" if r == 100 else ""),
                     f"r = {r}", f"{m['ac_energy_kept_%']:.2f}", f"{m['psnr_dB']:.2f}",
                     f"{m['lap_var']:.2f}", LP_OBS["animals"][r]])
    add_styled_table(doc, "Table 3. Quantitative performance of the Ideal (Notch) low-pass filter on animals",
                     ["Filter", "Parameter", "AC Energy Kept (%)", "PSNR vs Original (dB)",
                      "Laplacian Variance (Sharpness)", "Observation"], rows,
                     col_widths=[1.7, 0.8, 1.2, 1.2, 1.3, 1.6], best_idx=3)
    add_image_figure(doc, "results/part1/grid_animals_ideal_lowpass.png",
                     "Figure 3. Ideal (Notch) low-pass results on animals (r = 10, 50, 100) with log spectrum and masks H(u,v).",
                     width_in=6.6)
    doc.add_page_break()

    # 1.4 animals - Ideal HPF
    add_h2(doc, "1.4 Image 2: animals – Ideal (Notch) High-pass")
    rows = [["Original", "N/A", "100.00", "N/A", "Reference"]]
    for r in (10, 50, 100):
        m = P12["animals"][f"ideal_highpass_r{r}"]
        rows.append(["Ideal (Notch) High-pass" + (" (Optimal)" if r == 10 else ""),
                     f"r = {r}", f"{m['ac_energy_kept_%']:.2f}", f"{m['mean_abs_response']:.2f}",
                     HP_OBS["animals"][r]])
    add_styled_table(doc, "Table 4. Quantitative performance of the Ideal (Notch) high-pass filter on animals",
                     ["Filter", "Parameter", "AC Energy Passed (%)", "Mean |g| (Edge Strength)",
                      "Observation"], rows, col_widths=[2.0, 0.9, 1.4, 1.5, 2.0], best_idx=1)
    add_image_figure(doc, "results/part1/grid_animals_ideal_highpass.png",
                     "Figure 4. Ideal (Notch) high-pass results on animals (r = 10, 50, 100). Outputs are min-max stretched for display.",
                     width_in=6.6)
    doc.add_page_break()

    # ---------------- EXPERIMENT ON RINGING ----------------
    add_h1(doc, "EXPERIMENT ON RINGING")
    add_h2(doc, "1.5 Proof of the Gibbs / Ringing Effect: Ideal vs Gaussian Low-pass at the Same Cutoff (50)")
    rg = M["ringing"]
    rows = [
        ["Ideal (Notch) LPF", "r = 50", f"{rg['Ideal LPF r=50']['kernel_min_over_max']:.4f}",
         "Sinc-like kernel with negative side lobes → ripples / halos parallel to edges"],
        ["Gaussian LPF (Optimal)", "D0 = 50", f"{abs(rg['Gaussian LPF D0=50']['kernel_min_over_max']):.4f}",
         "Kernel is a positive Gaussian → smooth blur, zero ringing"]
    ]
    add_styled_table(doc, "Table 5. Spatial-domain kernel comparison (flower1, cutoff = 50)",
                     ["Filter", "Cutoff", "Kernel min / max (negative lobe)", "Effect in Image"],
                     rows, col_widths=[1.8, 0.8, 1.8, 2.4], best_idx=1)
    add_image_figure(doc, "results/report/ringing_crop.png",
                     "Figure 5. Tree line of flower1: ringing halos from the ideal LPF (left) vs the clean Gaussian LPF (right).",
                     width_in=6.4)
    add_image_figure(doc, "results/report/ringing_proof.png",
                     "Figure 6. Left: spatial kernels (ideal oscillates below zero). Right: column 700 intensity scanline showing edge over/undershoot.",
                     width_in=6.4)
    doc.add_page_break()

    # ---------------- PART 2: GAUSSIAN FILTERS ----------------
    add_h1(doc, "2. Part 2: Gaussian Filters")
    add_note(doc, "Gaussian LPF: H(u,v) = exp(−D²(u,v) / 2D0²). Gaussian HPF: H(u,v) = 1 − exp(−D²(u,v) / 2D0²). "
                  "For the same cutoff the Gaussian filters keep slightly less energy than the ideal ones "
                  "(their transition is gradual), but they produce zero ringing artifacts.")

    # 2.1 flower1 - Gaussian LPF
    add_h2(doc, "2.1 Image 1: flower1 – Gaussian Low-pass")
    o = P12["flower1"]["original"]
    rows = [["Original", "N/A", "100.00", "∞", f"{o['lap_var']:.2f}", "Reference"]]
    for r in (10, 50, 100):
        m = P12["flower1"][f"gaussian_lowpass_D0{r}"]
        rows.append(["Gaussian Low-pass" + (" (Optimal)" if r == 100 else ""),
                     f"D0 = {r}", f"{m['ac_energy_kept_%']:.2f}", f"{m['psnr_dB']:.2f}",
                     f"{m['lap_var']:.2f}", LP_OBS["flower1"][r]])
    add_styled_table(doc, "Table 6. Quantitative performance of the Gaussian low-pass filter on flower1",
                     ["Filter", "Parameter", "AC Energy Kept (%)", "PSNR vs Original (dB)",
                      "Laplacian Variance (Sharpness)", "Observation"], rows,
                     col_widths=[1.7, 0.8, 1.2, 1.2, 1.3, 1.6], best_idx=3)
    add_image_figure(doc, "results/part2/grid_flower1_gaussian_lowpass.png",
                     "Figure 7. Gaussian low-pass results on flower1 (D0 = 10, 50, 100) with log spectrum and masks H(u,v).",
                     width_in=6.6)
    doc.add_page_break()

    # 2.2 flower1 - Gaussian HPF
    add_h2(doc, "2.2 Image 1: flower1 – Gaussian High-pass")
    rows = [["Original", "N/A", "100.00", "N/A", "Reference"]]
    for r in (10, 50, 100):
        m = P12["flower1"][f"gaussian_highpass_D0{r}"]
        rows.append(["Gaussian High-pass" + (" (Optimal)" if r == 50 else ""),
                     f"D0 = {r}", f"{m['ac_energy_kept_%']:.2f}", f"{m['mean_abs_response']:.2f}",
                     HP_OBS["flower1"][r]])
    add_styled_table(doc, "Table 7. Quantitative performance of the Gaussian high-pass filter on flower1",
                     ["Filter", "Parameter", "AC Energy Passed (%)", "Mean |g| (Edge Strength)",
                      "Observation"], rows, col_widths=[2.0, 0.9, 1.4, 1.5, 2.0], best_idx=2)
    add_image_figure(doc, "results/part2/grid_flower1_gaussian_highpass.png",
                     "Figure 8. Gaussian high-pass results on flower1 (D0 = 10, 50, 100). Outputs are min-max stretched for display.",
                     width_in=6.6)
    doc.add_page_break()

    # 2.3 animals - Gaussian LPF
    add_h2(doc, "2.3 Image 2: animals – Gaussian Low-pass")
    o = P12["animals"]["original"]
    rows = [["Original", "N/A", "100.00", "∞", f"{o['lap_var']:.2f}", "Reference"]]
    for r in (10, 50, 100):
        m = P12["animals"][f"gaussian_lowpass_D0{r}"]
        rows.append(["Gaussian Low-pass" + (" (Optimal)" if r == 100 else ""),
                     f"D0 = {r}", f"{m['ac_energy_kept_%']:.2f}", f"{m['psnr_dB']:.2f}",
                     f"{m['lap_var']:.2f}", LP_OBS["animals"][r]])
    add_styled_table(doc, "Table 8. Quantitative performance of the Gaussian low-pass filter on animals",
                     ["Filter", "Parameter", "AC Energy Kept (%)", "PSNR vs Original (dB)",
                      "Laplacian Variance (Sharpness)", "Observation"], rows,
                     col_widths=[1.7, 0.8, 1.2, 1.2, 1.3, 1.6], best_idx=3)
    add_image_figure(doc, "results/part2/grid_animals_gaussian_lowpass.png",
                     "Figure 9. Gaussian low-pass results on animals (D0 = 10, 50, 100) with log spectrum and masks H(u,v).",
                     width_in=6.6)
    doc.add_page_break()

    # 2.4 animals - Gaussian HPF
    add_h2(doc, "2.4 Image 2: animals – Gaussian High-pass")
    rows = [["Original", "N/A", "100.00", "N/A", "Reference"]]
    for r in (10, 50, 100):
        m = P12["animals"][f"gaussian_highpass_D0{r}"]
        rows.append(["Gaussian High-pass" + (" (Optimal)" if r == 10 else ""),
                     f"D0 = {r}", f"{m['ac_energy_kept_%']:.2f}", f"{m['mean_abs_response']:.2f}",
                     HP_OBS["animals"][r]])
    add_styled_table(doc, "Table 9. Quantitative performance of the Gaussian high-pass filter on animals",
                     ["Filter", "Parameter", "AC Energy Passed (%)", "Mean |g| (Edge Strength)",
                      "Observation"], rows, col_widths=[2.0, 0.9, 1.4, 1.5, 2.0], best_idx=1)
    add_image_figure(doc, "results/part2/grid_animals_gaussian_highpass.png",
                     "Figure 10. Gaussian high-pass results on animals (D0 = 10, 50, 100). Outputs are min-max stretched for display.",
                     width_in=6.6)
    doc.add_page_break()

    # ---------------- PART 3: PERIODIC NOISE REMOVAL ----------------
    add_h1(doc, "3. Part 3: Periodic Noise Removal")
    add_note(doc, "Periodic noise shows up as isolated bright spikes in the spectrum. The chosen filter is a "
                  "Gaussian notch-reject filter: H_NR(u,v) = ∏_k [1 − exp(−D_k²/2D0²)] [1 − exp(−D_−k²/2D0²)], "
                  "where D_k, D_−k are the distances to the k-th spike and its conjugate-symmetric partner. "
                  "Spikes are detected automatically: log-spectrum minus a 31×31 median background, local maxima (9×9) "
                  "above 3.0 log units (about 20× in magnitude), and a radius of 12 around DC is never touched. "
                  "Metrics: noise energy left = spectral energy remaining within 2D0 of the spikes; "
                  "correlation = Pearson correlation with the clean image (flower1 / animals in greyscale).")

    noise_desc = {
        "noisy_flower1_horizontal": "Horizontal Stripes, period about 10 px",
        "noisy_flower1_vertical": "Vertical Stripes, period 10 px",
        "diag_noisy_animals": "Diagonal Stripes",
    }
    figs_info = [
        ("noisy_flower1_horizontal", 10, 11, 12),
        ("noisy_flower1_vertical", 11, 13, 14),
        ("diag_noisy_animals", 12, 15, 16),
    ]

    for name, t_num, f_num1, f_num2 in figs_info:
        d0 = PARAMS[name]["notch_D0"]
        peaks = PARAMS[name]["notch_centres_(du,dv)_and_conjugates"]
        c = CORR[name]
        ck = list(c.keys())
        rows3 = P3[name]["rows"]
        rows = [
            ["Original Noisy", "N/A", "100.00", f"{c[ck[0]]:.3f}"],
            ["Ideal Notch-Reject", f"D0 = {d0}", f"{rows3['ideal']['noise_energy_left_%']:.2f}", f"{c[ck[1]]:.3f}"],
            ["Butterworth Notch-Reject", f"n = 2, D0 = {d0}", f"{rows3['butterworth']['noise_energy_left_%']:.2f}", f"{c[ck[2]]:.3f}"],
            ["Gaussian Notch-Reject (Optimal)", f"D0 = {d0}, {len(peaks)} pairs", f"{rows3['gaussian']['noise_energy_left_%']:.2f}", f"{c[ck[3]]:.3f}"],
            ["Gaussian Band-Reject", ck[4].split("reject ")[1], "—", f"{c[ck[4]]:.3f}"],
            ["Gaussian Low-pass", ck[5].split("low-pass ")[1], "—", f"{c[ck[5]]:.3f}"],
        ]
        add_h2(doc, f"3.{figs_info.index((name, t_num, f_num1, f_num2)) + 1} Image: {name} ({noise_desc[name]})")
        add_styled_table(doc, f"Table {t_num}. Quantitative performance on {name}",
                         ["Filter Algorithm", "Parameters", "Noise Energy Left (%)", "Correlation with Clean"],
                         rows, col_widths=[2.4, 1.6, 1.4, 1.4], best_idx=3)
        add_image_figure(doc, f"results/part3/grid_{name}.png",
                         f"Figure {f_num1}. Gaussian notch-reject result on {name}: input, output, mask, spectra before/after and detected spikes.",
                         width_in=5.6)
        add_image_figure(doc, f"results/part3/comparison/compare_{name}.png",
                         f"Figure {f_num2}. Visual comparison of filters on {name} (top: result, bottom: H(u,v)).",
                         width_in=6.0)
        doc.add_page_break()

    # 3.4 Performance Analysis & 3.5 Parameters
    add_h2(doc, "3.4 Performance Analysis & Discussion")
    add_h3(doc, "3.4.1 Analytical Observations")
    add_note(doc,
             "• Gaussian Notch Superiority: Among the notch filters, the Gaussian notch leaves the least residual noise "
             "energy across all three test images and eliminates Gibbs ringing completely (whereas the ideal notch produces "
             "visible ringing halos due to sharp frequency cutoffs). It achieves the highest correlation among all tested notch types.\n"
             "• Band-Reject Selectivity: The band-reject filter attenuates an entire frequency ring, inevitably eliminating "
             "legitimate structural image details located at the same radius. It functions acceptably only when periodic noise "
             "components happen to lie along a single concentric circle (as approximately observed in the vertical stripe image), "
             "but degrades badly for multi-component or diagonal patterns.\n"
             "• Global Low-Pass Limitations: A global low-pass filter blurs the entire image without selectively isolating noise "
             "spikes. Its apparent numerical correlation on the animals image is an artifact of the lower-resolution ground truth "
             "(animals.jpg is 276×183 upsampled to 432×288); visually, as shown in Figure 16, the Gaussian notch filter preserves "
             "crisp animal fur textures whereas low-pass filtering creates severe, unacceptable blur.\n"
             "• Physical Clipping Constraint: Approximately 15% of the pixels in the noisy flower sky are heavily saturated at "
             "intensity 255. Because sensor clipping is a non-linear operation, it destroys signal information irrevocably. "
             "Faint remnant banding remains in the clipped white highlights across all linear frequency filters tested (including "
             "wider cutoffs D0 = 4, 8, 12, additional harmonics, and continuous directional notch strips), while the unclipped "
             "landscape regions are restored cleanly.")

    add_h3(doc, "3.5 Specification of All Part 3 Parameters")
    prow = []
    for name in ["noisy_flower1_horizontal", "noisy_flower1_vertical", "diag_noisy_animals"]:
        p = PARAMS[name]
        pk = p["notch_centres_(du,dv)_and_conjugates"]
        pk_s = ", ".join(f"±({a},{b})" for a, b in pk)
        prow.append([name, f"{p['image_size_MxN'][0]}×{p['image_size_MxN'][1]}",
                     f"{p['num_notch_pairs']}", pk_s, f"{p['notch_D0']}"])
    add_styled_table(doc, "Table 13. Gaussian notch-reject parameters (u = row offset, v = column offset from the spectrum centre). "
                          "Detection settings for all images: protect radius = 12, threshold = 3.0 log units, median window = 31×31, NMS window = 9×9.",
                     ["Image", "Size (M×N)", "Notch Pairs", "Notch Centres (u, v)", "D0"],
                     prow, col_widths=[1.8, 0.9, 0.9, 2.7, 0.5])
    doc.add_page_break()

    # ---------------- SECTION 4: FILTER SELECTION MATRIX ----------------
    add_h1(doc, "4. Comprehensive Filter Selection Matrix")
    matrix_rows = [
        ["flower1 – smoothing", "Fine texture / noise reduction",
         "Gaussian LPF, D0 = 100", "Highest PSNR (22.34 dB) of all low-pass settings; smooth transfer function so no Gibbs ringing (kernel ≥ 0)."],
        ["flower1 – edges", "Edge / detail extraction",
         "Gaussian HPF, D0 = 50", "Removes 84% of AC energy (illumination, colour regions) and keeps tree and cloud outlines without ideal-filter halos."],
        ["animals – smoothing", "Fine texture / noise reduction",
         "Gaussian LPF, D0 = 100", "PSNR 37.42 dB, a near-lossless soft image. A small image (276×183) needs relatively larger cutoffs."],
        ["animals – edges", "Edge / detail extraction",
         "Gaussian HPF, D0 = 10", "At D0 ≥ 50 more than 97% of the energy is removed in this small image; D0 = 10 keeps clear outlines."],
        ["noisy_flower1_horizontal", "Horizontal periodic stripes",
         "Gaussian notch-reject, D0 = 4 at (±69,0), (±139,0)",
         "Stripe energy sits on the vertical frequency axis (fundamental + 2nd harmonic); notches remove 97.3% of it and keep the rest of the spectrum."],
        ["noisy_flower1_vertical", "Vertical periodic stripes",
         "Gaussian notch-reject, D0 = 4 at (0,±96), (0,±192)",
         "Stripe energy sits on the horizontal frequency axis; 98.9% of it is removed."],
        ["diag_noisy_animals", "Diagonal periodic stripes",
         "Gaussian notch-reject, D0 = 3, 17 pairs (main ±(37,28))",
         "Spikes lie off-axis at many radii, so a band-reject cannot isolate them; per-spike notches remove 98.7% of the noise energy."],
    ]
    add_styled_table(doc, "Table 14. Comprehensive filter selection matrix for all images and operational objectives",
                     ["Image / Task", "Identified Artifact / Goal", "Recommended Filter & Size", "Physical / Mathematical Rationale"],
                     matrix_rows, col_widths=[1.5, 1.5, 1.7, 2.1])
    doc.add_page_break()

    # ---------------- SECTION 5: CODE PART ----------------
    add_h1(doc, "CODE PART")
    code_text = open(os.path.join(HERE, "hw4.py")).read()

    # Create shaded code box
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = tbl.rows[0].cells[0]
    set_cell_shading(c, "1E1E1E")
    set_cell_margins(c, top=140, bottom=140, left=160, right=160)
    c.width = Inches(6.8)

    cp = c.paragraphs[0]
    cp.paragraph_format.space_before = Pt(0)
    cp.paragraph_format.space_after = Pt(0)
    cp.paragraph_format.line_spacing = 1.05
    c_run = cp.add_run(code_text)
    c_run.font.name = "Consolas"
    c_run.font.size = Pt(7.0)
    c_run.font.color.rgb = RGBColor(0xD4, 0xD4, 0xD4)

    out_docx = os.path.join(HERE, "REPORT.docx")
    doc.save(out_docx)
    print("Successfully wrote", out_docx)


if __name__ == "__main__":
    build_docx()
