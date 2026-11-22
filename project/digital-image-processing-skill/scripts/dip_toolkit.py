"""
dip_toolkit.py - Comprehensive Classical Digital Image Processing Library
Grounded in Chapters 2-7:
  - Ch 2: Digital Image Fundamentals (Sampling, Quantization, Interpolation, Connectivity)
  - Ch 3: Spatial Domain Enhancement (Transforms, Histograms, Arithmetic/Logic, Spatial Filters)
  - Ch 4: Frequency Domain Enhancement (DFT, ILPF/BLPF/GLPF, IHPF/BHPF/GHPF, Laplacian, Homomorphic)
  - Ch 5: Image Restoration (Noise Models, Mean/Order/Adaptive Filters, Notch/Bandreject, Inverse & Wiener)
  - Ch 6: Color Image Processing (RGB/CMY/CMYK/HSI, Pseudocolor, Full-Color Filtering, Color Slicing/Segmentation)
  - Ch 7: Image Segmentation (Thresholding, Otsu, Adaptive, Region Growing, Split & Merge, Prewitt/Sobel/Roberts/LoG/Canny)
"""

import numpy as np
import cv2
from scipy import ndimage
from collections import deque


# =============================================================================
# CHAPTER 2: DIGITAL IMAGE FUNDAMENTALS
# =============================================================================

def inspect_image(img: np.ndarray) -> dict:
    """Inspect digital image dimensions (M x N), bit depth k, storage bits b = M*N*k, and dynamic range."""
    shape = img.shape
    M, N = shape[0], shape[1]
    channels = 1 if img.ndim == 2 else shape[2]
    item_bits = img.dtype.itemsize * 8
    total_bits = M * N * channels * item_bits
    return {
        "rows_M": M,
        "cols_N": N,
        "channels": channels,
        "dtype": str(img.dtype),
        "bits_per_channel_k": item_bits,
        "gray_levels_L": 2 ** item_bits if np.issubdtype(img.dtype, np.integer) else None,
        "storage_bits_b": total_bits,
        "min_level": float(np.min(img)),
        "max_level": float(np.max(img)),
        "dynamic_range": float(np.max(img) - np.min(img)),
        "mean_intensity": float(np.mean(img)),
        "std_intensity": float(np.std(img)),
    }


def quantize_gray_levels(img: np.ndarray, k_bits: int) -> np.ndarray:
    """Quantize an 8-bit image into L = 2^k gray levels mapped across [0, 255] (demonstrates false contouring)."""
    if not (1 <= k_bits <= 8):
        raise ValueError("k_bits must be between 1 and 8.")
    L = 2 ** k_bits
    img_f = img.astype(np.float64) / 255.0
    quantized = np.floor(img_f * L)
    quantized = np.clip(quantized, 0, L - 1)
    if L > 1:
        out = (quantized / (L - 1)) * 255.0
    else:
        out = quantized * 255.0
    return np.round(out).astype(np.uint8)


def subsample_image(img: np.ndarray, factor: int) -> np.ndarray:
    """Subsample image by deleting rows and columns (keep every `factor`-th row and col)."""
    if factor < 1:
        raise ValueError("factor must be >= 1")
    return img[::factor, ::factor].copy()


def pixel_replication_zoom(img: np.ndarray, factor: int) -> np.ndarray:
    """Zoom image by an integer factor via row and column pixel duplication."""
    if factor < 1:
        raise ValueError("factor must be >= 1")
    return np.repeat(np.repeat(img, factor, axis=0), factor, axis=1)


def zoom_shrink_image(img: np.ndarray, out_height: int, out_width: int, method: str = "bilinear") -> np.ndarray:
    """
    Zoom or shrink a digital image using explicit Nearest Neighbor or Bilinear Interpolation
    following Chapter 2 coordinate conventions.
    """
    M, N = img.shape[:2]
    if method == "nearest":
        row_idx = np.clip(np.round(np.linspace(0, M - 1, out_height)).astype(int), 0, M - 1)
        col_idx = np.clip(np.round(np.linspace(0, N - 1, out_width)).astype(int), 0, N - 1)
        return img[np.ix_(row_idx, col_idx)]
    elif method == "bilinear":
        x = np.linspace(0, M - 1, out_height)
        y = np.linspace(0, N - 1, out_width)
        x1 = np.floor(x).astype(int)
        x2 = np.clip(x1 + 1, 0, M - 1)
        y1 = np.floor(y).astype(int)
        y2 = np.clip(y1 + 1, 0, N - 1)

        dx = (x - x1)[:, None]
        dy = (y - y1)[None, :]
        if img.ndim == 3:
            dx = dx[:, :, None]
            dy = dy[:, :, None]

        Q11 = img[np.ix_(x1, y1)].astype(np.float64)
        Q21 = img[np.ix_(x2, y1)].astype(np.float64)
        Q12 = img[np.ix_(x1, y2)].astype(np.float64)
        Q22 = img[np.ix_(x2, y2)].astype(np.float64)

        # f(x,y) = a*dx + b*dy + c*dx*dy + d
        R1 = (1.0 - dx) * Q11 + dx * Q21
        R2 = (1.0 - dx) * Q12 + dx * Q22
        P = (1.0 - dy) * R1 + dy * R2
        return np.clip(np.round(P), 0, 255).astype(img.dtype) if np.issubdtype(img.dtype, np.integer) else P
    else:
        raise ValueError("method must be 'nearest' or 'bilinear'")


def connected_components_custom(img: np.ndarray, V: set = {1}, connectivity: str = "4") -> tuple[int, np.ndarray]:
    """
    Label connected components in a 2D image given adjacency set V and connectivity ('4', 'diagonal', or '8').
    """
    M, N = img.shape
    mask = np.isin(img, list(V))
    labels = np.zeros((M, N), dtype=np.int32)

    if connectivity == "4":
        offsets = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    elif connectivity == "diagonal":
        offsets = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
    elif connectivity == "8":
        offsets = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]
    else:
        raise ValueError("connectivity must be '4', 'diagonal', or '8'")

    current_label = 0
    for r in range(M):
        for c in range(N):
            if mask[r, c] and labels[r, c] == 0:
                current_label += 1
                q = deque([(r, c)])
                labels[r, c] = current_label
                while q:
                    cr, cc = q.popleft()
                    for dr, dc in offsets:
                        nr, nc = cr + dr, cc + dc
                        if 0 <= nr < M and 0 <= nc < N and mask[nr, nc] and labels[nr, nc] == 0:
                            labels[nr, nc] = current_label
                            q.append((nr, nc))
    return current_label, labels


def extract_boundary(binary_region: np.ndarray, connectivity: int = 4) -> np.ndarray:
    """Extract region boundary: pixels in R that have at least one neighbor not in R."""
    R = (binary_region > 0).astype(np.uint8)
    if connectivity == 4:
        kernel = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=np.uint8)
    else:
        kernel = np.ones((3, 3), dtype=np.uint8)
    eroded = cv2.erode(R, kernel, iterations=1)
    return R - eroded


# =============================================================================
# CHAPTER 3: IMAGE ENHANCEMENT IN THE SPATIAL DOMAIN
# =============================================================================

def negative_transform(img: np.ndarray, L: int = 256) -> np.ndarray:
    """Image negative: s = L - 1 - r."""
    return ((L - 1) - img).astype(img.dtype)


def log_transform(img: np.ndarray, c: float = None) -> np.ndarray:
    """Log transformation: s = c * log(1 + r), scaled to [0, 255] if c is None."""
    r = img.astype(np.float64)
    if c is None:
        c = 255.0 / np.log(1.0 + np.max(r) + 1e-12)
    s = c * np.log(1.0 + r)
    return np.clip(np.round(s), 0, 255).astype(np.uint8)


