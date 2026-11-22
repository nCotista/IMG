"""
Generates Assignment_4.ipynb - a clean, self-contained Jupyter notebook
implementing all three parts of the homework with inline visualizations.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def md_cell(text):
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" for line in text.strip().split("\n")]
    }


def code_cell(code):
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [line + "\n" for line in code.strip().split("\n")]
    }


cells = []

# Title & Intro
cells.append(md_cell("""# Assignment #4: Image Enhancement in Frequency Domain
**Due:** November 13, 2026

This notebook implements 2D Discrete Fourier Transform (DFT) frequency-domain image filtering for:
1. **Notch (Ideal) Low-Pass & High-Pass Filters** ($r = 10, 50, 100$)
2. **Gaussian Low-Pass & High-Pass Filters** ($D_0 = 10, 50, 100$)
3. **Gibbs Ringing Effect Proof & Spatial Kernel Analysis**
4. **Periodic Noise Removal** via Automatic Peak Detection and Gaussian Notch-Reject Filtering
"""))

# Cell 1: Imports and setup
cells.append(code_cell("""# Setup environment and imports
import os
import cv2
import numpy as np
import matplotlib.pyplot as plt

# Inline plotting configuration
%matplotlib inline
plt.rcParams['figure.dpi'] = 120

# Define input files
IMAGES = {
    "flower1": "flower1_6ae3576b64b96.jpg",
    "animals": "animals_6aebe3455ab04.jpg"
}

NOISY_IMAGES = {
    "noisy_flower1_horizontal": "Noisy_flower1_horizontal_6ae357914f9e6.jpg",
    "noisy_flower1_vertical": "Noisy_flower1_vertical_6ae357ac92cf7.jpg",
    "diag_noisy_animals": "diag_noisy_animals_6aebe358007ae.jpg"
}

RADII = [10, 50, 100]
"""))

# Cell 2: Core FFT and Filter Definitions
cells.append(md_cell("""## Mathematical Foundations & Filter Transfer Functions

For an image $f(x,y)$ of size $M \\times N$:
1. $F(u,v) = \\text{fftshift}(\\mathcal{F}\\{f(x,y)\\})$ moves the DC component to the center $(M/2, N/2)$.
2. $D(u,v) = \\sqrt{(u - M/2)^2 + (v - N/2)^2}$ is the Euclidean frequency distance from the center.
3. Filtered spectrum: $G(u,v) = H(u,v) \\cdot F(u,v)$.
4. Spatial reconstruction: $g(x,y) = \\text{Re}(\\mathcal{F}^{-1}\\{\\text{ifftshift}(G(u,v))\\})$.

### Transfer Functions:
* **Ideal Low-Pass:** $H(u,v) = 1$ if $D(u,v) \\le r$ else $0$
* **Ideal High-Pass:** $H(u,v) = 0$ if $D(u,v) \\le r$ else $1$
* **Gaussian Low-Pass:** $H(u,v) = e^{-D^2(u,v) / (2D_0^2)}$
* **Gaussian High-Pass:** $H(u,v) = 1 - e^{-D^2(u,v) / (2D_0^2)}$
"""))

cells.append(code_cell("""def distance_grid(shape):
    \"\"\"Computes distance D(u,v) from the center of the frequency spectrum.\"\"\"
    M, N = shape[:2]
    u = np.arange(M) - M // 2
    v = np.arange(N) - N // 2
    V, U = np.meshgrid(v, u)
    return np.sqrt(U**2 + V**2)

def ideal_lowpass(shape, r):
    return (distance_grid(shape) <= r).astype(np.float64)

def ideal_highpass(shape, r):
    return 1.0 - ideal_lowpass(shape, r)

def gaussian_lowpass(shape, d0):
    D = distance_grid(shape)
    return np.exp(-(D**2) / (2.0 * d0**2))

def gaussian_highpass(shape, d0):
    return 1.0 - gaussian_lowpass(shape, d0)

def spectrum(channel):
    \"\"\"Computes centered 2D FFT.\"\"\"
    return np.fft.fftshift(np.fft.fft2(channel.astype(np.float64)))

def apply_filter(img, H):
    \"\"\"Applies 2D frequency filter H to grayscale or multi-channel image.\"\"\"
    def filter_channel(ch):
        G = H * spectrum(ch)
        return np.real(np.fft.ifft2(np.fft.ifftshift(G)))

    if img.ndim == 2:
        return filter_channel(img)
    return np.dstack([filter_channel(img[..., c]) for c in range(img.shape[2])])

