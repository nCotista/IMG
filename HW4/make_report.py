"""
Builds REPORT.pdf (same structure as the demo report) from the results of
hw4.py and report_metrics.py.

    python hw4.py && python report_metrics.py && python make_report.py
"""
import json
import os

import pymupdf
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "results")
M = json.load(open(os.path.join(R, "report", "metrics.json")))
P12 = M["parts_1_2"]
P3 = M["part3"]
CORR = M["part3_correlation"]
PARAMS = json.load(open(os.path.join(R, "part3", "parameters.json")))

CSS = """
body { font-family: sans-serif; font-size: 10pt; color: #222; }
h1.title { color: #1F4E79; font-size: 22pt; text-align: center; margin-top: 30pt; }
p.sub { text-align: center; color: #555; font-size: 11pt; }
h1 { color: #1F4E79; font-size: 15pt; margin-top: 4pt; margin-bottom: 6pt; }
h2 { color: #2E75B6; font-size: 12pt; margin-top: 10pt; margin-bottom: 4pt; }
h3 { color: #1F4E79; font-size: 10.5pt; margin-top: 8pt; margin-bottom: 4pt; }
p.cap-t { font-weight: bold; font-size: 9.5pt; margin-bottom: 3pt; }
p.cap-f { font-style: italic; font-size: 8.5pt; text-align: center; color: #333; margin-top: 3pt; }
table { border-collapse: collapse; width: 100%; font-size: 8.5pt; border-top: 2px solid #1F4E79; border-bottom: 2px solid #1F4E79; }
th { color: #1F4E79; font-weight: bold; text-align: left; padding: 5pt; border-bottom: 1.5px solid #1F4E79; }
td { padding: 4.5pt; border-bottom: 0.5px solid #CCCCCC; }
td.best { color: #1F4E79; font-weight: bold; }
.pb { page-break-before: always; }
p.note { font-size: 9pt; }
pre { font-family: monospace; font-size: 6.6pt; background-color: #1E1E1E; color: #D4D4D4; padding: 6pt; }
"""


def table(caption, header, rows, best_idx=None):
    h = f'<p class="cap-t">{caption}</p><table><tr>' + "".join(f"<th>{c}</th>" for c in header) + "</tr>"
    for i, r in enumerate(rows):
        cells = []
        for j, c in enumerate(r):
            if j == 0 and best_idx is not None and i in (best_idx if isinstance(best_idx, (list, tuple)) else [best_idx]):
                cells.append(f'<td class="best">{c}</td>')
            elif j == 0 and i == 0:
                cells.append(f"<td><b>{c}</b></td>")
            else:
                cells.append(f"<td>{c}</td>")
        h += "<tr>" + "".join(cells) + "</tr>"
    return h + "</table>"


def fig(path, caption, width=500):
    return (f'<p style="text-align:center"><img src="{path}" width="{width}"/></p>'
            f'<p class="cap-f">{caption}</p>')


# --------------------------------------------------------------------------
# Parts 1 / 2 tables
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


def lp_table(img, kind, pname, n, label):
    o = P12[img]["original"]
    rows = [["Original", "N/A", "100.00", "&#8734;", f"{o['lap_var']:.2f}", "Reference"]]
    for r in (10, 50, 100):
        m = P12[img][f"{kind}_lowpass_{pname}{r}"]
        rows.append([f"{label} Low-pass" + (" (Optimal)" if r == 100 else ""),
                     f"{pname.replace('D0', 'D<sub>0</sub>')} = {r}",
                     f"{m['ac_energy_kept_%']:.2f}", f"{m['psnr_dB']:.2f}",
                     f"{m['lap_var']:.2f}", LP_OBS[img][r]])
    return table(f"Table {n}. Quantitative performance of the {label} low-pass filter on {img}",
                 ["Filter", "Parameter", "AC Energy Kept (%)", "PSNR vs Original (dB)",
                  "Laplacian Variance (Sharpness)", "Observation"], rows, best_idx=3)