def gamma_transform(img: np.ndarray, gamma: float, c: float = 1.0) -> np.ndarray:
    """Power-law (gamma) transformation: s = c * r^gamma on normalized [0, 1] intensities."""
    r = img.astype(np.float64) / 255.0
    s = c * np.power(np.clip(r, 0.0, 1.0), gamma)
    return np.clip(np.round(s * 255.0), 0, 255).astype(np.uint8)


def contrast_stretch(img: np.ndarray, r1: float, s1: float, r2: float, s2: float) -> np.ndarray:
    """Piecewise-linear contrast stretching through (0,0) -> (r1,s1) -> (r2,s2) -> (255,255)."""
    xp = [0.0, r1, r2, 255.0]
    fp = [0.0, s1, s2, 255.0]
    if r1 == r2:
        out = np.where(img >= r1, s2, s1)
        return np.clip(np.round(out), 0, 255).astype(np.uint8)
    lut = np.interp(np.arange(256, dtype=np.float64), xp, fp)
    return np.clip(np.round(lut[img]), 0, 255).astype(np.uint8)


def gray_level_slicing(img: np.ndarray, low: int, high: int, highlight_val: int = 255,
                       preserve_background: bool = True, bg_val: int = 0) -> np.ndarray:
    """Highlight intensity band [low, high], either preserving background or binarizing."""
    mask = (img >= low) & (img <= high)
    if preserve_background:
        out = img.copy()
        out[mask] = highlight_val
    else:
        out = np.full_like(img, bg_val)
        out[mask] = highlight_val
    return out


def bit_plane_slicing(img: np.ndarray, bit_plane: int = None):
    """Extract a specific bit plane (0=LSB .. 7=MSB) or all 8 planes as binary [0, 255] images."""
    if bit_plane is not None:
        return (((img >> bit_plane) & 1) * 255).astype(np.uint8)
    return [(((img >> k) & 1) * 255).astype(np.uint8) for k in range(8)]


def histogram_equalization(img: np.ndarray) -> np.ndarray:
    """Global histogram equalization s_k = (L-1) * CDF(r_k)."""
    hist, _ = np.histogram(img.flatten(), bins=256, range=(0, 256))
    cdf = hist.cumsum()
    cdf_norm = np.round((cdf / cdf[-1]) * 255.0).astype(np.uint8)
    return cdf_norm[img]


def histogram_matching(img: np.ndarray, target_hist_or_img: np.ndarray) -> np.ndarray:
    """Histogram specification (matching) to a target image or 256-bin target PDF."""
    src_hist, _ = np.histogram(img.flatten(), bins=256, range=(0, 256))
    src_cdf = src_hist.cumsum() / src_hist.sum()

    if target_hist_or_img.ndim >= 2:
        tgt_hist, _ = np.histogram(target_hist_or_img.flatten(), bins=256, range=(0, 256))
    else:
        tgt_hist = target_hist_or_img.astype(np.float64)
    tgt_cdf = tgt_hist.cumsum() / tgt_hist.sum()

    mapping = np.zeros(256, dtype=np.uint8)
    for r in range(256):
        mapping[r] = np.argmin(np.abs(tgt_cdf - src_cdf[r]))
    return mapping[img]


def local_histogram_equalization(img: np.ndarray, window_size: int = 7) -> np.ndarray:
    """Local histogram equalization in an m x m sliding neighborhood."""
    pad = window_size // 2
    padded = np.pad(img, pad, mode="reflect")
    M, N = img.shape
    out = np.zeros_like(img, dtype=np.uint8)
    area = float(window_size * window_size)
    for r in range(M):
        for c in range(N):
            patch = padded[r:r + window_size, c:c + window_size]
            center_val = img[r, c]
            rank = np.sum(patch <= center_val)
            out[r, c] = np.clip(np.round((rank / area) * 255.0), 0, 255)
    return out


def subtract_images_scaled(img1: np.ndarray, img2: np.ndarray, scale_to_full_range: bool = True) -> np.ndarray:
    """Image subtraction g = f - h with exact Chapter 3 full-range [0, 255] scaling."""
    diff = img1.astype(np.float64) - img2.astype(np.float64)
    if scale_to_full_range:
        g_m = diff - np.min(diff)
        max_val = np.max(g_m)
        if max_val > 0:
            g_s = 255.0 * (g_m / max_val)
        else:
            g_s = g_m
        return np.round(g_s).astype(np.uint8)
    return np.clip(np.round(diff), 0, 255).astype(np.uint8)


def average_images(images: list[np.ndarray]) -> np.ndarray:
    """Multi-image averaging g_bar = (1/K) * sum(g_i) for additive noise reduction."""
    acc = np.mean(np.stack([im.astype(np.float64) for im in images], axis=0), axis=0)
    return np.clip(np.round(acc), 0, 255).astype(np.uint8)


def spatial_linear_filter(img: np.ndarray, kernel: np.ndarray, clip_uint8: bool = True) -> np.ndarray:
    """Apply linear spatial correlation/convolution mask."""
    res = ndimage.convolve(img.astype(np.float64), kernel.astype(np.float64), mode="reflect")
    if clip_uint8:
        return np.clip(np.round(res), 0, 255).astype(np.uint8)
    return res


def smoothing_box_filter(img: np.ndarray, size: int = 3) -> np.ndarray:
    """Standard m x m averaging smoothing filter."""
    kernel = np.ones((size, size), dtype=np.float64) / (size * size)
    return spatial_linear_filter(img, kernel, clip_uint8=True)


def smoothing_weighted_filter(img: np.ndarray) -> np.ndarray:
    """3x3 Gaussian-like weighted average mask (1/16) * [1 2 1; 2 4 2; 1 2 1]."""
    kernel = np.array([[1, 2, 1], [2, 4, 2], [1, 2, 1]], dtype=np.float64) / 16.0
    return spatial_linear_filter(img, kernel, clip_uint8=True)


