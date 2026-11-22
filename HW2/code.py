import os
import sys
import tempfile
import cv2
import matplotlib.pyplot as plt
import numpy as np

if "MPLCONFIGDIR" not in os.environ:
    os.environ["MPLCONFIGDIR"] = tempfile.gettempdir()


def global_histogram_equalization(gray_img):
    h, w = gray_img.shape
    num_pixels = h * w
    L = 256

    hist = np.zeros(L, dtype=np.int64)
    for pixel in gray_img.ravel():
        hist[pixel] += 1

    cdf = np.cumsum(hist)
    lut = np.round((L - 1) * cdf / num_pixels).astype(np.uint8)
    equalized_img = lut[gray_img]

    return equalized_img, hist, lut, cdf


def local_histogram_stats_enhancement(gray_img, ksize=7, k0=0.40, k1=0.06, k2=0.40, E=4.0):
    img_f = gray_img.astype(np.float64)
    M = np.mean(img_f)
    D = np.std(img_f)

    local_mean = cv2.boxFilter(img_f, cv2.CV_64F, (ksize, ksize), borderType=cv2.BORDER_REFLECT)
    local_mean_sq = cv2.boxFilter(img_f ** 2, cv2.CV_64F, (ksize, ksize), borderType=cv2.BORDER_REFLECT)
    local_var = np.maximum(local_mean_sq - local_mean ** 2, 0)
    local_std = np.sqrt(local_var)

    mean_condition = local_mean <= (k0 * M)
    std_condition = (local_std >= (k1 * D)) & (local_std <= (k2 * D))
    enhancement_mask = mean_condition & std_condition

    enhanced_f = img_f.copy()
    enhanced_f[enhancement_mask] = img_f[enhancement_mask] * E
    enhanced_img = np.clip(enhanced_f, 0, 255).astype(np.uint8)

    stats = {
        "global_mean": M,
        "global_std": D,
        "mean_threshold": k0 * M,
        "std_low_threshold": k1 * D,
        "std_high_threshold": k2 * D,
        "enhanced_pixels": int(np.sum(enhancement_mask)),
        "enhanced_percentage": (np.sum(enhancement_mask) / gray_img.size) * 100.0,
    }

    return enhanced_img, enhancement_mask, stats


def global_gamma_correction(gray_img, gamma=0.45):
    normalized = gray_img.astype(np.float64) / 255.0
    corrected = np.power(normalized, gamma)
    enhanced_img = np.clip(corrected * 255.0, 0, 255).astype(np.uint8)
    return enhanced_img