def hp_table(img, kind, pname, n, label, best_r):
    rows = [["Original", "N/A", "100.00", "N/A", "Reference"]]
    for r in (10, 50, 100):
        m = P12[img][f"{kind}_highpass_{pname}{r}"]
        rows.append([f"{label} High-pass" + (" (Optimal)" if r == best_r else ""),
                     f"{pname.replace('D0', 'D<sub>0</sub>')} = {r}",
                     f"{m['ac_energy_kept_%']:.2f}", f"{m['mean_abs_response']:.2f}",
                     HP_OBS[img][r]])
    return table(f"Table {n}. Quantitative performance of the {label} high-pass filter on {img}",
                 ["Filter", "Parameter", "AC Energy Passed (%)", "Mean |g| (Edge Strength)",
                  "Observation"], rows, best_idx=[1 + (10, 50, 100).index(best_r)])


def part_sections(part_no, kind, pname, label, folder, tno, fno, title, intro):
    html = f'<h1 class="pb">{part_no}. {title}</h1><p class="note">{intro}</p>'
    sec = 1
    for img in ("flower1", "animals"):
        best_hp = 50 if img == "flower1" else 10
        html += f'<h2>{part_no}.{sec} Image {sec // 2 + 1}: {img} &#8211; {label} Low-pass</h2>'
        html += lp_table(img, kind, pname, tno, label); tno += 1
        html += fig(f"results/{folder}/grid_{img}_{kind}_lowpass.png",
                    f"Figure {fno}. {label} low-pass results on {img} ({pname} = 10, 50, 100) "
                    f"with log spectrum and masks H(u,v)."); fno += 1
        sec += 1
        html += f'<h2 class="pb">{part_no}.{sec} Image {sec // 2}: {img} &#8211; {label} High-pass</h2>'
        html += hp_table(img, kind, pname, tno, label, best_hp); tno += 1
        html += fig(f"results/{folder}/grid_{img}_{kind}_highpass.png",
                    f"Figure {fno}. {label} high-pass results on {img} ({pname} = 10, 50, 100). "
                    f"Outputs are min-max stretched for display."); fno += 1
        sec += 1
        if img == "flower1":
            html += '<p class="pb"></p>'
    return html, tno, fno, sec