def to_uint8_clip(x):
    return np.clip(x, 0, 255).astype(np.uint8)

def to_uint8_norm(x):
    \"\"\"Min-max stretch to [0, 255] for zero-mean high-pass outputs.\"\"\"
    x = x - x.min()
    if x.max() > 0:
        x = x / x.max()
    return (x * 255).astype(np.uint8)
"""))

# Cell 3: Part 1 Execution
cells.append(md_cell("""## Part 1: Notch (Ideal) Filters
Running Ideal Low-Pass and High-Pass filtering for $r \\in \\{10, 50, 100\\}$ on `flower1.jpg` and `animals.jpg`.
"""))

cells.append(code_cell("""# Display function for filter comparison grids
def plot_filter_grid(img_name, filter_name, filter_func, radii, is_highpass=False):
    path = IMAGES[img_name]
    img_bgr = cv2.imread(path)
    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    
    fig, axes = plt.subplots(2, len(radii) + 1, figsize=(15, 7))
    
    # Original image & spectrum
    axes[0, 0].imshow(img_rgb)
    axes[0, 0].set_title(f"{img_name} (Original)")
    axes[0, 0].axis("off")
    
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    log_spec = np.log1p(np.abs(spectrum(gray)))
    axes[1, 0].imshow(log_spec, cmap="gray")
    axes[1, 0].set_title("log |F(u,v)|")
    axes[1, 0].axis("off")
    
    for i, r in enumerate(radii, start=1):
        H = filter_func(img_bgr.shape, r)
        filtered = apply_filter(img_bgr, H)
        out = to_uint8_norm(filtered) if is_highpass else to_uint8_clip(filtered)
        out_rgb = cv2.cvtColor(out, cv2.COLOR_BGR2RGB)
        
        axes[0, i].imshow(out_rgb)
        axes[0, i].set_title(f"{filter_name}, r={r}")
        axes[0, i].axis("off")
        
        axes[1, i].imshow(H, cmap="gray", vmin=0, vmax=1)
        axes[1, i].set_title(f"H(u,v), r={r}")
        axes[1, i].axis("off")
        
    plt.suptitle(f"{filter_name} Filtering on {img_name}", fontsize=14, fontweight="bold")
    plt.tight_layout()
    plt.show()

# Run Part 1
plot_filter_grid("flower1", "Ideal Low-pass", ideal_lowpass, RADII, is_highpass=False)
plot_filter_grid("flower1", "Ideal High-pass", ideal_highpass, RADII, is_highpass=True)
plot_filter_grid("animals", "Ideal Low-pass", ideal_lowpass, RADII, is_highpass=False)
plot_filter_grid("animals", "Ideal High-pass", ideal_highpass, RADII, is_highpass=True)
"""))

# Cell 4: Gibbs Ringing Proof
cells.append(md_cell("""## Proof of Gibbs Ringing Effect
Comparing the spatial impulse response (kernel $h(x,y)$) of Ideal LPF vs. Gaussian LPF:
* **Ideal LPF:** Sudden cutoff in frequency domain creates sinc-like side lobes in spatial domain ($h(x) < 0$), causing ringing halos along edges.
* **Gaussian LPF:** Fourier transform of a Gaussian is another Gaussian ($h(x) \\ge 0$ everywhere), guaranteeing zero ringing.
"""))

cells.append(code_cell("""# Spatial kernel cross-section & column scanline
img_flower = cv2.imread(IMAGES["flower1"], cv2.IMREAD_GRAYSCALE)
H_ideal = ideal_lowpass(img_flower.shape, 50)
H_gauss = gaussian_lowpass(img_flower.shape, 50)

h_ideal = np.real(np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(H_ideal))))
h_gauss = np.real(np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(H_gauss))))
h_ideal /= h_ideal.max()
h_gauss /= h_gauss.max()