def laplacian_sharpen(img: np.ndarray, include_diagonals: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """
    Sharpen image using second-derivative Laplacian: g = f - nabla^2 f (for negative center mask).
    Returns (sharpened_uint8, raw_laplacian_float).
    """
    if include_diagonals:
        mask = np.array([[1, 1, 1], [1, -8, 1], [1, 1, 1]], dtype=np.float64)
    else:
        mask = np.array([[0, 1, 0], [1, -4, 1], [0, 1, 0]], dtype=np.float64)
    lap = spatial_linear_filter(img, mask, clip_uint8=False)
    sharpened = img.astype(np.float64) - lap
    return np.clip(np.round(sharpened), 0, 255).astype(np.uint8), lap


def high_boost_filter(img: np.ndarray, k: float = 1.0, blur_size: int = 5) -> np.ndarray:
    """Unsharp masking (k=1) and High-boost filtering (k>1): g = f + k * (f - f_bar)."""
    blurred = smoothing_box_filter(img, size=blur_size).astype(np.float64)
    f = img.astype(np.float64)
    mask = f - blurred
    g = f + k * mask
    return np.clip(np.round(g), 0, 255).astype(np.uint8)


def combined_spatial_enhancement(img: np.ndarray, gamma: float = 0.5) -> dict:
    """
    Full Chapter 3 hybrid spatial enhancement pipeline (Fig. 3.46 bone scan workflow):
    Laplacian -> Sobel gradient -> 5x5 smoothed gradient mask -> product -> add to original -> gamma transform.
    """
    f = img.astype(np.float64)
    _, lap = laplacian_sharpen(img, include_diagonals=True)
    sobel_mag, _, _ = edge_detect_gradient(img, operator="sobel", threshold=None)
    sobel_smooth = ndimage.uniform_filter(sobel_mag, size=5, mode="reflect")
    # Normalize smoothed gradient to [0, 1] as a spatial weight mask
    mask_norm = sobel_smooth / (np.max(sobel_smooth) + 1e-12)
    prod = (-lap) * mask_norm
    sharpened = np.clip(f + prod, 0, 255).astype(np.uint8)
    final = gamma_transform(sharpened, gamma=gamma)
    return {
        "laplacian": lap,
        "sobel_gradient": sobel_mag,
        "smoothed_gradient": sobel_smooth,
        "masked_laplacian": prod,
        "sharpened": sharpened,
        "final_enhanced": final,
    }


# =============================================================================
# CHAPTER 4: IMAGE ENHANCEMENT IN THE FREQUENCY DOMAIN
# =============================================================================

def _freq_distance_grid(M: int, N: int) -> np.ndarray:
    u = np.arange(M) - M / 2.0
    v = np.arange(N) - N / 2.0
    V, U = np.meshgrid(v, u)
    return np.sqrt(U ** 2 + V ** 2)


def compute_centered_dft(img: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """
    Compute 2-D centered DFT via (-1)^(x+y) pre-multiplication (6-step Chapter 4 convention)
    and return (F_centered, log_spectrum_uint8).
    """
    f = img.astype(np.float64)
    M, N = f.shape
    x = np.arange(M)[:, None]
    y = np.arange(N)[None, :]
    checker = np.power(-1.0, x + y)
    F_centered = np.fft.fft2(f * checker)
    mag = np.abs(F_centered)
    log_spec = log_transform(mag)
    return F_centered, log_spec


def apply_zero_phase_filter(img: np.ndarray, H: np.ndarray, pad: bool = False) -> np.ndarray:
    """Execute the 6-step frequency domain filtering pipeline with centered transfer function H(u,v)."""
    f = img.astype(np.float64)
    M, N = f.shape
    if pad:
        P, Q = 2 * M, 2 * N
        f_pad = np.zeros((P, Q), dtype=np.float64)
        f_pad[:M, :N] = f
    else:
        P, Q = M, N
        f_pad = f

    if H.shape != (P, Q):
        raise ValueError(f"Filter H shape {H.shape} must match transform shape {(P, Q)}")

    x = np.arange(P)[:, None]
    y = np.arange(Q)[None, :]
    checker = np.power(-1.0, x + y)

    F = np.fft.fft2(f_pad * checker)
    G = H * F
    g = np.real(np.fft.ifft2(G)) * checker
    return g[:M, :N]


def frequency_filter(img: np.ndarray, D0: float, kind: str = "gaussian", mode: str = "lowpass",
                     order_n: int = 2, high_freq_emphasis: tuple[float, float] = None) -> tuple[np.ndarray, np.ndarray]:
    """
    Construct and apply Ideal, Butterworth, or Gaussian lowpass/highpass frequency filters.
    Optional `high_freq_emphasis=(a, b)` applies H_hfe = a + b * H_hp (e.g. a=0.5, b=2.0).
    Returns (filtered_uint8, H_transfer_matrix).
    """
    M, N = img.shape
    D = _freq_distance_grid(M, N)

    if kind == "ideal":
        H_lp = (D <= D0).astype(np.float64)
    elif kind == "butterworth":
        H_lp = 1.0 / (1.0 + np.power(D / (D0 + 1e-12), 2 * order_n))
    elif kind == "gaussian":
        H_lp = np.exp(-(D ** 2) / (2.0 * (D0 ** 2) + 1e-12))
    else:
        raise ValueError("kind must be 'ideal', 'butterworth', or 'gaussian'")

    if mode == "lowpass":
        H = H_lp
    elif mode == "highpass":
        H = 1.0 - H_lp
        if high_freq_emphasis is not None:
            a, b = high_freq_emphasis
            H = a + b * H
    else:
        raise ValueError("mode must be 'lowpass' or 'highpass'")

    g = apply_zero_phase_filter(img, H)
    return np.clip(np.round(g), 0, 255).astype(np.uint8), H


def frequency_laplacian_sharpen(img: np.ndarray, scale_factor: float = 1.0) -> np.ndarray:
    """Frequency-domain Laplacian sharpening using H(u,v) = -[(u - M/2)^2 + (v - N/2)^2]."""
    f = img.astype(np.float64) / 255.0
    M, N = f.shape
    D = _freq_distance_grid(M, N)
    # Normalize D^2 to avoid numerical explosion in discrete unnormalized grids
    H = -(D ** 2) / (np.max(D ** 2) + 1e-12)
    lap_f = apply_zero_phase_filter(f, H)
    g = f - scale_factor * lap_f
    return np.clip(np.round(g * 255.0), 0, 255).astype(np.uint8)


def homomorphic_filter(img: np.ndarray, D0: float = 30.0, gamma_L: float = 0.5,
                       gamma_H: float = 2.0, c: float = 1.0) -> np.ndarray:
    """
    Homomorphic filtering for simultaneous illumination range compression (gamma_L < 1)
    and local reflectance contrast enhancement (gamma_H > 1):
    f -> ln(f + 1) -> DFT -> H(u,v) -> IDFT -> exp -> g.
    """
    f = img.astype(np.float64)
    z = np.log(f + 1.0)
    M, N = z.shape
    D = _freq_distance_grid(M, N)
    H = (gamma_H - gamma_L) * (1.0 - np.exp(-c * (D ** 2) / (D0 ** 2 + 1e-12))) + gamma_L
    s = apply_zero_phase_filter(z, H)
    g = np.exp(s) - 1.0
    g = 255.0 * (g - np.min(g)) / (np.max(g) - np.min(g) + 1e-12)
    return np.clip(np.round(g), 0, 255).astype(np.uint8)


# =============================================================================
# CHAPTER 5: IMAGE RESTORATION
# =============================================================================

def add_synthetic_noise(img: np.ndarray, noise_type: str = "gaussian", **kwargs) -> np.ndarray:
    """
    Generate synthetic noise models from Chapter 5:
    'gaussian', 'rayleigh', 'erlang', 'exponential', 'uniform', 'salt_and_pepper', 'periodic'.
    """
    rng = np.random.default_rng(kwargs.get("seed", 42))
    f = img.astype(np.float64)
    shape = f.shape

    if noise_type == "gaussian":
        mean = kwargs.get("mean", 0.0)
        std = kwargs.get("std", 20.0)
        noisy = f + rng.normal(mean, std, shape)
    elif noise_type == "rayleigh":
        a = kwargs.get("a", 0.0)
        b = kwargs.get("b", 400.0)
        noisy = f + a + rng.rayleigh(scale=np.sqrt(b / 2.0), size=shape)
    elif noise_type == "erlang":
        a = kwargs.get("a", 0.1)
        b = int(kwargs.get("b", 3))
        noisy = f + rng.gamma(shape=b, scale=1.0 / a, size=shape)
    elif noise_type == "exponential":
        a = kwargs.get("a", 0.05)
        noisy = f + rng.exponential(scale=1.0 / a, size=shape)
    elif noise_type == "uniform":
        a = kwargs.get("a", -20.0)
        b = kwargs.get("b", 20.0)
        noisy = f + rng.uniform(a, b, size=shape)
    elif noise_type == "salt_and_pepper":
        pa = kwargs.get("pa", 0.05)  # pepper (0)
        pb = kwargs.get("pb", 0.05)  # salt (255)
        noisy = f.copy()
        u = rng.random(shape)
        noisy[u < pa] = 0.0
        noisy[(u >= pa) & (u < pa + pb)] = 255.0
    elif noise_type == "periodic":
        amp = kwargs.get("amp", 40.0)
        u0 = kwargs.get("u0", 15.0)
        v0 = kwargs.get("v0", 15.0)
        M, N = shape[:2]
        x = np.arange(M)[:, None]
        y = np.arange(N)[None, :]
        sin_wave = amp * np.sin(2.0 * np.pi * (u0 * x / M + v0 * y / N))
        if f.ndim == 3:
            sin_wave = sin_wave[:, :, None]
        noisy = f + sin_wave
    else:
        raise ValueError(f"Unsupported noise_type: {noise_type}")

    return np.clip(np.round(noisy), 0, 255).astype(np.uint8)


def estimate_noise_strip_stats(strip: np.ndarray) -> dict:
    """Estimate sample noise mean and variance from a flat subimage strip S (Ch. 5)."""
    hist, _ = np.histogram(strip.flatten(), bins=256, range=(0, 256))
    p = hist / float(strip.size)
    z = np.arange(256, dtype=np.float64)
    mu = float(np.sum(z * p))
    var = float(np.sum(((z - mu) ** 2) * p))
    return {"mean": mu, "variance": var, "std": float(np.sqrt(var))}


def arithmetic_mean_filter(img: np.ndarray, size: int = 3) -> np.ndarray:
    """Arithmetic mean restoration filter."""
    return smoothing_box_filter(img, size=size)


def geometric_mean_filter(img: np.ndarray, size: int = 3) -> np.ndarray:
    """Geometric mean filter: [prod g(s,t)]^(1/mn)."""
    g = np.maximum(img.astype(np.float64), 1e-6)
    log_mean = ndimage.uniform_filter(np.log(g), size=size, mode="reflect")
    return np.clip(np.round(np.exp(log_mean)), 0, 255).astype(np.uint8)


def harmonic_mean_filter(img: np.ndarray, size: int = 3) -> np.ndarray:
    """Harmonic mean filter: mn / sum(1 / g(s,t)) (good for salt & Gaussian, fails on pepper)."""
    g = np.maximum(img.astype(np.float64), 1e-6)
    inv_mean = ndimage.uniform_filter(1.0 / g, size=size, mode="reflect")
    return np.clip(np.round(1.0 / (inv_mean + 1e-12)), 0, 255).astype(np.uint8)


def contraharmonic_mean_filter(img: np.ndarray, size: int = 3, Q: float = 1.5) -> np.ndarray:
    """Contraharmonic mean filter: sum(g^(Q+1)) / sum(g^Q). Q>0 removes pepper, Q<0 removes salt."""
    g = np.maximum(img.astype(np.float64), 1e-6)
    num = ndimage.uniform_filter(np.power(g, Q + 1.0), size=size, mode="reflect")
    den = ndimage.uniform_filter(np.power(g, Q), size=size, mode="reflect")
    return np.clip(np.round(num / (den + 1e-12)), 0, 255).astype(np.uint8)


def median_filter(img: np.ndarray, size: int = 3) -> np.ndarray:
    """Order-statistic median filter (excels at bipolar salt-and-pepper noise)."""
    return ndimage.median_filter(img, size=size, mode="reflect").astype(np.uint8)


def min_max_filter(img: np.ndarray, size: int = 3, mode: str = "min") -> np.ndarray:
    """Min filter (removes salt noise) or Max filter (removes pepper noise)."""
    if mode == "min":
        return ndimage.minimum_filter(img, size=size, mode="reflect").astype(np.uint8)
    elif mode == "max":
        return ndimage.maximum_filter(img, size=size, mode="reflect").astype(np.uint8)
    raise ValueError("mode must be 'min' or 'max'")


def midpoint_filter(img: np.ndarray, size: int = 3) -> np.ndarray:
    """Midpoint filter: 0.5 * (max + min) (suited for Gaussian or Uniform noise)."""
    mx = ndimage.maximum_filter(img.astype(np.float64), size=size, mode="reflect")
    mn = ndimage.minimum_filter(img.astype(np.float64), size=size, mode="reflect")
    return np.clip(np.round(0.5 * (mx + mn)), 0, 255).astype(np.uint8)


def alpha_trimmed_mean_filter(img: np.ndarray, size: int = 5, d: int = 4) -> np.ndarray:
    """Alpha-trimmed mean filter: delete d/2 lowest and d/2 highest pixels in S_xy, average remainder."""
    if d % 2 != 0 or d >= size * size:
        raise ValueError("d must be an even integer < size*size")
    half_d = d // 2
    pad = size // 2
    padded = np.pad(img.astype(np.float64), pad, mode="reflect")
    # Vectorized sliding window via stride_tricks
    windows = np.lib.stride_tricks.sliding_window_view(padded, (size, size))
    flat = windows.reshape(img.shape[0], img.shape[1], -1)
    sorted_vals = np.sort(flat, axis=-1)
    trimmed = sorted_vals[:, :, half_d: flat.shape[-1] - half_d] if half_d > 0 else sorted_vals
    return np.clip(np.round(np.mean(trimmed, axis=-1)), 0, 255).astype(np.uint8)


def adaptive_local_noise_filter(img: np.ndarray, noise_variance: float, size: int = 7) -> np.ndarray:
    """
    Adaptive local noise reduction (spatial Wiener) filter:
    f_hat = g - (sigma_eta^2 / sigma_L^2) * (g - m_L), clamping ratio <= 1.0.
    """
    g = img.astype(np.float64)
    m_L = ndimage.uniform_filter(g, size=size, mode="reflect")
    m2_L = ndimage.uniform_filter(g ** 2, size=size, mode="reflect")
    var_L = np.maximum(m2_L - m_L ** 2, 1e-6)
    ratio = np.minimum(noise_variance / var_L, 1.0)
    f_hat = g - ratio * (g - m_L)
    return np.clip(np.round(f_hat), 0, 255).astype(np.uint8)


def adaptive_median_filter(img: np.ndarray, s_max: int = 7) -> np.ndarray:
    """
    Two-Level Adaptive Median Filter (handles heavy impulse noise Pa, Pb > 0.2 while preserving detail).
    Level A: check z_min < z_med < z_max; else expand window up to s_max.
    Level B: check z_min < z_xy < z_max; if true keep z_xy, else replace with z_med.
    """
    M, N = img.shape
    pad_max = s_max // 2
    padded = np.pad(img, pad_max, mode="reflect")
    out = img.copy()

    for r in range(M):
        for c in range(N):
            z_xy = int(img[r, c])
            w = 3
            while w <= s_max:
                half = w // 2
                cr, cc = r + pad_max, c + pad_max
                patch = padded[cr - half: cr + half + 1, cc - half: cc + half + 1]
                z_min = int(np.min(patch))
                z_max = int(np.max(patch))
                z_med = int(np.median(patch))
                if z_min < z_med < z_max:
                    # Level B
                    out[r, c] = z_xy if (z_min < z_xy < z_max) else z_med
                    break
                else:
                    w += 2
                    if w > s_max:
                        out[r, c] = z_med
    return out.astype(np.uint8)


def bandreject_filter(img: np.ndarray, D0: float, W: float, kind: str = "butterworth", order_n: int = 4) -> np.ndarray:
    """Periodic noise reduction using Ideal, Butterworth, or Gaussian Bandreject Filter."""
    M, N = img.shape
    D = _freq_distance_grid(M, N)
    if kind == "ideal":
        H = np.where((D >= D0 - W / 2.0) & (D <= D0 + W / 2.0), 0.0, 1.0)
    elif kind == "butterworth":
        denom = D ** 2 - D0 ** 2
        denom = np.where(np.abs(denom) < 1e-12, 1e-12, denom)
        H = 1.0 / (1.0 + np.power((D * W) / denom, 2 * order_n))
    elif kind == "gaussian":
        H = 1.0 - np.exp(-0.5 * np.square((D ** 2 - D0 ** 2) / (D * W + 1e-12)))
    else:
        raise ValueError("kind must be 'ideal', 'butterworth', or 'gaussian'")
    g = apply_zero_phase_filter(img, H)
    return np.clip(np.round(g), 0, 255).astype(np.uint8)


def notch_reject_filter(img: np.ndarray, notch_offsets: list[tuple[float, float]],
                        D0: float = 10.0, order_n: int = 4) -> tuple[np.ndarray, np.ndarray]:
    """
    Symmetric Butterworth Notch Reject Filter for localized periodic interference.
    `notch_offsets` is a list of (uk, vk) offsets relative to center (M/2, N/2).
    """
    M, N = img.shape
    u = np.arange(M) - M / 2.0
    v = np.arange(N) - N / 2.0
    V, U = np.meshgrid(v, u)
    H = np.ones((M, N), dtype=np.float64)

    for uk, vk in notch_offsets:
        Dk = np.sqrt((U - uk) ** 2 + (V - vk) ** 2)
        D_minus_k = np.sqrt((U + uk) ** 2 + (V + vk) ** 2)
        Hk = 1.0 / (1.0 + np.power(D0 / (Dk + 1e-12), 2 * order_n))
        H_mk = 1.0 / (1.0 + np.power(D0 / (D_minus_k + 1e-12), 2 * order_n))
        H *= (Hk * H_mk)

    g = apply_zero_phase_filter(img, H)
    return np.clip(np.round(g), 0, 255).astype(np.uint8), H


def atmospheric_turbulence_otf(M: int, N: int, k: float = 0.0025) -> np.ndarray:
    """Atmospheric turbulence degradation transfer function H(u,v) = exp(-k * (u^2 + v^2)^(5/6))."""
    D = _freq_distance_grid(M, N)
    return np.exp(-k * np.power(D ** 2, 5.0 / 6.0))


def motion_blur_otf(M: int, N: int, a: float = 0.1, b: float = 0.1, T: float = 1.0) -> np.ndarray:
    """Planar linear motion blur degradation transfer function H(u,v) in centered frequency coordinates."""
    u = (np.arange(M) - M / 2.0)[:, None]
    v = (np.arange(N) - N / 2.0)[None, :]
    arg = np.pi * (u * a + v * b)
    sinc_part = np.where(np.abs(arg) < 1e-12, 1.0, np.sin(arg) / arg)
    return T * sinc_part * np.exp(-1j * arg)


def constrained_inverse_filter(img_degraded: np.ndarray, H: np.ndarray, d_thresh: float = 1e-2,
                               cutoff_radius: float = None) -> np.ndarray:
    """
    Constrained Inverse Filtering (Ch. 5):
    F_hat = G / H where |H(u,v)| >= d_thresh (and optionally within cutoff_radius), else keep G.
    """
    M, N = img_degraded.shape
    x = np.arange(M)[:, None]
    y = np.arange(N)[None, :]
    checker = np.power(-1.0, x + y)

    G = np.fft.fft2(img_degraded.astype(np.float64) * checker)
    valid = np.abs(H) >= d_thresh
    if cutoff_radius is not None:
        valid &= (_freq_distance_grid(M, N) <= cutoff_radius)

    F_hat = np.where(valid, G / np.where(valid, H, 1.0), G)
    f_restored = np.real(np.fft.ifft2(F_hat)) * checker
    return np.clip(np.round(f_restored), 0, 255).astype(np.uint8)


def wiener_filter(img_degraded: np.ndarray, H: np.ndarray, K: float = 0.01) -> np.ndarray:
    """
    Minimum Mean Square Error (Wiener) Filter:
    F_hat(u,v) = [ (1 / H(u,v)) * (|H(u,v)|^2 / (|H(u,v)|^2 + K)) ] * G(u,v)
    Equivalent numerically stable form: conj(H) / (|H|^2 + K) * G.
    """
    M, N = img_degraded.shape
    x = np.arange(M)[:, None]
    y = np.arange(N)[None, :]
    checker = np.power(-1.0, x + y)

    G = np.fft.fft2(img_degraded.astype(np.float64) * checker)
    H_abs2 = np.abs(H) ** 2
    W = np.conj(H) / (H_abs2 + K + 1e-12)
    F_hat = W * G
    f_restored = np.real(np.fft.ifft2(F_hat)) * checker
    return np.clip(np.round(f_restored), 0, 255).astype(np.uint8)


# =============================================================================
# CHAPTER 6: COLOR IMAGE PROCESSING
# =============================================================================

def rgb_to_cmy(rgb: np.ndarray) -> np.ndarray:
    """Convert normalized [0,1] or uint8 [0,255] RGB image to CMY."""
    if rgb.dtype == np.uint8:
        return 255 - rgb
    return 1.0 - rgb


def rgb_to_hsi(rgb: np.ndarray) -> np.ndarray:
    """
    Exact Chapter 6 geometric RGB -> HSI conversion.
    Input: uint8 [0,255] or float [0,1] RGB image.
    Output: float64 array (M, N, 3) with H, S, I all normalized in [0, 1].
    """
    arr = rgb.astype(np.float64) / 255.0 if rgb.dtype == np.uint8 else rgb.astype(np.float64)
    R, G, B = arr[..., 0], arr[..., 1], arr[..., 2]

    num = 0.5 * ((R - G) + (R - B))
    den = np.sqrt((R - G) ** 2 + (R - B) * (G - B)) + 1e-12
    theta = np.arccos(np.clip(num / den, -1.0, 1.0))  # radians in [0, pi]

    H = np.where(B <= G, theta, 2.0 * np.pi - theta) / (2.0 * np.pi)
    rgb_sum = R + G + B
    min_rgb = np.minimum(np.minimum(R, G), B)
    S = np.where(rgb_sum > 1e-12, 1.0 - (3.0 * min_rgb) / (rgb_sum + 1e-12), 0.0)
    I = rgb_sum / 3.0
    return np.stack([np.clip(H, 0, 1), np.clip(S, 0, 1), np.clip(I, 0, 1)], axis=-1)


def hsi_to_rgb(hsi: np.ndarray, as_uint8: bool = True) -> np.ndarray:
    """
    Exact Chapter 6 sector-based HSI -> RGB conversion (RG, GB, BR 120-degree sectors).
    Input: float array (M, N, 3) with H, S, I in [0, 1].
    """
    H = (hsi[..., 0] % 1.0) * 2.0 * np.pi
    S = np.clip(hsi[..., 1], 0.0, 1.0)
    I = np.clip(hsi[..., 2], 0.0, 1.0)

    R = np.zeros_like(H)
    G = np.zeros_like(H)
    B = np.zeros_like(H)

    # RG sector: 0 <= H < 2*pi/3
    rg = (H >= 0) & (H < 2.0 * np.pi / 3.0)
    B[rg] = I[rg] * (1.0 - S[rg])
    R[rg] = I[rg] * (1.0 + (S[rg] * np.cos(H[rg])) / (np.cos(np.pi / 3.0 - H[rg]) + 1e-12))
    G[rg] = 3.0 * I[rg] - (R[rg] + B[rg])

    # GB sector: 2*pi/3 <= H < 4*pi/3
    gb = (H >= 2.0 * np.pi / 3.0) & (H < 4.0 * np.pi / 3.0)
    H_gb = H[gb] - 2.0 * np.pi / 3.0
    R[gb] = I[gb] * (1.0 - S[gb])
    G[gb] = I[gb] * (1.0 + (S[gb] * np.cos(H_gb)) / (np.cos(np.pi / 3.0 - H_gb) + 1e-12))
    B[gb] = 3.0 * I[gb] - (R[gb] + G[gb])

    # BR sector: 4*pi/3 <= H < 2*pi
    br = (H >= 4.0 * np.pi / 3.0)
    H_br = H[br] - 4.0 * np.pi / 3.0
    G[br] = I[br] * (1.0 - S[br])
    B[br] = I[br] * (1.0 + (S[br] * np.cos(H_br)) / (np.cos(np.pi / 3.0 - H_br) + 1e-12))
    R[br] = 3.0 * I[br] - (G[br] + B[br])

    rgb = np.clip(np.stack([R, G, B], axis=-1), 0.0, 1.0)
    return np.round(rgb * 255.0).astype(np.uint8) if as_uint8 else rgb


def pseudocolor_intensity_slicing(gray_img: np.ndarray, thresholds: list[int],
                                  colors: list[tuple[int, int, int]]) -> np.ndarray:
    """
    Pseudo-color intensity (density) slicing: slice monochrome image by planes thresholds=[l1, l2, ...]
    into len(thresholds)+1 color intervals.
    """
    if len(colors) != len(thresholds) + 1:
        raise ValueError("len(colors) must equal len(thresholds) + 1")
    M, N = gray_img.shape
    out = np.zeros((M, N, 3), dtype=np.uint8)
    idx = np.digitize(gray_img, thresholds)
    for k, col in enumerate(colors):
        out[idx == k] = col
    return out


def pseudocolor_sinusoidal(gray_img: np.ndarray, freqs=(1.0, 1.0, 1.0),
                           phases=(0.0, np.pi / 3.0, 2.0 * np.pi / 3.0)) -> np.ndarray:
    """Gray-level to RGB pseudo-color transformation using phase/frequency-shifted sinusoids (Ch. 6 Fig. 6.25)."""
    r_norm = gray_img.astype(np.float64) / 255.0
    channels = []
    for f_k, phi_k in zip(freqs, phases):
        ch = np.abs(np.sin(np.pi * f_k * r_norm + phi_k))
        channels.append(np.clip(np.round(ch * 255.0), 0, 255).astype(np.uint8))
    return np.stack(channels, axis=-1)


def color_complement(rgb: np.ndarray) -> np.ndarray:
    """Compute color complement in RGB space (enhances detail in dark color regions)."""
    return (255 - rgb).astype(np.uint8) if rgb.dtype == np.uint8 else 1.0 - rgb


def color_slicing(rgb: np.ndarray, prototype_rgb: tuple[float, float, float],
                  width_or_radius: float, mode: str = "sphere",
                  neutral_rgb: tuple[int, int, int] = (128, 128, 128)) -> np.ndarray:
    """
    Highlight target color range around `prototype_rgb` (in [0, 255] scale) using 'cube' (width W)
    or 'sphere' (radius R0), setting outside pixels to `neutral_rgb`.
    """
    arr = rgb.astype(np.float64)
    a = np.array(prototype_rgb, dtype=np.float64).reshape(1, 1, 3)
    if mode == "cube":
        outside = np.any(np.abs(arr - a) > (width_or_radius / 2.0), axis=-1)
    elif mode == "sphere":
        dist2 = np.sum((arr - a) ** 2, axis=-1)
        outside = dist2 > (width_or_radius ** 2)
    else:
        raise ValueError("mode must be 'cube' or 'sphere'")

    out = rgb.copy()
    out[outside] = neutral_rgb
    return out


def color_histogram_equalization(rgb: np.ndarray) -> np.ndarray:
    """Color histogram equalization in HSI space (equalizes Intensity I only, preserving Hue and Saturation)."""
    hsi = rgb_to_hsi(rgb)
    I_uint8 = np.clip(np.round(hsi[..., 2] * 255.0), 0, 255).astype(np.uint8)
    I_eq = histogram_equalization(I_uint8).astype(np.float64) / 255.0
    hsi[..., 2] = I_eq
    return hsi_to_rgb(hsi, as_uint8=True)


def color_smooth(rgb: np.ndarray, size: int = 5, hsi_intensity_only: bool = False) -> np.ndarray:
    """Smooth full-color image either per-RGB component vector or via HSI Intensity channel only."""
    if not hsi_intensity_only:
        return np.stack([smoothing_box_filter(rgb[..., c], size=size) for c in range(3)], axis=-1)
    hsi = rgb_to_hsi(rgb)
    I_uint8 = np.clip(np.round(hsi[..., 2] * 255.0), 0, 255).astype(np.uint8)
    hsi[..., 2] = smoothing_box_filter(I_uint8, size=size).astype(np.float64) / 255.0
    return hsi_to_rgb(hsi, as_uint8=True)


def color_sharpen_laplacian(rgb: np.ndarray, hsi_intensity_only: bool = False) -> np.ndarray:
    """Sharpen full-color image via Laplacian either per-RGB vector or on HSI Intensity component."""
    if not hsi_intensity_only:
        return np.stack([laplacian_sharpen(rgb[..., c])[0] for c in range(3)], axis=-1)
    hsi = rgb_to_hsi(rgb)
    I_uint8 = np.clip(np.round(hsi[..., 2] * 255.0), 0, 255).astype(np.uint8)
    hsi[..., 2] = laplacian_sharpen(I_uint8)[0].astype(np.float64) / 255.0
    return hsi_to_rgb(hsi, as_uint8=True)


def segment_hsi(rgb: np.ndarray, sat_frac_thresh: float = 0.1,
                hue_range: tuple[float, float] = (0.9, 1.0)) -> np.ndarray:
    """
    Color segmentation in HSI space (Ch. 6 Fig. 6.42):
    1. Binary mask from Saturation > sat_frac_thresh * max(S).
    2. Product of Hue and Saturation mask, thresholded to `hue_range` (normalized [0,1]).
    """
    hsi = rgb_to_hsi(rgb)
    H, S = hsi[..., 0], hsi[..., 1]
    s_mask = S > (sat_frac_thresh * np.max(S))
    h_low, h_high = hue_range
    if h_low <= h_high:
        h_mask = (H >= h_low) & (H <= h_high)
    else:
        # Wrap-around red axis (e.g., 0.95 to 0.05)
        h_mask = (H >= h_low) | (H <= h_high)
    return ((s_mask & h_mask) * 255).astype(np.uint8)


def segment_rgb_vector(rgb: np.ndarray, sample_mean_rgb: tuple[float, float, float],
                       D0: float, metric: str = "euclidean") -> np.ndarray:
    """Segment objects in RGB vector space using Euclidean sphere D(z,a) <= D0 or bounding box."""
    z = rgb.astype(np.float64)
    a = np.array(sample_mean_rgb, dtype=np.float64).reshape(1, 1, 3)
    if metric == "euclidean":
        dist = np.sqrt(np.sum((z - a) ** 2, axis=-1))
        mask = dist <= D0
    elif metric == "box":
        mask = np.all(np.abs(z - a) <= D0, axis=-1)
    else:
        raise ValueError("metric must be 'euclidean' or 'box'")
    return (mask * 255).astype(np.uint8)


# =============================================================================
# CHAPTER 7: IMAGE SEGMENTATION
# =============================================================================

def single_threshold(img: np.ndarray, T: float) -> np.ndarray:
    """Single thresholding: label(x,y) = 255 if I(x,y) > T else 0."""
    return np.where(img > T, 255, 0).astype(np.uint8)


def double_threshold(img: np.ndarray, T1: float, T2: float) -> np.ndarray:
    """Double thresholding: label(x,y) = 255 if T1 < I(x,y) < T2 else 0."""
    return np.where((img > T1) & (img < T2), 255, 0).astype(np.uint8)


def otsu_threshold(img: np.ndarray) -> tuple[int, np.ndarray, np.ndarray]:
    """
    Otsu's global thresholding method maximizing between-class variance:
    sigma_B^2(T) = w0 * (mu0 - muT)^2 + w1 * (mu1 - muT)^2.
    Note: Following Chapter 7 slide 14-17 convention, region #0 is [0, T-1] and region #1 is [T, L-1].
    Returns (best_T, binary_mask_uint8, between_class_variances).
    """
    L = int(np.max(img)) + 1
    L = max(L, 256) if img.dtype == np.uint8 else L
    hist = np.bincount(img.flatten().astype(np.int64), minlength=L).astype(np.float64)
    p = hist / np.sum(hist)
    levels = np.arange(L, dtype=np.float64)
    mu_T = np.sum(levels * p)

    sigma_B2 = np.zeros(L, dtype=np.float64)
    for T in range(1, L):
        w0 = np.sum(p[:T])
        w1 = np.sum(p[T:])
        if w0 == 0.0 or w1 == 0.0:
            continue
        mu0 = np.sum(levels[:T] * p[:T]) / w0
        mu1 = np.sum(levels[T:] * p[T:]) / w1
        sigma_B2[T] = w0 * ((mu0 - mu_T) ** 2) + w1 * ((mu1 - mu_T) ** 2)

    best_T = int(np.argmax(sigma_B2))
    binary = np.where(img >= best_T, 255, 0).astype(np.uint8)
    return best_T, binary, sigma_B2


def adaptive_threshold(img: np.ndarray, grid_rows: int = 4, grid_cols: int = 4,
                       var_thresh: float = 100.0, method: str = "otsu") -> np.ndarray:
    """
    Variance-guided adaptive subimage thresholding (Ch. 7 slides 19-24):
    Subdivide image into subimages; if subimage variance < var_thresh, apply global Otsu threshold,
    otherwise compute local threshold (Otsu or midpoint (min+max)/2).
    """
    M, N = img.shape
    global_T, _, _ = otsu_threshold(img)
    out = np.zeros_like(img, dtype=np.uint8)

    r_edges = np.linspace(0, M, grid_rows + 1, dtype=int)
    c_edges = np.linspace(0, N, grid_cols + 1, dtype=int)

    for i in range(grid_rows):
        for j in range(grid_cols):
            r0, r1 = r_edges[i], r_edges[i + 1]
            c0, c1 = c_edges[j], c_edges[j + 1]
            sub = img[r0:r1, c0:c1]
            if np.var(sub) < var_thresh:
                out[r0:r1, c0:c1] = np.where(sub >= global_T, 255, 0)
            else:
                if method == "midpoint":
                    loc_T = 0.5 * (float(np.min(sub)) + float(np.max(sub)))
                    out[r0:r1, c0:c1] = np.where(sub >= loc_T, 255, 0)
                else:
                    loc_T, _, _ = otsu_threshold(sub)
                    out[r0:r1, c0:c1] = np.where(sub >= loc_T, 255, 0)
    return out


def region_growing(img: np.ndarray, seeds: list[tuple[int, int]] = None, seed_intensity: int = 255,
                   diff_thresh: float = 65.0, connectivity: int = 8) -> np.ndarray:
    """
    Bottom-up Seeded Region Growing (Ch. 7 weld crack example, slides 28-32):
    Appends 8-connected (or 4-connected) pixels with |I(x,y) - I(seed)| < diff_thresh.
    """
    M, N = img.shape
    img_f = img.astype(np.float64)
    visited = np.zeros((M, N), dtype=bool)
    mask = np.zeros((M, N), dtype=np.uint8)

    if seeds is None:
        rs, cs = np.where(img == seed_intensity)
        seeds = list(zip(rs, cs))

    offsets = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    if connectivity == 8:
        offsets += [(-1, -1), (-1, 1), (1, -1), (1, 1)]

    q = deque()
    for sr, sc in seeds:
        if 0 <= sr < M and 0 <= sc < N and not visited[sr, sc]:
            visited[sr, sc] = True
            mask[sr, sc] = 255
            q.append((sr, sc, img_f[sr, sc]))

    while q:
        cr, cc, s_val = q.popleft()
        for dr, dc in offsets:
            nr, nc = cr + dr, cc + dc
            if 0 <= nr < M and 0 <= nc < N and not visited[nr, nc]:
                if abs(img_f[nr, nc] - s_val) < diff_thresh:
                    visited[nr, nc] = True
                    mask[nr, nc] = 255
                    q.append((nr, nc, s_val))
    return mask


def split_and_merge(img: np.ndarray, std_thresh: float = 15.0, min_size: int = 4,
                    merge_mean_tol: float = 15.0) -> tuple[np.ndarray, np.ndarray]:
    """
    Top-down Quadtree Region Splitting and Merging (Ch. 7 slides 33-36):
    1. Split non-homogeneous blocks recursively until block std <= std_thresh or size <= min_size.
    2. Merge adjacent blocks whose means differ by <= merge_mean_tol.
    Returns (mean_reconstructed_image, region_labels).
    """
    M, N = img.shape
    img_f = img.astype(np.float64)
    blocks = []  # list of (r0, r1, c0, c1, mean_val)

    def _split(r0, r1, c0, c1):
        sub = img_f[r0:r1, c0:c1]
        if sub.size == 0:
            return
        m = float(np.mean(sub))
        s = float(np.std(sub))
        # Homogeneity check (std <= std_thresh and >=80% within 2*sigma)
        within_2sig = np.mean(np.abs(sub - m) <= max(2.0 * s, std_thresh)) >= 0.80
        if (s <= std_thresh and within_2sig) or (r1 - r0 <= min_size) or (c1 - c0 <= min_size):
            blocks.append([r0, r1, c0, c1, m, sub.size])
        else:
            rm = (r0 + r1) // 2
            cm = (c0 + c1) // 2
            _split(r0, rm, c0, cm)
            _split(r0, rm, cm, c1)
            _split(rm, r1, c0, cm)
            _split(rm, r1, cm, c1)

    _split(0, M, 0, N)

    # Build initial label map and adjacency merge via Union-Find
    K = len(blocks)
    label_grid = np.zeros((M, N), dtype=np.int32)
    for idx, (r0, r1, c0, c1, _, _) in enumerate(blocks):
        label_grid[r0:r1, c0:c1] = idx

    parent = list(range(K))
    sum_val = [b[4] * b[5] for b in blocks]
    cnt_val = [b[5] for b in blocks]

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i, j):
        ri, rj = find(i), find(j)
        if ri != rj:
            mi = sum_val[ri] / cnt_val[ri]
            mj = sum_val[rj] / cnt_val[rj]
            if abs(mi - mj) <= merge_mean_tol:
                parent[rj] = ri
                sum_val[ri] += sum_val[rj]
                cnt_val[ri] += cnt_val[rj]

    # Check horizontal and vertical pixel boundaries for adjacent blocks
    h_adj = np.stack([label_grid[:, :-1].ravel(), label_grid[:, 1:].ravel()], axis=-1)
    v_adj = np.stack([label_grid[:-1, :].ravel(), label_grid[1:, :].ravel()], axis=-1)
    edges = np.unique(np.vstack([h_adj[h_adj[:, 0] != h_adj[:, 1]], v_adj[v_adj[:, 0] != v_adj[:, 1]]]), axis=0)
    for u_idx, v_idx in edges:
        union(int(u_idx), int(v_idx))

    out_img = np.zeros((M, N), dtype=np.uint8)
    out_labels = np.zeros((M, N), dtype=np.int32)
    root_map = {}
    next_id = 1
    for idx, (r0, r1, c0, c1, _, _) in enumerate(blocks):
        root = find(idx)
        if root not in root_map:
            root_map[root] = next_id
            next_id += 1
        out_labels[r0:r1, c0:c1] = root_map[root]
        out_img[r0:r1, c0:c1] = np.clip(np.round(sum_val[root] / cnt_val[root]), 0, 255)

    return out_img, out_labels


def edge_detect_gradient(img: np.ndarray, operator: str = "sobel",
                         mag_mode: str = "euclidean", threshold: float = None) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    First-derivative edge detection using 'prewitt', 'sobel', or 'roberts' masks (Ch. 7 slides 44-55).
    Returns (magnitude_or_binary, gx, gy).
    """
    f = img.astype(np.float64)
    if operator == "prewitt":
        kx = np.array([[-1, 0, 1], [-1, 0, 1], [-1, 0, 1]], dtype=np.float64)
        ky = np.array([[-1, -1, -1], [0, 0, 0], [1, 1, 1]], dtype=np.float64)
    elif operator == "sobel":
        kx = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.float64)
        ky = np.array([[-1, -2, -1], [0, 0, 0], [1, 2, 1]], dtype=np.float64)
    elif operator == "roberts":
        kx = np.array([[1, 0, 0], [0, -1, 0], [0, 0, 0]], dtype=np.float64)
        ky = np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 0]], dtype=np.float64)
    else:
        raise ValueError("operator must be 'prewitt', 'sobel', or 'roberts'")

    gx = ndimage.correlate(f, kx, mode="reflect")
    gy = ndimage.correlate(f, ky, mode="reflect")

    if mag_mode == "euclidean":
        mag = np.sqrt(gx ** 2 + gy ** 2)
    elif mag_mode == "sum":
        mag = np.abs(gx) + np.abs(gy)
    elif mag_mode == "max":
        mag = np.maximum(np.abs(gx), np.abs(gy))
    else:
        raise ValueError("mag_mode must be 'euclidean', 'sum', or 'max'")

    if threshold is not None:
        return np.where(mag >= threshold, 255, 0).astype(np.uint8), gx, gy
    return mag, gx, gy


def laplacian_zero_crossing(img: np.ndarray, sigma: float = 1.0, slope_thresh: float = 5.0) -> np.ndarray:
    """
    Second-derivative Laplacian / LoG Zero-Crossing edge detector (Ch. 7 slides 58-61):
    Smooth optionally with Gaussian, apply isotropic Laplacian, locate sign changes across orthogonal neighbors.
    """
    f = img.astype(np.float64)
    if sigma > 0:
        f = ndimage.gaussian_filter(f, sigma=sigma)
    mask = np.array([[0, 1, 0], [1, -4, 1], [0, 1, 0]], dtype=np.float64)
    lap = ndimage.correlate(f, mask, mode="reflect")

    edges = np.zeros(img.shape, dtype=np.uint8)
    # Orthogonal opposite pairs (up-down, left-right) and adjacent negative-positive transitions
    for dr, dc in [(0, 1), (1, 0)]:
        p1 = lap[:-1 if dr else None, :-1 if dc else None]
        p2 = lap[1 if dr else 0:, 1 if dc else 0:]
        zc = ((p1 < 0) & (p2 > 0) | (p1 > 0) & (p2 < 0)) & (np.abs(p1 - p2) >= slope_thresh)
        edges[:-1 if dr else None, :-1 if dc else None] |= (zc.astype(np.uint8) * 255)
    return edges


def canny_edge_detector(img: np.ndarray, sigma: float = 1.4,
                        t_low: float = 20.0, t_high: float = 50.0) -> np.ndarray:
    """
    Explicit multi-stage Canny Edge Detector (Ch. 7 slides 62-72):
    Step 1: Convolve with 1-D Gaussian g and derivative of Gaussian dg = (-x/sigma^2)*exp(-x^2/(2*sigma^2)).
    Step 2: Non-Maximum Suppression along quantized gradient directions (0, 45, 90, 135 deg).
    Step 3: Hysteresis thresholding with (t_low, t_high) and 8-connected weak-edge linking.
    """
    f = img.astype(np.float64)
    radius = max(int(np.ceil(3.0 * sigma)), 1)
    x = np.arange(-radius, radius + 1, dtype=np.float64)
    g = np.exp(-(x ** 2) / (2.0 * sigma ** 2))
    g /= np.sum(g)
    dg = -(x / (sigma ** 2)) * np.exp(-(x ** 2) / (2.0 * sigma ** 2))

    # Separable Gaussian smoothing + derivative along x (cols) and y (rows)
    smooth_y = ndimage.convolve1d(f, g, axis=0, mode="reflect")
    Ix = ndimage.convolve1d(smooth_y, dg, axis=1, mode="reflect")

    smooth_x = ndimage.convolve1d(f, g, axis=1, mode="reflect")
    Iy = ndimage.convolve1d(smooth_x, dg, axis=0, mode="reflect")

    Ie = np.hypot(Ix, Iy)
    angle = (np.rad2deg(np.arctan2(Iy, Ix)) + 180.0) % 180.0  # [0, 180)

    # Step 2: Non-Maximum Suppression
    M, N = f.shape
    nms = np.zeros((M, N), dtype=np.float64)
    for r in range(1, M - 1):
        for c in range(1, N - 1):
            ang = angle[r, c]
            if (0 <= ang < 22.5) or (157.5 <= ang < 180):
                q, p = Ie[r, c + 1], Ie[r, c - 1]
            elif 22.5 <= ang < 67.5:
                q, p = Ie[r + 1, c + 1], Ie[r - 1, c - 1]
            elif 67.5 <= ang < 112.5:
                q, p = Ie[r + 1, c], Ie[r - 1, c]
            else:
                q, p = Ie[r - 1, c + 1], Ie[r + 1, c - 1]

            if Ie[r, c] >= q and Ie[r, c] >= p:
                nms[r, c] = Ie[r, c]

    # Step 3: Hysteresis Thresholding
    strong = nms >= t_high
    weak = (nms >= t_low) & (nms < t_high)
    edges = np.zeros((M, N), dtype=np.uint8)
    edges[strong] = 255

    q_strong = deque(zip(*np.where(strong)))
    offsets = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
    while q_strong:
        cr, cc = q_strong.popleft()
        for dr, dc in offsets:
            nr, nc = cr + dr, cc + dc
            if 0 <= nr < M and 0 <= nc < N and weak[nr, nc] and edges[nr, nc] == 0:
                edges[nr, nc] = 255
                q_strong.append((nr, nc))

    return edges
