"""
Assignment #4 - Frequency-domain image enhancement.

Part 1: Ideal ("notch") low-pass / high-pass filters, r  = 10, 50, 100
Part 2: Gaussian low-pass / high-pass filters,        D0 = 10, 50, 100
Part 3: Periodic-noise removal with Gaussian notch-reject filters

Run:
    source venv/bin/activate
    python hw4.py
Results are written to ./results/
"""

import json
import os

import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("MPLCONFIGDIR", os.path.join(HERE, ".mplcache"))
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

OUT = os.path.join(HERE, "results")

IMAGES = {
    "flower1": "flower1_6ae3576b64b96.jpg",
    "animals": "animals_6aebe3455ab04.jpg",
}
NOISY = {
    "noisy_flower1_horizontal": "Noisy_flower1_horizontal_6ae357914f9e6.jpg",
    "noisy_flower1_vertical": "Noisy_flower1_vertical_6ae357ac92cf7.jpg",
    "diag_noisy_animals": "diag_noisy_animals_6aebe358007ae.jpg",
}
RADII = [10, 50, 100]


# --------------------------------------------------------------------------
# Basic frequency-domain helpers
# --------------------------------------------------------------------------
def read(path, gray=False):
    img = cv2.imread(os.path.join(HERE, path),
                     cv2.IMREAD_GRAYSCALE if gray else cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(path)
    return img


def distance_grid(shape):
    """D(u,v): distance of every frequency sample from the centre of the
    (fftshift-ed) spectrum."""
    M, N = shape[:2]
    u = np.arange(M) - M // 2
    v = np.arange(N) - N // 2
    V, U = np.meshgrid(v, u)
    return np.sqrt(U ** 2 + V ** 2)


def ideal_lowpass(shape, r):
    return (distance_grid(shape) <= r).astype(np.float64)


def ideal_highpass(shape, r):
    return 1.0 - ideal_lowpass(shape, r)


def gaussian_lowpass(shape, d0):
    D = distance_grid(shape)
    return np.exp(-(D ** 2) / (2.0 * d0 ** 2))


def gaussian_highpass(shape, d0):
    return 1.0 - gaussian_lowpass(shape, d0)


def spectrum(channel):
    """Centred DFT of a single channel."""
    return np.fft.fftshift(np.fft.fft2(channel.astype(np.float64)))


def apply_filter(img, H):
    """Filter a grey or colour (per-channel) image with transfer function H.
    Steps: F = shift(DFT(f));  G = H * F;  g = real(IDFT(ishift(G)))."""
    def one(ch):
        G = H * spectrum(ch)
        return np.real(np.fft.ifft2(np.fft.ifftshift(G)))

    if img.ndim == 2:
        return one(img)
    return np.dstack([one(img[..., c]) for c in range(img.shape[2])])


def to_uint8_clip(x):
    return np.clip(x, 0, 255).astype(np.uint8)


def to_uint8_norm(x):
    """Min-max stretch to 0..255 (used for high-pass output, whose mean ~0)."""
    x = x - x.min()
    if x.max() > 0:
        x = x / x.max()
    return (x * 255).astype(np.uint8)


def log_mag(img):
    g = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return np.log1p(np.abs(spectrum(g)))


def rgb(img):
    return img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2RGB)


def show(ax, img, title):
    ax.imshow(rgb(img), cmap="gray" if img.ndim == 2 else None)
    ax.set_title(title, fontsize=9)
    ax.axis("off")


# --------------------------------------------------------------------------
# Parts 1 and 2
# --------------------------------------------------------------------------
FILTERS = {
    # key: (subfolder, builder, param name, pretty name, is_highpass)
    "ideal_lowpass": ("part1", ideal_lowpass, "r", "Ideal (notch) low-pass", False),
    "ideal_highpass": ("part1", ideal_highpass, "r", "Ideal (notch) high-pass", True),
    "gaussian_lowpass": ("part2", gaussian_lowpass, "D0", "Gaussian low-pass", False),
    "gaussian_highpass": ("part2", gaussian_highpass, "D0", "Gaussian high-pass", True),
}