def local_gamma_correction(gray_img, grid_shape=(2, 2), gamma_matrix=None):
    h, w = gray_img.shape
    rows, cols = grid_shape

    if gamma_matrix is None:
        raise ValueError("gamma_matrix must be provided.")

    gamma_matrix = np.asarray(gamma_matrix)
    if gamma_matrix.shape != grid_shape:
        raise ValueError(f"gamma_matrix shape {gamma_matrix.shape} does not match {grid_shape}")

    row_splits = np.linspace(0, h, rows + 1, dtype=int)
    col_splits = np.linspace(0, w, cols + 1, dtype=int)

    enhanced_img = np.zeros_like(gray_img)
    subimage_info = []

    for r in range(rows):
        for c in range(cols):
            r_start, r_end = row_splits[r], row_splits[r + 1]
            c_start, c_end = col_splits[c], col_splits[c + 1]

            sub_img = gray_img[r_start:r_end, c_start:c_end]
            g = gamma_matrix[r, c]

            sub_norm = sub_img.astype(np.float64) / 255.0
            sub_enhanced = np.clip(np.power(sub_norm, g) * 255.0, 0, 255).astype(np.uint8)

            enhanced_img[r_start:r_end, c_start:c_end] = sub_enhanced

            subimage_info.append({
                "grid_pos": (r, c),
                "row_range": (r_start, r_end),
                "col_range": (c_start, c_end),
                "mean_before": float(np.mean(sub_img)),
                "std_before": float(np.std(sub_img)),
                "mean_after": float(np.mean(sub_enhanced)),
                "gamma": float(g),
            })

    return enhanced_img, row_splits, col_splits, subimage_info


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    image_path = os.path.join(script_dir, "Filament_6a9252b810bb3.jpg")
    results_dir = os.path.join(script_dir, "results")
    os.makedirs(results_dir, exist_ok=True)

    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        print(f"[ERROR] Could not load image from '{image_path}'!")
        sys.exit(1)

    h, w = img.shape
    M = float(np.mean(img))
    D = float(np.std(img))

    img_ghe, hist_orig, lut_ghe, cdf_orig = global_histogram_equalization(img)
    cv2.imwrite(os.path.join(results_dir, "enhanced_ghe.png"), img_ghe)

    fig, axes = plt.subplots(2, 2, figsize=(12, 10))
    axes[0, 0].imshow(img, cmap="gray", vmin=0, vmax=255)
    axes[0, 0].set_title(f"Original Image (M={M:.1f}, D={D:.1f})")
    axes[0, 0].axis("off")

    axes[0, 1].imshow(img_ghe, cmap="gray", vmin=0, vmax=255)
    axes[0, 1].set_title("Global Histogram Equalization (GHE)")
    axes[0, 1].axis("off")

    hist_ghe, _ = np.histogram(img_ghe.ravel(), bins=256, range=[0, 256])
    axes[1, 0].plot(hist_orig, color="black", label="Original Histogram")
    axes[1, 0].set_title("Original Histogram")
    axes[1, 0].set_xlabel("Intensity Level (r)")
    axes[1, 0].set_ylabel("Pixel Count")
    axes[1, 0].grid(True, alpha=0.3)

    axes[1, 1].plot(hist_ghe, color="navy", label="Equalized Histogram")
    axes[1, 1].set_title("Equalized Histogram")
    axes[1, 1].set_xlabel("Intensity Level (s)")
    axes[1, 1].set_ylabel("Pixel Count")
    axes[1, 1].grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(os.path.join(results_dir, "01_global_histogram_equalization.png"), dpi=200)
    plt.close()

    k0_opt, k1_opt, k2_opt, E_opt = 0.40, 0.06, 0.40, 4.0
    kernel_sizes = [3, 7, 11]
    local_stats_results = {}

    for ks in kernel_sizes:
        enhanced_local, mask, stats = local_histogram_stats_enhancement(
            img, ksize=ks, k0=k0_opt, k1=k1_opt, k2=k2_opt, E=E_opt
        )
        local_stats_results[ks] = (enhanced_local, mask, stats)
        cv2.imwrite(os.path.join(results_dir, f"enhanced_local_stats_{ks}x{ks}.png"), enhanced_local)

    fig, axes = plt.subplots(2, 3, figsize=(15, 10))
    for idx, ks in enumerate(kernel_sizes):
        res_img, mask, stats = local_stats_results[ks]
        axes[0, idx].imshow(res_img, cmap="gray", vmin=0, vmax=255)
        axes[0, idx].set_title(f"Local Stats Enhancement ({ks}x{ks})\nEnhanced Pixels: {stats['enhanced_percentage']:.2f}%")
        axes[0, idx].axis("off")

        color_mask = cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)
        color_mask[mask] = [255, 60, 60]
        axes[1, idx].imshow(color_mask)
        axes[1, idx].set_title(f"Targeted Region Mask ({ks}x{ks})\n(Red = Enhanced Pixels)")
        axes[1, idx].axis("off")

    fig.suptitle(f"Local Enhancement via Local Statistics (k0={k0_opt}, k1={k1_opt}, k2={k2_opt}, E={E_opt})",
                 fontsize=14, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(results_dir, "02_local_stats_enhancement.png"), dpi=200)
    plt.close()

    gamma_candidates = [0.30, 0.40, 0.50, 0.60, 0.75, 1.50]
    best_global_gamma = 0.45
    img_gamma_best = global_gamma_correction(img, best_global_gamma)
    cv2.imwrite(os.path.join(results_dir, "enhanced_global_gamma.png"), img_gamma_best)

    fig, axes = plt.subplots(2, 3, figsize=(15, 10))
    for idx, g in enumerate(gamma_candidates):
        ax = axes.flat[idx]
        g_img = global_gamma_correction(img, g)
        ax.imshow(g_img, cmap="gray", vmin=0, vmax=255)
        marker = " (Best Global)" if abs(g - 0.45) < 0.01 else ""
        ax.set_title(f"Global Gamma = {g:.2f}{marker}")
        ax.axis("off")

    fig.suptitle("Global Gamma Correction Across Candidate Values", fontsize=14, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(results_dir, "03_global_gamma_correction.png"), dpi=200)
    plt.close()

    gamma_matrix_2x2 = np.array([
        [1.00, 0.85],
        [1.00, 0.45]
    ])

    img_local_gamma_2x2, r_splits_2, c_splits_2, info_2x2 = local_gamma_correction(
        img, grid_shape=(2, 2), gamma_matrix=gamma_matrix_2x2
    )
    cv2.imwrite(os.path.join(results_dir, "enhanced_local_gamma_2x2.png"), img_local_gamma_2x2)

    gamma_matrix_3x3 = np.array([
        [1.00, 1.00, 0.85],
        [1.00, 1.00, 0.45],
        [1.00, 1.00, 0.40]
    ])

    img_local_gamma_3x3, r_splits_3, c_splits_3, info_3x3 = local_gamma_correction(
        img, grid_shape=(3, 3), gamma_matrix=gamma_matrix_3x3
    )
    cv2.imwrite(os.path.join(results_dir, "enhanced_local_gamma_3x3.png"), img_local_gamma_3x3)

    fig, axes = plt.subplots(1, 2, figsize=(14, 7))

    disp_2x2 = cv2.cvtColor(img_local_gamma_2x2, cv2.COLOR_GRAY2RGB)
    for y in r_splits_2[1:-1]:
        cv2.line(disp_2x2, (0, y), (w, y), (255, 200, 0), 1)
    for x in c_splits_2[1:-1]:
        cv2.line(disp_2x2, (x, 0), (x, h), (255, 200, 0), 1)
    for inf in info_2x2:
        y_c = (inf["row_range"][0] + inf["row_range"][1]) // 2
        x_c = (inf["col_range"][0] + inf["col_range"][1]) // 2
        axes[0].text(x_c, y_c, rf"$\gamma$={inf['gamma']:.2f}",
                     color="yellow", fontsize=12, fontweight="bold",
                     ha="center", va="center", bbox=dict(boxstyle="round,pad=0.3", fc="black", alpha=0.6))
    axes[0].imshow(disp_2x2)
    axes[0].set_title("Local Gamma Correction (2x2 Grid)")
    axes[0].axis("off")

    disp_3x3 = cv2.cvtColor(img_local_gamma_3x3, cv2.COLOR_GRAY2RGB)
    for y in r_splits_3[1:-1]:
        cv2.line(disp_3x3, (0, y), (w, y), (0, 255, 255), 1)
    for x in c_splits_3[1:-1]:
        cv2.line(disp_3x3, (x, 0), (x, h), (0, 255, 255), 1)
    for inf in info_3x3:
        y_c = (inf["row_range"][0] + inf["row_range"][1]) // 2
        x_c = (inf["col_range"][0] + inf["col_range"][1]) // 2
        axes[1].text(x_c, y_c, rf"$\gamma$={inf['gamma']:.2f}",
                     color="cyan", fontsize=10, fontweight="bold",
                     ha="center", va="center", bbox=dict(boxstyle="round,pad=0.25", fc="black", alpha=0.6))
    axes[1].imshow(disp_3x3)
    axes[1].set_title("Local Gamma Correction (3x3 Grid)")
    axes[1].axis("off")

    plt.tight_layout()
    plt.savefig(os.path.join(results_dir, "04_local_gamma_correction.png"), dpi=200)
    plt.close()

    roi_y1, roi_y2, roi_x1, roi_x2 = 260, 460, 260, 420
    best_local_stats_img = local_stats_results[7][0]

    comparison_items = [
        ("Original Image", img),
        ("1. Global Hist. Eq.", img_ghe),
        ("2. Local Stats (7x7)", best_local_stats_img),
        ("3. Global Gamma (0.45)", img_gamma_best),
        ("4a. Local Gamma (2x2)", img_local_gamma_2x2),
        ("4b. Local Gamma (3x3)", img_local_gamma_3x3),
    ]

    fig, axes = plt.subplots(2, 6, figsize=(20, 7), gridspec_kw={"height_ratios": [1.4, 1.0]})
    for idx, (title, comp_img) in enumerate(comparison_items):
        vis_img = cv2.cvtColor(comp_img, cv2.COLOR_GRAY2RGB)
        cv2.rectangle(vis_img, (roi_x1, roi_y1), (roi_x2, roi_y2), (0, 255, 0), 2)
        axes[0, idx].imshow(vis_img)
        axes[0, idx].set_title(title, fontsize=11, fontweight="bold")
        axes[0, idx].axis("off")

        roi_crop = comp_img[roi_y1:roi_y2, roi_x1:roi_x2]
        axes[1, idx].imshow(roi_crop, cmap="gray", vmin=0, vmax=255)
        axes[1, idx].set_title("Dark Coil ROI Zoom", fontsize=10)
        axes[1, idx].axis("off")

    plt.suptitle("Comprehensive Comparison of All Enhancement Methods on Tungsten Filament",
                 fontsize=15, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(results_dir, "05_comprehensive_comparison.png"), dpi=200)
    plt.close()


if __name__ == "__main__":
    main()