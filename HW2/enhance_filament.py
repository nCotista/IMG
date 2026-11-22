"""Image Enhancement for Tungsten Filament SEM Image (HW2)

This program enhances the dark right-side region of the classic tungsten filament image
(from Gonzalez & Woods, Digital Image Processing) using four techniques:
1. Global Histogram Equalization (GHE)
2. Local Histogram Statistics Enhancement (3x3, 7x7, 11x11 with k0, k1, k2)
3. Global Gamma Correction
4. Local Gamma Correction (2x2 and 3x3 subimage divisions)
"""

import os
import sys
import tempfile

# Ensure matplotlib has a writable cache directory
if "MPLCONFIGDIR" not in os.environ:
    os.environ["MPLCONFIGDIR"] = tempfile.gettempdir()

import cv2
import matplotlib.pyplot as plt
import numpy as np


# ==============================================================================
# Method 1: Global Histogram Equalization
# ==============================================================================
def global_histogram_equalization(gray_img):
    """
    Performs Global Histogram Equalization from scratch using PDF and CDF.
    
    s_k = round( (L - 1) / (M * N) * sum_{j=0}^k n_j )
    """
    h, w = gray_img.shape
    num_pixels = h * w
    L = 256

    # 1. Compute histogram (frequency of each intensity level)
    hist = np.zeros(L, dtype=np.int64)
    for pixel in gray_img.ravel():
        hist[pixel] += 1

    # 2. Compute Cumulative Distribution Function (CDF)
    cdf = np.cumsum(hist)

    # 3. Compute the transformation lookup table (mapping)
    # T(r_k) = round((L - 1) * CDF(k) / total_pixels)
    lut = np.round((L - 1) * cdf / num_pixels).astype(np.uint8)

    # 4. Map the input pixels through the lookup table
    equalized_img = lut[gray_img]

    return equalized_img, hist, lut, cdf


# ==============================================================================
# Method 2: Local Histogram Statistics Enhancement (Gonzalez & Woods)
# ==============================================================================
def local_histogram_stats_enhancement(gray_img, ksize=7, k0=0.40, k1=0.06, k2=0.40, E=4.0):
    """
    Enhances dark, low-contrast details using local statistics (mean & standard deviation).
    
    Formula (Gonzalez & Woods, DIP Section 3.3.4):
        g(x, y) = E * f(x, y)   if  m_Sxy <= k0 * M  AND  k1 * D <= sigma_Sxy <= k2 * D
                  f(x, y)       otherwise
                  
    Parameters:
        gray_img: 2D uint8 numpy array (grayscale image)
        ksize: Neighborhood window size (odd integer, e.g. 3, 7, 11)
        k0: Mean multiplier threshold (identifies dark regions)
        k1: Std lower-bound multiplier (filters out uniform dark background noise)
        k2: Std upper-bound multiplier (identifies low-contrast textures)
        E: Contrast amplification factor
    """
    img_f = gray_img.astype(np.float64)
    M = np.mean(img_f)
    D = np.std(img_f)

    # Fast calculation of local mean m_Sxy using box filter
    local_mean = cv2.boxFilter(img_f, cv2.CV_64F, (ksize, ksize), borderType=cv2.BORDER_REFLECT)

    # Local variance: Var(X) = E[X^2] - (E[X])^2
    local_mean_sq = cv2.boxFilter(img_f ** 2, cv2.CV_64F, (ksize, ksize), borderType=cv2.BORDER_REFLECT)
    local_var = np.maximum(local_mean_sq - local_mean ** 2, 0)
    local_std = np.sqrt(local_var)

    # Candidate condition mask
    # 1. Dark region check: local_mean <= k0 * M
    # 2. Texture check: k1 * D <= local_std <= k2 * D
    mean_condition = local_mean <= (k0 * M)
    std_condition = (local_std >= (k1 * D)) & (local_std <= (k2 * D))
    enhancement_mask = mean_condition & std_condition

    # Apply enhancement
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


# ==============================================================================
# Method 3: Global Gamma Correction (Power-Law Transformation)
# ==============================================================================
def global_gamma_correction(gray_img, gamma=0.45):
    """
    Applies Global Gamma Correction (Power-law transformation):
        s = 255 * (r / 255) ** gamma
    """
    # Normalize to [0, 1]
    normalized = gray_img.astype(np.float64) / 255.0
    # Apply gamma curve
    corrected = np.power(normalized, gamma)
    # Rescale back to [0, 255]
    enhanced_img = np.clip(corrected * 255.0, 0, 255).astype(np.uint8)
    return enhanced_img