def run_parts_1_2():
    for name, path in IMAGES.items():
        img = read(path)
        for fkey, (part, build, pname, pretty, is_hp) in FILTERS.items():
            folder = os.path.join(OUT, part)
            os.makedirs(folder, exist_ok=True)

            fig, axes = plt.subplots(2, len(RADII) + 1, figsize=(16, 7))
            show(axes[0, 0], img, f"{name} (original)")
            axes[1, 0].imshow(log_mag(img), cmap="gray")
            axes[1, 0].set_title("log |F(u,v)|", fontsize=9)
            axes[1, 0].axis("off")

            for i, r in enumerate(RADII, start=1):
                H = build(img.shape, r)
                out = apply_filter(img, H)
                out8 = to_uint8_norm(out) if is_hp else to_uint8_clip(out)
                cv2.imwrite(os.path.join(folder, f"{name}_{fkey}_{pname}_{r}.png"), out8)

                show(axes[0, i], out8, f"{pretty}, {pname}={r}")
                axes[1, i].imshow(H, cmap="gray", vmin=0, vmax=1)
                axes[1, i].set_title(f"H(u,v), {pname}={r}", fontsize=9)
                axes[1, i].axis("off")

            fig.suptitle(f"{pretty} - {name}")
            fig.tight_layout()
            fig.savefig(os.path.join(folder, f"grid_{name}_{fkey}.png"), dpi=110)
            plt.close(fig)
            print(f"[{part}] {name:8s} {fkey:18s} done")


# --------------------------------------------------------------------------
# Part 3 - periodic noise removal
# --------------------------------------------------------------------------
def median_background(L, k):
    """Smooth 'background' level of the log spectrum: a k x k median filter.
    Isolated noise spikes are removed by the median, so L - background is
    large only at the spikes."""
    lo, hi = L.min(), L.max()
    L8 = ((L - lo) / (hi - lo) * 255).astype(np.uint8)
    return cv2.medianBlur(L8, k).astype(np.float64) / 255 * (hi - lo) + lo