def build_html():
    h = ('<h1 class="title">Assignment #4: Frequency-Domain Filtering &amp;<br/>'
         'Periodic Noise Removal Report</h1>')

    # ---------------- Part 1
    s, tno, fno, sec = part_sections(
        1, "ideal", "r", "Ideal (Notch)", "part1", 1, 1, "Part 1: Notch (Ideal) Filters",
        "Each image is transformed with F(u,v) = shift(DFT(f)), multiplied by H(u,v) and "
        "transformed back with g = Re(IDFT(ishift(H&#183;F))). Colour images are filtered per "
        "channel. Ideal LPF: H = 1 if D(u,v) &#8804; r, else 0. Ideal HPF: H = 0 if "
        "D(u,v) &#8804; r, else 1. D(u,v) is the distance from the centre of the spectrum.")
    h += s

    # ringing experiment
    rg = M["ringing"]
    h += f'<h1 class="pb">EXPERIMENT ON RINGING</h1>'
    h += (f'<h3>1.{sec} Proof of the Gibbs / Ringing Effect: Ideal vs Gaussian Low-pass at the '
          f'Same Cutoff (50)</h3>')
    h += table(f"Table {tno}. Spatial-domain kernel comparison (flower1, cutoff = 50)",
               ["Filter", "Cutoff", "Kernel min / max (negative lobe)", "Effect in Image"],
               [["Ideal (Notch) LPF", "r = 50", f"{rg['Ideal LPF r=50']['kernel_min_over_max']:.4f}",
                 "Sinc-like kernel with negative side lobes &#8594; ripples / halos parallel to edges"],
                ["Gaussian LPF (Optimal)", "D<sub>0</sub> = 50",
                 f"{abs(rg['Gaussian LPF D0=50']['kernel_min_over_max']):.4f}",
                 "Kernel is a positive Gaussian &#8594; smooth blur, no ringing"]], best_idx=1)
    tno += 1
    h += fig("results/report/ringing_crop.png",
             f"Figure {fno}. Tree line of flower1: ringing halos from the ideal LPF (left) vs "
             f"the clean Gaussian LPF (right)."); fno += 1
    h += fig("results/report/ringing_proof.png",
             f"Figure {fno}. Left: spatial kernels (the ideal kernel oscillates below zero). "
             f"Right: intensity scanline, where the ideal LPF overshoots and undershoots at edges."); fno += 1

    # ---------------- Part 2
    s, tno, fno, _ = part_sections(
        2, "gaussian", "D0", "Gaussian", "part2", tno, fno, "Part 2: Gaussian Filters",
        "Gaussian LPF: H(u,v) = exp(&#8722;D&#178;(u,v) / 2D<sub>0</sub>&#178;). "
        "Gaussian HPF: H(u,v) = 1 &#8722; exp(&#8722;D&#178;(u,v) / 2D<sub>0</sub>&#178;). "
        "For the same cutoff the Gaussian filters keep slightly less energy than the ideal ones "
        "(their transition is gradual), but they produce no ringing artifacts.")
    h += s

    # ---------------- Part 3
    h += '<h1 class="pb">3. Part 3: Periodic Noise Removal</h1>'
    h += ('<p class="note">Periodic noise shows up as isolated bright spikes in the spectrum. The '
          'chosen filter is a <b>Gaussian notch-reject filter</b>: '
          'H<sub>NR</sub>(u,v) = &#928;<sub>k</sub> [1 &#8722; e<sup>&#8722;D<sub>k</sub>&#178;/2D<sub>0</sub>&#178;</sup>]'
          '[1 &#8722; e<sup>&#8722;D<sub>&#8722;k</sub>&#178;/2D<sub>0</sub>&#178;</sup>], '
          'where D<sub>k</sub>, D<sub>&#8722;k</sub> are the distances to the k-th spike and its '
          'conjugate-symmetric partner. Spikes are detected automatically: log-spectrum minus a '
          '31&#215;31 median background, local maxima (9&#215;9) above 3.0 log units (about 20&#215; '
          'in magnitude), and a radius of 12 around DC is never touched. '
          'Metrics: <i>noise energy left</i> = spectral energy remaining within 2D<sub>0</sub> of the '
          'spikes; <i>correlation</i> = Pearson correlation with the clean image '
          '(flower1 / animals in greyscale, resized to the noisy size).</p>')
    noise_desc = {
        "noisy_flower1_horizontal": "Horizontal Stripes, period about 10 px",
        "noisy_flower1_vertical": "Vertical Stripes, period 10 px",
        "diag_noisy_animals": "Diagonal Stripes",
    }
    for i, name in enumerate(["noisy_flower1_horizontal", "noisy_flower1_vertical",
                              "diag_noisy_animals"], start=1):
        d0 = PARAMS[name]["notch_D0"]
        peaks = PARAMS[name]["notch_centres_(du,dv)_and_conjugates"]
        c = CORR[name]
        ck = list(c.keys())
        rows3 = P3[name]["rows"]
        rows = [["Original Noisy", "N/A", "100.00", f"{c[ck[0]]:.3f}"],
                ["Ideal Notch-Reject", f"D<sub>0</sub> = {d0}", f"{rows3['ideal']['noise_energy_left_%']:.2f}", f"{c[ck[1]]:.3f}"],
                ["Butterworth Notch-Reject", f"n = 2, D<sub>0</sub> = {d0}", f"{rows3['butterworth']['noise_energy_left_%']:.2f}", f"{c[ck[2]]:.3f}"],
                ["Gaussian Notch-Reject (Optimal)", f"D<sub>0</sub> = {d0}, {len(peaks)} pairs", f"{rows3['gaussian']['noise_energy_left_%']:.2f}", f"{c[ck[3]]:.3f}"],
                ["Gaussian Band-Reject", ck[4].split("reject ")[1].replace("C0", "C<sub>0</sub>"), "&#8212;", f"{c[ck[4]]:.3f}"],
                ["Gaussian Low-pass", ck[5].split("low-pass ")[1].replace("D0", "D<sub>0</sub>"), "&#8212;", f"{c[ck[5]]:.3f}"]]
        pb = ' class="pb"' if i > 1 else ""
        h += f'<h2{pb}>3.{i} Image {i}: {name} ({noise_desc[name]})</h2>'
        h += table(f"Table {tno}. Quantitative performance on {name}",
                   ["Filter Algorithm", "Parameters", "Noise Energy Left (%)",
                    "Correlation with Clean"], rows, best_idx=3); tno += 1
        h += fig(f"results/part3/grid_{name}.png",
                 f"Figure {fno}. Gaussian notch-reject result on {name}: input, output, mask, "
                 f"spectra before/after and detected spikes.", width=410); fno += 1
        h += fig(f"results/part3/comparison/compare_{name}.png",
                 f"Figure {fno}. Visual comparison of filters on {name} (top: result, bottom: H(u,v)).", width=440); fno += 1

    h += '<h2 class="pb">3.4 Performance Analysis &amp; Discussion</h2>'
    h += ('<h3>3.4.1 Analytical Observations</h3><p class="note">'
          '&#8226; <b>Gaussian Notch Superiority:</b> Among the notch filters, the Gaussian notch leaves the least residual noise energy across all three test images and eliminates Gibbs ringing completely (whereas the ideal notch produces visible ringing halos due to sharp frequency cutoffs). It achieves the highest correlation among all tested notch types.<br/>'
          '&#8226; <b>Band-Reject Selectivity:</b> The band-reject filter attenuates an entire frequency ring, inevitably eliminating legitimate structural image details located at the same radius. It functions acceptably only when periodic noise components happen to lie along a single concentric circle (as approximately observed in the vertical stripe image), but degrades badly for multi-component or diagonal patterns.<br/>'
          '&#8226; <b>Global Low-Pass Limitations:</b> A global low-pass filter blurs the entire image without selectively isolating noise spikes. Its apparent numerical correlation on the animals image is an artifact of the lower-resolution ground truth (animals.jpg is 276&#215;183 upsampled to 432&#215;288); visually, as shown in Figure 16, the Gaussian notch filter preserves crisp animal fur textures whereas low-pass filtering creates severe, unacceptable blur.<br/>'
          '&#8226; <b>Physical Clipping Constraint:</b> Approximately 15% of the pixels in the noisy flower sky are heavily saturated at intensity 255. Because sensor clipping is a non-linear operation, it destroys signal information irrevocably. Faint remnant banding remains in the clipped white highlights across all linear frequency filters tested (including wider cutoffs D<sub>0</sub> = 4, 8, 12, additional harmonics, and continuous directional notch strips), while the unclipped landscape regions are restored cleanly.</p>')

    # parameters table
    prow = []
    for name in ["noisy_flower1_horizontal", "noisy_flower1_vertical", "diag_noisy_animals"]:
        p = PARAMS[name]
        pk = p["notch_centres_(du,dv)_and_conjugates"]
        pk_s = ", ".join(f"&#177;({a},{b})" for a, b in pk)
        prow.append([name, f"{p['image_size_MxN'][0]}&#215;{p['image_size_MxN'][1]}",
                     f"{p['num_notch_pairs']}", pk_s, f"{p['notch_D0']}"])
    h += '<h3>3.5 Specification of All Part 3 Parameters</h3>'
    h += table(f"Table {tno}. Gaussian notch-reject parameters (u = row offset, v = column offset "
               f"from the spectrum centre). Detection settings for all images: protect radius = 12, "
               f"threshold = 3.0 log units, median window = 31&#215;31, NMS window = 9&#215;9.",
               ["Image", "Size (M&#215;N)", "Notch Pairs", "Notch Centres (u, v)", "D<sub>0</sub>"],
               prow); tno += 1

    # ---------------- Matrix
    h += '<h1 class="pb">4. Comprehensive Filter Selection Matrix</h1>'
    h += table("", ["Image / Task", "Identified Artifact / Goal", "Recommended Filter &amp; Size",
                    "Physical / Mathematical Rationale"], [
        ["flower1 &#8211; smoothing", "Fine texture / noise reduction",
         "Gaussian LPF, D<sub>0</sub> = 100", "Highest PSNR (22.34 dB) of all low-pass settings; smooth "
         "transfer function so no Gibbs ringing (kernel &#8805; 0)."],
        ["flower1 &#8211; edges", "Edge / detail extraction",
         "Gaussian HPF, D<sub>0</sub> = 50", "Removes 84% of AC energy (illumination, colour regions) "
         "and keeps tree and cloud outlines without ideal-filter halos."],
        ["animals &#8211; smoothing", "Fine texture / noise reduction",
         "Gaussian LPF, D<sub>0</sub> = 100", "PSNR 37.42 dB, a near-lossless soft image. A small "
         "image (276&#215;183) needs relatively larger cutoffs."],
        ["animals &#8211; edges", "Edge / detail extraction",
         "Gaussian HPF, D<sub>0</sub> = 10", "At D<sub>0</sub> &#8805; 50 more than 97% of the energy is "
         "removed in this small image; D<sub>0</sub> = 10 keeps clear outlines."],
        ["noisy_flower1_horizontal", "Horizontal periodic stripes",
         "Gaussian notch-reject, D<sub>0</sub> = 4 at (&#177;69,0), (&#177;139,0)",
         "Stripe energy sits on the vertical frequency axis (fundamental + 2nd harmonic); notches "
         "remove 97.3% of it and keep the rest of the spectrum."],
        ["noisy_flower1_vertical", "Vertical periodic stripes",
         "Gaussian notch-reject, D<sub>0</sub> = 4 at (0,&#177;96), (0,&#177;192)",
         "Stripe energy sits on the horizontal frequency axis; 98.9% of it is removed."],
        ["diag_noisy_animals", "Diagonal periodic stripes",
         "Gaussian notch-reject, D<sub>0</sub> = 3, 17 pairs (main &#177;(37,28))",
         "Spikes lie off-axis at many radii, so a band-reject cannot isolate them; per-spike "
         "notches remove 98.7% of the noise energy."],
    ])

    # ---------------- Code
    code = open(os.path.join(HERE, "hw4.py")).read()
    fmt = HtmlFormatter(noclasses=True, style="monokai", nobackground=True)
    code_html = highlight(code, PythonLexer(), fmt)
    code_html = code_html.replace('<div class="highlight"', '<div').replace("<pre", '<pre', 1)
    h += '<h1 class="pb">CODE PART</h1>' + code_html
    return h


def render(html, out_pdf):
    story = pymupdf.Story(html=html, user_css=CSS, archive=pymupdf.Archive(HERE))
    writer = pymupdf.DocumentWriter(out_pdf)
    mediabox = pymupdf.paper_rect("a4")
    where = mediabox + (54, 54, -54, -54)
    more = True
    while more:
        dev = writer.begin_page(mediabox)
        more, _ = story.place(where)
        story.draw(dev)
        writer.end_page()
    writer.close()

    # Losslessly optimize size
    doc = pymupdf.open(out_pdf)
    tmp_path = out_pdf + ".tmp"
    doc.save(tmp_path, garbage=4, deflate=True, clean=True)
    doc.close()
    os.replace(tmp_path, out_pdf)


if __name__ == "__main__":
    html = build_html()
    with open(os.path.join(HERE, "results", "report", "report.html"), "w") as f:
        f.write(f"<html><head><style>{CSS}</style></head><body>{html}</body></html>")
    out = os.path.join(HERE, "REPORT.pdf")
    render(html, out)
    print("wrote", out, "pages:", len(pymupdf.open(out)))