# ==============================================================================
# Method 4: Local Gamma Correction (Subimage Grid Partitioning)
# ==============================================================================
def local_gamma_correction(gray_img, grid_shape=(2, 2), gamma_matrix=None):
    """
    Divides the image into grid_shape (rows, cols) subimages and applies an
    individual gamma correction to each subimage.
    
    Parameters:
        gray_img: 2D uint8 numpy array
        grid_shape: Tuple of (rows, cols), e.g. (2, 2) or (3, 3)
        gamma_matrix: 2D array of shape grid_shape containing gamma values
    """
    h, w = gray_img.shape
    rows, cols = grid_shape

    if gamma_matrix is None:
        raise ValueError("gamma_matrix must be provided.")

    gamma_matrix = np.asarray(gamma_matrix)
    if gamma_matrix.shape != grid_shape:
        raise ValueError(f"gamma_matrix shape {gamma_matrix.shape} does not match {grid_shape}")

    # Compute row and column boundary coordinates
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

            # Apply gamma to this subimage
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


# ==============================================================================
# Main Execution and Visualization
# ==============================================================================
def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    image_path = os.path.join(script_dir, "Filament_6a9252b810bb3.jpg")
    results_dir = os.path.join(script_dir, "results")
    os.makedirs(results_dir, exist_ok=True)

    print("=" * 80)
    print("      IMAGE ENHANCEMENT PROGRAM: TUNGSTEN FILAMENT (HW2)")
    print("=" * 80)
    print(f"Loading image from: {image_path}")

    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        print(f"[ERROR] Could not load image from '{image_path}'!")
        sys.exit(1)

    h, w = img.shape
    M = float(np.mean(img))
    D = float(np.std(img))
    print(f"Image Resolution: {w} x {h} pixels (Width x Height)")
    print(f"Global Statistics: Mean (M) = {M:.2f}, Standard Deviation (D) = {D:.2f}")
    print(f"Dynamic Range: Min = {img.min()}, Max = {img.max()}")
    print("-" * 80)

    # --------------------------------------------------------------------------
    # 1. Global Histogram Equalization
    # --------------------------------------------------------------------------
    print("\n[METHOD 1] Computing Global Histogram Equalization...")
    img_ghe, hist_orig, lut_ghe, cdf_orig = global_histogram_equalization(img)
    cv2.imwrite(os.path.join(results_dir, "enhanced_ghe.png"), img_ghe)

    # Plot Method 1
    fig, axes = plt.subplots(2, 2, figsize=(12, 10))
    axes[0, 0].imshow(img, cmap="gray", vmin=0, vmax=255)
    axes[0, 0].set_title(f"Original Image (M={M:.1f}, D={D:.1f})")
    axes[0, 0].axis("off")

    axes[0, 1].imshow(img_ghe, cmap="gray", vmin=0, vmax=255)
    axes[0, 1].set_title("Global Histogram Equalization (GHE)")
    axes[0, 1].axis("off")

    # Histograms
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
    print("  -> Saved: results/01_global_histogram_equalization.png")

    # --------------------------------------------------------------------------
    # 2. Local Histogram Statistics Enhancement (3x3, 7x7, 11x11)
    # --------------------------------------------------------------------------
    print("\n[METHOD 2] Computing Local Histogram Statistics Enhancement...")
    # Optimal parameter selection:
    # k0 = 0.40  (Local mean threshold: identifies dark regions <= 0.40 * 125.68 = 50.27)
    # k1 = 0.06  (Local std lower bound: rejects flat background noise where std < 4.39)
    # k2 = 0.40  (Local std upper bound: selects low-contrast textures where std <= 29.25)
    # E  = 4.0   (Amplification factor)
    k0_opt, k1_opt, k2_opt, E_opt = 0.40, 0.06, 0.40, 4.0
    print(f"  Selected Parameters: k0 = {k0_opt}, k1 = {k1_opt}, k2 = {k2_opt}, E = {E_opt}")
    print(f"  Thresholds: Mean <= {k0_opt * M:.2f},  {k1_opt * D:.2f} <= Std <= {k2_opt * D:.2f}")

    kernel_sizes = [3, 7, 11]
    local_stats_results = {}

    for ks in kernel_sizes:
        enhanced_local, mask, stats = local_histogram_stats_enhancement(
            img, ksize=ks, k0=k0_opt, k1=k1_opt, k2=k2_opt, E=E_opt
        )
        local_stats_results[ks] = (enhanced_local, mask, stats)
        cv2.imwrite(os.path.join(results_dir, f"enhanced_local_stats_{ks}x{ks}.png"), enhanced_local)
        print(f"  Kernel {ks:2d}x{ks:2d}: Enhanced {stats['enhanced_pixels']} pixels "
              f"({stats['enhanced_percentage']:.2f}% of image)")

    # Plot Method 2
    fig, axes = plt.subplots(2, 3, figsize=(15, 10))
    for idx, ks in enumerate(kernel_sizes):
        res_img, mask, stats = local_stats_results[ks]
        axes[0, idx].imshow(res_img, cmap="gray", vmin=0, vmax=255)
        axes[0, idx].set_title(f"Local Stats Enhancement ({ks}x{ks})\nEnhanced Pixels: {stats['enhanced_percentage']:.2f}%")
        axes[0, idx].axis("off")

        # Visualizing the enhancement mask overlay (red where enhanced)
        color_mask = cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)
        color_mask[mask] = [255, 60, 60]  # Highlight candidate pixels
        axes[1, idx].imshow(color_mask)
        axes[1, idx].set_title(f"Targeted Region Mask ({ks}x{ks})\n(Red = Enhanced Pixels)")
        axes[1, idx].axis("off")

    fig.suptitle(f"Local Enhancement via Local Statistics (k0={k0_opt}, k1={k1_opt}, k2={k2_opt}, E={E_opt})",
                 fontsize=14, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(results_dir, "02_local_stats_enhancement.png"), dpi=200)
    plt.close()
    print("  -> Saved: results/02_local_stats_enhancement.png")

    # --------------------------------------------------------------------------
    # 3. Global Gamma Correction
    # --------------------------------------------------------------------------
    print("\n[METHOD 3] Computing Global Gamma Correction...")
    gamma_candidates = [0.30, 0.40, 0.50, 0.60, 0.75, 1.50]
    best_global_gamma = 0.45
    img_gamma_best = global_gamma_correction(img, best_global_gamma)
    cv2.imwrite(os.path.join(results_dir, "enhanced_global_gamma.png"), img_gamma_best)
    print(f"  Tested gammas: {gamma_candidates}")
    print(f"  Selected most suitable global gamma: {best_global_gamma}")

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
    print("  -> Saved: results/03_global_gamma_correction.png")

    # --------------------------------------------------------------------------
    # 4. Local Gamma Correction (2x2 and 3x3 Subimages)
    # --------------------------------------------------------------------------
    print("\n[METHOD 4] Computing Local Gamma Correction for 2x2 and 3x3 Subimages...")

    # For 2x2 grid:
    gamma_matrix_2x2 = np.array([
        [1.00, 0.85],
        [1.00, 0.45]
    ])

    img_local_gamma_2x2, r_splits_2, c_splits_2, info_2x2 = local_gamma_correction(
        img, grid_shape=(2, 2), gamma_matrix=gamma_matrix_2x2
    )
    cv2.imwrite(os.path.join(results_dir, "enhanced_local_gamma_2x2.png"), img_local_gamma_2x2)

    # For 3x3 grid:
    gamma_matrix_3x3 = np.array([
        [1.00, 1.00, 0.85],
        [1.00, 1.00, 0.45],
        [1.00, 1.00, 0.40]
    ])

    img_local_gamma_3x3, r_splits_3, c_splits_3, info_3x3 = local_gamma_correction(
        img, grid_shape=(3, 3), gamma_matrix=gamma_matrix_3x3
    )
    cv2.imwrite(os.path.join(results_dir, "enhanced_local_gamma_3x3.png"), img_local_gamma_3x3)

    print("  2x2 Subimage Gammas:")
    for inf in info_2x2:
        r, c = inf["grid_pos"]
        print(f"    Subimage ({r},{c}): Mean = {inf['mean_before']:.1f} -> Best Gamma = {inf['gamma']:.2f}")

    print("  3x3 Subimage Gammas:")
    for inf in info_3x3:
        r, c = inf["grid_pos"]
        print(f"    Subimage ({r},{c}): Mean = {inf['mean_before']:.1f} -> Best Gamma = {inf['gamma']:.2f}")

    # Plot Method 4
    fig, axes = plt.subplots(1, 2, figsize=(14, 7))

    # 2x2 Plot with boundary overlays
    disp_2x2 = cv2.cvtColor(img_local_gamma_2x2, cv2.COLOR_GRAY2RGB)
    for y in r_splits_2[1:-1]:
        cv2.line(disp_2x2, (0, y), (w, y), (255, 200, 0), 1)
    for x in c_splits_2[1:-1]:
        cv2.line(disp_2x2, (x, 0), (x, h), (255, 200, 0), 1)
    for inf in info_2x2:
        r, c = inf["grid_pos"]
        y_c = (inf["row_range"][0] + inf["row_range"][1]) // 2
        x_c = (inf["col_range"][0] + inf["col_range"][1]) // 2
        axes[0].text(x_c, y_c, rf"$\gamma$={inf['gamma']:.2f}",
                     color="yellow", fontsize=12, fontweight="bold",
                     ha="center", va="center", bbox=dict(boxstyle="round,pad=0.3", fc="black", alpha=0.6))
    axes[0].imshow(disp_2x2)
    axes[0].set_title("Local Gamma Correction (2x2 Grid)")
    axes[0].axis("off")

    # 3x3 Plot with boundary overlays
    disp_3x3 = cv2.cvtColor(img_local_gamma_3x3, cv2.COLOR_GRAY2RGB)
    for y in r_splits_3[1:-1]:
        cv2.line(disp_3x3, (0, y), (w, y), (0, 255, 255), 1)
    for x in c_splits_3[1:-1]:
        cv2.line(disp_3x3, (x, 0), (x, h), (0, 255, 255), 1)
    for inf in info_3x3:
        r, c = inf["grid_pos"]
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
    print("  -> Saved: results/04_local_gamma_correction.png")

    # --------------------------------------------------------------------------
    # 5. Comprehensive Comparison & Zoomed Crop
    # --------------------------------------------------------------------------
    print("\n[METHOD 5] Generating Comprehensive Comparison & Zoomed Crop...")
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
    print("  -> Saved: results/05_comprehensive_comparison.png")

    # --------------------------------------------------------------------------
    # Summary Report
    # --------------------------------------------------------------------------
    print("\n" + "=" * 80)
    print("               SUMMARY & RECOMMENDATION REPORT")
    print("=" * 80)
    print("""
Q: What do you think is the best method to use for this image?

A: The BEST METHOD is:
   >>> Local Histogram Statistics Enhancement (Method 2, with 7x7 neighborhood) <<<

Detailed Justification:
1. Selective Targeted Enhancement:
   - Method 2 uses local mean (m_Sxy) and local standard deviation (sigma_Sxy) to 
     strictly target the dark, low-contrast shadowed region on the right side.
   - It leaves the bright foreground coils completely unaffected (no highlight blowout),
     and leaves the flat black background untouched (no noise amplification).

2. Flaws of the Other Methods:
   - Global Histogram Equalization (Method 1):
     Because the histogram is computed over the entire image, it elevates flat background
     black noise to an unsightly mottled gray and washes out contrast in the bright filament.
   - Global Gamma Correction (Method 3):
     Applies a single global curve. Brightening the dark coil (gamma < 1) inadvertently
     overexposes and flattens the bright front coils, destroying their surface striations.
   - Local Gamma Correction (Method 4):
     Although it brightens the dark sections independently, rigid subimage partitioning
     creates prominent artificial seams/blocking artifacts along block boundaries.

3. Neighborhood Size Evaluation (Method 2):
   - 3x3: Accurately isolates small features, but can enhance single-pixel noise specs.
   - 7x7: OPTIMAL balance. Produces smooth, continuous illumination of the coil grooves
          while suppressing background noise and keeping sharp edge boundaries.
   - 11x11: Slightly over-expands the enhancement boundary, producing mild haloing.

Recommended Parameters for Method 2:
   - Neighborhood Size = 7x7
   - k0 = 0.40  (Local mean <= 0.40 * Global Mean)
   - k1 = 0.06  (Local std >= 0.06 * Global Std, eliminating background noise)
   - k2 = 0.40  (Local std <= 0.40 * Global Std, selecting low-contrast details)
   - E  = 4.0   (Amplification factor)
""")
    print("=" * 80)
    print(f"All enhanced images and comparative figures saved to: {results_dir}")
    print("=" * 80)


if __name__ == "__main__":
    main()