def find_noise_peaks(gray, protect=12, thresh=3.0, win=31, nms=9):
    """Return a list of (du, dv) offsets (relative to the spectrum centre) of
    periodic-noise spikes.
      protect : radius around the DC term that is never touched (image content)
      thresh  : spike must exceed local background by this much (log units,
                3.0 means |F| is ~20x larger than its neighbourhood)
      win     : size of the median window used for the background
      nms     : non-maximum suppression window
    """
    L = np.log1p(np.abs(spectrum(gray)))
    R = (L - median_background(L, win)).astype(np.float32)

    M, N = gray.shape
    D = distance_grid(gray.shape)
    R[D <= protect] = 0

    # local maxima only
    dil = cv2.dilate(R, np.ones((nms, nms), np.uint8))
    cand = (R >= dil) & (R > thresh)
    ys, xs = np.nonzero(cand)

    peaks = set()
    for y, x in zip(ys, xs):
        du, dv = int(y - M // 2), int(x - N // 2)
        # keep one representative of each conjugate-symmetric pair
        key = (du, dv) if (du, dv) > (-du, -dv) else (-du, -dv)
        peaks.add(key)
    return sorted(peaks, key=lambda p: (p[0] ** 2 + p[1] ** 2))


def gaussian_notch_reject(shape, peaks, d0):
    """H_NR(u,v) = prod_k [1 - exp(-D_k^2/2D0^2)] * [1 - exp(-D_-k^2/2D0^2)]
    where D_k / D_-k is the distance to the k-th spike and to its
    conjugate-symmetric partner."""
    M, N = shape[:2]
    u = np.arange(M) - M // 2
    v = np.arange(N) - N // 2
    V, U = np.meshgrid(v, u)
    H = np.ones((M, N))
    for du, dv in peaks:
        for su, sv in ((du, dv), (-du, -dv)):
            Dk2 = (U - su) ** 2 + (V - sv) ** 2
            H *= 1.0 - np.exp(-Dk2 / (2.0 * d0 ** 2))
    return H


# Parameters chosen for each noisy image (see README for the reasoning)
PART3_PARAMS = {
    "noisy_flower1_horizontal": dict(protect=12, thresh=3.0, win=31, nms=9, d0=4),
    "noisy_flower1_vertical": dict(protect=12, thresh=3.0, win=31, nms=9, d0=4),
    "diag_noisy_animals": dict(protect=12, thresh=3.0, win=31, nms=9, d0=3),
}


def run_part_3():
    folder = os.path.join(OUT, "part3")
    os.makedirs(folder, exist_ok=True)
    report = {}

    for name, path in NOISY.items():
        prm = PART3_PARAMS[name]
        img = read(path)                       # colour or grey
        is_gray_content = img.ndim == 3 and np.allclose(img[..., 0], img[..., 2], atol=8)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        if is_gray_content:
            img = gray

        peaks = find_noise_peaks(gray, prm["protect"], prm["thresh"], prm["win"], prm["nms"])
        H = gaussian_notch_reject(gray.shape, peaks, prm["d0"])
        out8 = to_uint8_clip(apply_filter(img, H))
        cv2.imwrite(os.path.join(folder, f"{name}_denoised.png"), out8)
        cv2.imwrite(os.path.join(folder, f"{name}_mask.png"), (H * 255).astype(np.uint8))

        report[name] = {
            "filter": "Gaussian notch-reject (product of Gaussian high-pass notches)",
            "image_size_MxN": list(gray.shape),
            "notch_D0": prm["d0"],
            "detection": {k: prm[k] for k in ("protect", "thresh", "win", "nms")},
            "num_notch_pairs": len(peaks),
            "notch_centres_(du,dv)_and_conjugates": [list(p) for p in peaks],
        }
        print(f"[part3] {name}: {len(peaks)} notch pairs, D0={prm['d0']}: {peaks}")

        fig, ax = plt.subplots(2, 3, figsize=(15, 8))
        show(ax[0, 0], read(path), "noisy input")
        show(ax[0, 1], out8, f"denoised (Gaussian notch-reject, D0={prm['d0']})")
        show(ax[0, 2], H, f"H_NR(u,v)  ({len(peaks)} pairs)")
        Lin = log_mag(gray)
        Lout = log_mag(out8)
        ax[1, 0].imshow(Lin, cmap="gray"); ax[1, 0].set_title("log |F| noisy"); ax[1, 0].axis("off")
        ax[1, 1].imshow(Lout, cmap="gray", vmin=Lin.min(), vmax=Lin.max())
        ax[1, 1].set_title("log |F| denoised"); ax[1, 1].axis("off")
        ax[1, 2].imshow(Lin, cmap="gray"); ax[1, 2].axis("off")
        M, N = gray.shape
        for du, dv in peaks:
            for su, sv in ((du, dv), (-du, -dv)):
                ax[1, 2].add_patch(plt.Circle((N // 2 + sv, M // 2 + su), 3 * prm["d0"],
                                              color="r", fill=False, lw=0.8))
        ax[1, 2].set_title("detected spikes")
        fig.suptitle(name)
        fig.tight_layout()
        fig.savefig(os.path.join(folder, f"grid_{name}.png"), dpi=110)
        plt.close(fig)

    with open(os.path.join(folder, "parameters.json"), "w") as f:
        json.dump(report, f, indent=2)


# --------------------------------------------------------------------------
# Part 3 (extra) - why the Gaussian notch? Compare against other filters
# --------------------------------------------------------------------------
def _offsets(shape):
    M, N = shape[:2]
    V, U = np.meshgrid(np.arange(N) - N // 2, np.arange(M) - M // 2)
    return U, V


def notch_reject(shape, peaks, d0, kind="gaussian", n=2):
    """Notch-reject filter built from ideal / Butterworth / Gaussian
    high-pass notches centred at every spike and its conjugate."""
    U, V = _offsets(shape)
    H = np.ones(shape[:2])
    for du, dv in peaks:
        for su, sv in ((du, dv), (-du, -dv)):
            Dk = np.sqrt((U - su) ** 2 + (V - sv) ** 2)
            if kind == "ideal":
                H *= (Dk > d0).astype(np.float64)
            elif kind == "butterworth":
                H *= 1.0 / (1.0 + (d0 / np.maximum(Dk, 1e-6)) ** (2 * n))
            else:
                H *= 1.0 - np.exp(-(Dk ** 2) / (2.0 * d0 ** 2))
    return H


def gaussian_band_reject(shape, c0, w):
    """H = 1 - exp(-[(D^2 - C0^2)/(D W)]^2): removes a whole ring of radius C0."""
    D = np.maximum(distance_grid(shape), 1e-6)
    return 1.0 - np.exp(-(((D ** 2 - c0 ** 2) / (D * w)) ** 2))


def correlation(a, b):
    a = a.astype(np.float64).ravel() - a.mean()
    b = b.astype(np.float64).ravel() - b.mean()
    return float(a @ b / np.sqrt((a @ a) * (b @ b)))


def run_part_3_comparison():
    """Compare several filters on each noisy image.  Score = Pearson
    correlation with the clean image (flower1 / animals converted to grey and
    resized to the noisy size).  Correlation ignores brightness/contrast
    differences between the clean and the noisy versions."""
    folder = os.path.join(OUT, "part3", "comparison")
    os.makedirs(folder, exist_ok=True)
    refs = {
        "noisy_flower1_horizontal": IMAGES["flower1"],
        "noisy_flower1_vertical": IMAGES["flower1"],
        "diag_noisy_animals": IMAGES["animals"],
    }
    table = {}
    for name, path in NOISY.items():
        prm = PART3_PARAMS[name]
        gray = read(path, gray=True)
        ref = cv2.resize(read(refs[name], gray=True), gray.shape[::-1],
                         interpolation=cv2.INTER_AREA)
        peaks = find_noise_peaks(gray, prm["protect"], prm["thresh"], prm["win"], prm["nms"])
        main = peaks[0]
        c0 = float(np.hypot(*main))
        d0 = prm["d0"]

        candidates = {
            "noisy input (no filter)": np.ones(gray.shape),
            f"Ideal notch, D0={d0}": notch_reject(gray.shape, peaks, d0, "ideal"),
            f"Butterworth notch n=2, D0={d0}": notch_reject(gray.shape, peaks, d0, "butterworth"),
            f"Gaussian notch, D0={d0}  (chosen)": notch_reject(gray.shape, peaks, d0, "gaussian"),
            f"Gaussian band-reject C0={c0:.0f}, W=8": gaussian_band_reject(gray.shape, c0, 8),
            f"Gaussian low-pass D0={0.6 * c0:.0f}": gaussian_lowpass(gray.shape, 0.6 * c0),
        }
        fig, ax = plt.subplots(2, len(candidates), figsize=(4 * len(candidates), 6.5))
        table[name] = {}
        for i, (label, H) in enumerate(candidates.items()):
            out8 = to_uint8_clip(apply_filter(gray, H))
            score = correlation(out8, ref)
            table[name][label] = round(score, 4)
            show(ax[0, i], out8, f"{label}\ncorr = {score:.3f}")
            ax[1, i].imshow(H, cmap="gray", vmin=0, vmax=1)
            ax[1, i].axis("off")
        fig.suptitle(f"{name}: filter comparison (corr = correlation with clean image)")
        fig.tight_layout()
        fig.savefig(os.path.join(folder, f"compare_{name}.png"), dpi=100)
        plt.close(fig)
        print(f"[part3-compare] {name}: " +
              ", ".join(f"{k.split(',')[0]}={v}" for k, v in table[name].items()))

    with open(os.path.join(folder, "scores.json"), "w") as f:
        json.dump(table, f, indent=2)
    return table


if __name__ == "__main__":
    run_parts_1_2()
    run_part_3()
    run_part_3_comparison()
    print("All results saved in", OUT)
