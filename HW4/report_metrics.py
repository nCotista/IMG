"""
Quantitative metrics + extra figures used in the report (REPORT.pdf).
Run after hw4.py:   python report_metrics.py
Writes results/report/metrics.json and a few extra figures.
"""
import json
import os

import numpy as np

import hw4
from hw4 import (IMAGES, NOISY, RADII, FILTERS, PART3_PARAMS, OUT, read, cv2, plt,
                 apply_filter, spectrum, to_uint8_clip, ideal_lowpass,
                 gaussian_lowpass, find_noise_peaks, notch_reject, distance_grid)

REP = os.path.join(OUT, "report")
os.makedirs(REP, exist_ok=True)


def ac_energy_kept(gray, H):
    F = spectrum(gray)
    D = distance_grid(gray.shape)
    ac = D > 0                                     # ignore the DC term
    return 100.0 * np.sum(np.abs(H[ac] * F[ac]) ** 2) / np.sum(np.abs(F[ac]) ** 2)


def psnr(a, b):
    mse = np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2)
    return 10 * np.log10(255.0 ** 2 / mse) if mse > 0 else float("inf")


def lap_var(img):
    return float(cv2.Laplacian(img.astype(np.float64), cv2.CV_64F).var())


def parts_1_2():
    m = {}
    for name, path in IMAGES.items():
        img = read(path)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        m[name] = {"original": {"lap_var": round(lap_var(gray), 2)}}
        for fkey, (_, build, pname, _, is_hp) in FILTERS.items():
            for r in RADII:
                H = build(gray.shape, r)
                g = apply_filter(gray, H)
                row = {"ac_energy_kept_%": round(ac_energy_kept(gray, H), 2),
                       "lap_var": round(lap_var(g), 2)}
                if is_hp:
                    row["mean_abs_response"] = round(float(np.mean(np.abs(g))), 2)
                else:
                    row["psnr_dB"] = round(psnr(to_uint8_clip(g), gray), 2)
                m[name][f"{fkey}_{pname}{r}"] = row
    return m


def ringing_experiment():
    """Ideal vs Gaussian LPF at the same cutoff (50): spatial kernels + scanline."""
    img = read(IMAGES["flower1"], gray=True)
    res = {}
    fig, ax = plt.subplots(1, 2, figsize=(13, 4))
    for label, H, c in [("Ideal LPF r=50", ideal_lowpass(img.shape, 50), "tab:red"),
                        ("Gaussian LPF D0=50", gaussian_lowpass(img.shape, 50), "tab:blue")]:
        h = np.real(np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(H))))
        h /= h.max()
        M, N = h.shape
        prof = h[M // 2, N // 2 - 40:N // 2 + 41]
        ax[0].plot(np.arange(-40, 41), prof, c, label=label)
        res[label] = {"kernel_min_over_max": round(float(h.min()), 4)}
        out = to_uint8_clip(apply_filter(img, H))
        ax[1].plot(out[:, 700], c, lw=1, label=label)
    ax[1].plot(img[:, 700], "k", lw=0.6, alpha=0.5, label="original")
    ax[0].axhline(0, color="k", lw=0.5)
    ax[0].set_title("Spatial kernel h(x) (centre row, normalised)")
    ax[0].set_xlabel("pixel offset"); ax[0].legend()
    ax[1].set_title("Intensity scanline, column 700 of flower1")
    ax[1].set_xlabel("row"); ax[1].legend()
    fig.tight_layout()
    fig.savefig(os.path.join(REP, "ringing_proof.png"), dpi=150)
    plt.close(fig)

    # side-by-side crop of the tree line
    a = to_uint8_clip(apply_filter(img, ideal_lowpass(img.shape, 50)))[150:400, 550:960]
    b = to_uint8_clip(apply_filter(img, gaussian_lowpass(img.shape, 50)))[150:400, 550:960]
    fig, ax = plt.subplots(1, 2, figsize=(12, 3.8))
    for x, im, t in [(ax[0], a, "Ideal LPF r=50 (ringing halos)"),
                     (ax[1], b, "Gaussian LPF D0=50 (no ringing)")]:
        x.imshow(im, cmap="gray"); x.set_title(t); x.axis("off")
    fig.tight_layout(pad=1.5)
    fig.savefig(os.path.join(REP, "ringing_crop.png"), dpi=150)
    plt.close(fig)
    return res


def part3():
    out = {}
    for name, path in NOISY.items():
        prm = PART3_PARAMS[name]
        gray = read(path, gray=True)
        peaks = find_noise_peaks(gray, prm["protect"], prm["thresh"], prm["win"], prm["nms"])
        F = spectrum(gray)
        M, N = gray.shape
        V, U = np.meshgrid(np.arange(N) - N // 2, np.arange(M) - M // 2)
        near = np.zeros(gray.shape, bool)
        for du, dv in peaks:
            for su, sv in ((du, dv), (-du, -dv)):
                near |= (U - su) ** 2 + (V - sv) ** 2 <= (2 * prm["d0"]) ** 2
        e0 = np.sum(np.abs(F[near]) ** 2)
        rows = {}
        for kind in ("ideal", "butterworth", "gaussian"):
            H = notch_reject(gray.shape, peaks, prm["d0"], kind)
            rows[kind] = {
                "noise_energy_left_%": round(100 * np.sum(np.abs(H[near] * F[near]) ** 2) / e0, 2),
                "image_ac_energy_kept_%": round(ac_energy_kept(gray, H), 2),
            }
        out[name] = {"peaks": peaks, "rows": rows}
    return out


if __name__ == "__main__":
    metrics = {"parts_1_2": parts_1_2(), "ringing": ringing_experiment(), "part3": part3()}
    scores = os.path.join(OUT, "part3", "comparison", "scores.json")
    if os.path.exists(scores):
        metrics["part3_correlation"] = json.load(open(scores))
    with open(os.path.join(REP, "metrics.json"), "w") as f:
        json.dump(metrics, f, indent=1)
    print(json.dumps(metrics, indent=1))