M, N = h_ideal.shape
x_axis = np.arange(-40, 41)
ideal_prof = h_ideal[M//2, N//2 - 40 : N//2 + 41]
gauss_prof = h_gauss[M//2, N//2 - 40 : N//2 + 41]

fig, ax = plt.subplots(1, 2, figsize=(14, 4.5))

# Plot 1: Kernel profile
ax[0].plot(x_axis, ideal_prof, 'r-', label="Ideal LPF (r=50)")
ax[0].plot(x_axis, gauss_prof, 'b-', label="Gaussian LPF (D0=50)")
ax[0].axhline(0, color='k', linestyle='--', alpha=0.5)
ax[0].set_title("Spatial Kernel h(x) (Center Cross-Section)")
ax[0].set_xlabel("Pixel Offset")
ax[0].set_ylabel("Normalized Amplitude")
ax[0].legend()
ax[0].grid(True, alpha=0.3)

# Plot 2: Intensity scanline across flower1 column 700
out_ideal = to_uint8_clip(apply_filter(img_flower, H_ideal))
out_gauss = to_uint8_clip(apply_filter(img_flower, H_gauss))

ax[1].plot(img_flower[:, 700], color='gray', lw=0.7, alpha=0.6, label="Original")
ax[1].plot(out_ideal[:, 700], 'r-', lw=1.2, label="Ideal LPF (Overshoot/Undershoot)")
ax[1].plot(out_gauss[:, 700], 'b-', lw=1.2, label="Gaussian LPF (Monotonic)")
ax[1].set_title("Intensity Scanline (flower1, Column 700)")
ax[1].set_xlabel("Row")
ax[1].set_ylabel("Pixel Intensity")
ax[1].legend()
ax[1].grid(True, alpha=0.3)

plt.tight_layout()
plt.show()
"""))

# Cell 5: Part 2 Execution
cells.append(md_cell("""## Part 2: Gaussian Filters
Running Gaussian Low-Pass and High-Pass filtering for $D_0 \\in \\{10, 50, 100\\}$ on `flower1.jpg` and `animals.jpg`.
"""))

cells.append(code_cell("""# Run Part 2
plot_filter_grid("flower1", "Gaussian Low-pass", gaussian_lowpass, RADII, is_highpass=False)
plot_filter_grid("flower1", "Gaussian High-pass", gaussian_highpass, RADII, is_highpass=True)
plot_filter_grid("animals", "Gaussian Low-pass", gaussian_lowpass, RADII, is_highpass=False)
plot_filter_grid("animals", "Gaussian High-pass", gaussian_highpass, RADII, is_highpass=True)
"""))

# Cell 6: Part 3 Periodic Noise Removal
cells.append(md_cell("""## Part 3: Periodic Noise Removal
Periodic interference manifests as discrete, conjugate-symmetric frequency impulses (spikes).
We implement:
1. **Automated Peak Detection:** 2D median background subtraction ($31 \\times 31$), local non-maximum suppression ($9 \\times 9$), and DC protection zone.
2. **Gaussian Notch-Reject Filter:**
$$H_{NR}(u,v) = \\prod_{k} \\left[1 - e^{-D_k^2(u,v) / 2D_0^2}\\right] \\left[1 - e^{-D_{-k}^2(u,v) / 2D_0^2}\\right]$$
"""))

cells.append(code_cell("""def median_background(L, k=31):
    \"\"\"Computes smooth background floor of log-magnitude spectrum using 2D median filter.\"\"\"
    lo, hi = L.min(), L.max()
    L8 = ((L - lo) / (hi - lo) * 255).astype(np.uint8)
    return cv2.medianBlur(L8, k).astype(np.float64) / 255.0 * (hi - lo) + lo

def find_noise_peaks(gray, protect=12, thresh=3.0, win=31, nms=9):
    \"\"\"Automatically detects coordinates (du, dv) of periodic noise spikes.\"\"\"
    L = np.log1p(np.abs(spectrum(gray)))
    R = (L - median_background(L, win)).astype(np.float32)
    
    M, N = gray.shape
    D = distance_grid(gray.shape)
    R[D <= protect] = 0.0  # Protect low-frequency structural image information
    
    # Non-maximum suppression
    dilated = cv2.dilate(R, np.ones((nms, nms), np.uint8))
    candidates = (R >= dilated) & (R > thresh)
    ys, xs = np.nonzero(candidates)
    
    peaks = set()
    for y, x in zip(ys, xs):
        du, dv = int(y - M // 2), int(x - N // 2)
        # Keep canonical representative of conjugate pair
        key = (du, dv) if (du, dv) > (-du, -dv) else (-du, -dv)
        peaks.add(key)
    return sorted(peaks, key=lambda p: (p[0]**2 + p[1]**2))

def gaussian_notch_reject(shape, peaks, d0):
    \"\"\"Constructs composite Gaussian notch-reject transfer function.\"\"\"
    M, N = shape[:2]
    u = np.arange(M) - M // 2
    v = np.arange(N) - N // 2
    V, U = np.meshgrid(v, u)
    H = np.ones((M, N), dtype=np.float64)
    for du, dv in peaks:
        for su, sv in ((du, dv), (-du, -dv)):
            Dk2 = (U - su)**2 + (V - sv)**2
            H *= (1.0 - np.exp(-Dk2 / (2.0 * d0**2)))
    return H

# Run Denoising on All Three Test Images
part3_configs = {
    "noisy_flower1_horizontal": {"d0": 4, "desc": "Horizontal Stripes (T ≈ 10 px)"},
    "noisy_flower1_vertical": {"d0": 4, "desc": "Vertical Stripes (T = 10 px)"},
    "diag_noisy_animals": {"d0": 3, "desc": "Diagonal Periodic Stripes"}
}

for name, cfg in part3_configs.items():
    path = NOISY_IMAGES[name]
    img = cv2.imread(path)
    is_gray = np.allclose(img[..., 0], img[..., 2], atol=8)
    proc_img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if is_gray else img
    gray_for_fft = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    
    peaks = find_noise_peaks(gray_for_fft)
    H = gaussian_notch_reject(gray_for_fft.shape, peaks, cfg["d0"])
    denoised = to_uint8_clip(apply_filter(proc_img, H))
    
    # Visual grid
    fig, ax = plt.subplots(2, 3, figsize=(15, 8))
    show_in = cv2.cvtColor(img, cv2.COLOR_BGR2RGB) if img.ndim == 3 else img
    show_out = cv2.cvtColor(denoised, cv2.COLOR_BGR2RGB) if denoised.ndim == 3 else denoised
    
    ax[0, 0].imshow(show_in, cmap='gray' if show_in.ndim == 2 else None)
    ax[0, 0].set_title(f"Noisy Input ({cfg['desc']})")
    ax[0, 0].axis("off")
    
    ax[0, 1].imshow(show_out, cmap='gray' if show_out.ndim == 2 else None)
    ax[0, 1].set_title(f"Gaussian Notch-Reject Denoised (D0={cfg['d0']})")
    ax[0, 1].axis("off")
    
    ax[0, 2].imshow(H, cmap="gray", vmin=0, vmax=1)
    ax[0, 2].set_title(f"Transfer Function H_NR(u,v) ({len(peaks)} notch pairs)")
    ax[0, 2].axis("off")
    
    L_in = np.log1p(np.abs(spectrum(gray_for_fft)))
    gray_denoised = cv2.cvtColor(denoised, cv2.COLOR_BGR2GRAY) if denoised.ndim == 3 else denoised
    L_out = np.log1p(np.abs(spectrum(gray_denoised)))
    
    ax[1, 0].imshow(L_in, cmap="gray")
    ax[1, 0].set_title("log |F(u,v)| Noisy")
    ax[1, 0].axis("off")
    
    ax[1, 1].imshow(L_out, cmap="gray", vmin=L_in.min(), vmax=L_in.max())
    ax[1, 1].set_title("log |G(u,v)| Denoised")
    ax[1, 1].axis("off")
    
    ax[1, 2].imshow(L_in, cmap="gray")
    M_h, N_h = gray_for_fft.shape
    for du, dv in peaks:
        for su, sv in ((du, dv), (-du, -dv)):
            ax[1, 2].add_patch(plt.Circle((N_h // 2 + sv, M_h // 2 + su), 3 * cfg["d0"],
                                          color="r", fill=False, lw=1.0))
    ax[1, 2].set_title("Detected Noise Impulses")
    ax[1, 2].axis("off")
    
    plt.suptitle(f"Part 3 Denoising Pipeline: {name}", fontsize=14, fontweight="bold")
    plt.tight_layout()
    plt.show()
    print(f"[{name}] Detected {len(peaks)} notch pairs with D0={cfg['d0']}: {peaks}")
"""))

# Notebook JSON structure
notebook = {
    "cells": cells,
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3 (ipykernel)",
            "language": "python",
            "name": "python3"
        },
        "language_info": {
            "codemirror_mode": {"name": "ipython", "version": 3},
            "file_extension": ".py",
            "mimetype": "text/x-python",
            "name": "python",
            "nbformat": "4",
            "nbformat_minor": "2",
            "version": "3.14.0"
        }
    },
    "nbformat": 4,
    "nbformat_minor": 2
}

out_path = os.path.join(HERE, "Assignment_4.ipynb")
with open(out_path, "w") as f:
    json.dump(notebook, f, indent=2)

print("Successfully generated:", out_path)
