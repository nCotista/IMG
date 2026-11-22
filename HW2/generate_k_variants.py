"""Generate Comprehensive Variants of Parameters (k0, k1, k2, kernel sizes)
for Local Histogram Statistics Enhancement on Tungsten Filament Image.

Output directory: /Users/ncotista/Documents/localproject/IMG/HW2/results/k_variants
"""

import os
import sys
import tempfile

if "MPLCONFIGDIR" not in os.environ:
    os.environ["MPLCONFIGDIR"] = tempfile.gettempdir()

import cv2
import matplotlib.pyplot as plt
import numpy as np


def local_stats_enhancement(img_f, M, D, ksize=7, k0=0.40, k1=0.06, k2=0.40, E=4.0):
    """Computes local statistics enhancement using Gonzalez & Woods formulation."""
    local_mean = cv2.boxFilter(img_f, cv2.CV_64F, (ksize, ksize), borderType=cv2.BORDER_REFLECT)
    local_mean_sq = cv2.boxFilter(img_f ** 2, cv2.CV_64F, (ksize, ksize), borderType=cv2.BORDER_REFLECT)
    local_var = np.maximum(local_mean_sq - local_mean ** 2, 0)
    local_std = np.sqrt(local_var)

    mask = (local_mean <= (k0 * M)) & (local_std >= (k1 * D)) & (local_std <= (k2 * D))
    enhanced = img_f.copy()
    enhanced[mask] = img_f[mask] * E
    enhanced_clipped = np.clip(enhanced, 0, 255).astype(np.uint8)
    
    num_pixels = int(np.sum(mask))
    pct = (num_pixels / img_f.size) * 100.0
    return enhanced_clipped, mask, num_pixels, pct


def main():
    base_dir = "/Users/ncotista/Documents/localproject/IMG/HW2"
    img_path = os.path.join(base_dir, "Filament_6a9252b810bb3.jpg")
    out_root = os.path.join(base_dir, "results", "k_variants")

    # Subdirectories
    dir_k0 = os.path.join(out_root, "varying_k0")
    dir_k1 = os.path.join(out_root, "varying_k1")
    dir_k2 = os.path.join(out_root, "varying_k2")
    dir_kernels = os.path.join(out_root, "varying_kernels")
    dir_combos = os.path.join(out_root, "key_combinations")

    for d in [dir_k0, dir_k1, dir_k2, dir_kernels, dir_combos]:
        os.makedirs(d, exist_ok=True)

    print("=" * 80)
    print("      GENERATING VARIANTS OF PARAMETERS (k0, k1, k2, KERNELS)")
    print("=" * 80)

    img = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        print(f"Error: could not load {img_path}")
        sys.exit(1)

    img_f = img.astype(np.float64)
    M = float(np.mean(img_f))
    D = float(np.std(img_f))
    print(f"Loaded image: {img.shape[1]}x{img.shape[0]} | Mean M={M:.2f}, Std D={D:.2f}")

    # =========================================================================
    # 1. Varying k0 (Local Mean Threshold)
    # Fixed: k1 = 0.06, k2 = 0.40, E = 4.0, ksize = 7
    # =========================================================================
    print("\n[1/4] Processing varying k0...")
    k0_values = [0.10, 0.20, 0.30, 0.35, 0.40, 0.45, 0.50, 0.60]
    k0_results = []

    for k0 in k0_values:
        res, mask, px, pct = local_stats_enhancement(
            img_f, M, D, ksize=7, k0=k0, k1=0.06, k2=0.40, E=4.0
        )
        # Save standalone image
        fname = f"k0_{k0:.2f}_k1_0.06_k2_0.40_7x7.png"
        cv2.imwrite(os.path.join(dir_k0, fname), res)
        # Save overlay mask
        mask_vis = cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)
        mask_vis[mask] = [255, 50, 50]
        cv2.imwrite(os.path.join(dir_k0, f"mask_{fname}"), mask_vis)

        k0_results.append((k0, res, mask, px, pct))
        print(f"  k0 = {k0:.2f} (Mean <= {k0*M:5.1f}): {px:6d} px ({pct:5.2f}%) -> {fname}")

    # Grid plot for k0
    fig, axes = plt.subplots(2, 4, figsize=(18, 9))
    for idx, (k0, res, mask, px, pct) in enumerate(k0_results):
        ax = axes.flat[idx]
        ax.imshow(res, cmap="gray", vmin=0, vmax=255)
        marker = " ★ (Optimal)" if k0 == 0.40 else ""
        ax.set_title(f"k0 = {k0:.2f} (m <= {k0*M:.1f}){marker}\nPixels: {px:,} ({pct:.1f}%)",
                     fontsize=10, fontweight="bold" if k0 == 0.40 else "normal")
        ax.axis("off")
    plt.suptitle("Effect of Varying k0 (Local Mean Threshold) [Fixed: k1=0.06, k2=0.40, 7x7, E=4.0]",
                 fontsize=14, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(dir_k0, "01_grid_varying_k0.png"), dpi=200)
    plt.close()

    # =========================================================================
    # 2. Varying k1 (Local Std Lower Bound Threshold)
    # Fixed: k0 = 0.40, k2 = 0.40, E = 4.0, ksize = 7
    # =========================================================================
    print("\n[2/4] Processing varying k1...")
    k1_values = [0.01, 0.02, 0.04, 0.06, 0.08, 0.10, 0.12, 0.15]
    k1_results = []

    for k1 in k1_values:
        res, mask, px, pct = local_stats_enhancement(
            img_f, M, D, ksize=7, k0=0.40, k1=k1, k2=0.40, E=4.0
        )
        fname = f"k0_0.40_k1_{k1:.2f}_k2_0.40_7x7.png"
        cv2.imwrite(os.path.join(dir_k1, fname), res)
        mask_vis = cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)
        mask_vis[mask] = [255, 50, 50]
        cv2.imwrite(os.path.join(dir_k1, f"mask_{fname}"), mask_vis)

        k1_results.append((k1, res, mask, px, pct))
        print(f"  k1 = {k1:.2f} (Std >= {k1*D:5.1f}): {px:6d} px ({pct:5.2f}%) -> {fname}")

    # Grid plot for k1
    fig, axes = plt.subplots(2, 4, figsize=(18, 9))
    for idx, (k1, res, mask, px, pct) in enumerate(k1_results):
        ax = axes.flat[idx]
        ax.imshow(res, cmap="gray", vmin=0, vmax=255)
        marker = " ★ (Optimal)" if k1 == 0.06 else (" (Textbook)" if k1 == 0.02 else "")
        ax.set_title(f"k1 = {k1:.2f} (std >= {k1*D:.1f}){marker}\nPixels: {px:,} ({pct:.1f}%)",
                     fontsize=10, fontweight="bold" if k1 in [0.02, 0.06] else "normal")
        ax.axis("off")
    plt.suptitle("Effect of Varying k1 (Std Lower Bound - Background Noise Filter) [Fixed: k0=0.40, k2=0.40, 7x7, E=4.0]",
                 fontsize=14, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(dir_k1, "02_grid_varying_k1.png"), dpi=200)
    plt.close()

    # =========================================================================
    # 3. Varying k2 (Local Std Upper Bound Threshold)
    # Fixed: k0 = 0.40, k1 = 0.06, E = 4.0, ksize = 7
    # =========================================================================
    print("\n[3/4] Processing varying k2...")
    k2_values = [0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.80, 1.00]
    k2_results = []

    for k2 in k2_values:
        res, mask, px, pct = local_stats_enhancement(
            img_f, M, D, ksize=7, k0=0.40, k1=0.06, k2=k2, E=4.0
        )
        fname = f"k0_0.40_k1_0.06_k2_{k2:.2f}_7x7.png"
        cv2.imwrite(os.path.join(dir_k2, fname), res)
        mask_vis = cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)
        mask_vis[mask] = [255, 50, 50]
        cv2.imwrite(os.path.join(dir_k2, f"mask_{fname}"), mask_vis)

        k2_results.append((k2, res, mask, px, pct))
        print(f"  k2 = {k2:.2f} (Std <= {k2*D:5.1f}): {px:6d} px ({pct:5.2f}%) -> {fname}")

    # Grid plot for k2
    fig, axes = plt.subplots(2, 4, figsize=(18, 9))
    for idx, (k2, res, mask, px, pct) in enumerate(k2_results):
        ax = axes.flat[idx]
        ax.imshow(res, cmap="gray", vmin=0, vmax=255)
        marker = " ★ (Optimal)" if k2 == 0.40 else ""
        ax.set_title(f"k2 = {k2:.2f} (std <= {k2*D:.1f}){marker}\nPixels: {px:,} ({pct:.1f}%)",
                     fontsize=10, fontweight="bold" if k2 == 0.40 else "normal")
        ax.axis("off")
    plt.suptitle("Effect of Varying k2 (Std Upper Bound - Texture Limit) [Fixed: k0=0.40, k1=0.06, 7x7, E=4.0]",
                 fontsize=14, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(dir_k2, "03_grid_varying_k2.png"), dpi=200)
    plt.close()

    # =========================================================================
    # 4. Kernel Sizes (3x3, 7x7, 11x11, 15x15) x Key Parameter Sets
    # =========================================================================
    print("\n[4/4] Processing kernel sizes x key parameter combinations...")
    param_sets = [
        ("Textbook (k0=0.40, k1=0.02, k2=0.40)", 0.40, 0.02, 0.40),
        ("Optimal Clean (k0=0.40, k1=0.06, k2=0.40)", 0.40, 0.06, 0.40),
        ("Aggressive (k0=0.50, k1=0.04, k2=0.50)", 0.50, 0.04, 0.50),
        ("Conservative (k0=0.35, k1=0.08, k2=0.35)", 0.35, 0.08, 0.35),
    ]
    kernels = [3, 7, 11, 15]

    fig, axes = plt.subplots(4, 4, figsize=(18, 18))
    for r_idx, (set_name, k0, k1, k2) in enumerate(param_sets):
        for c_idx, ks in enumerate(kernels):
            res, mask, px, pct = local_stats_enhancement(
                img_f, M, D, ksize=ks, k0=k0, k1=k1, k2=k2, E=4.0
            )
            # Save standalone
            fname = f"combo_set{r_idx+1}_{ks}x{ks}_k0_{k0}_k1_{k1}_k2_{k2}.png"
            cv2.imwrite(os.path.join(dir_combos, fname), res)

            ax = axes[r_idx, c_idx]
            ax.imshow(res, cmap="gray", vmin=0, vmax=255)
            is_opt = (ks == 7 and k0 == 0.40 and k1 == 0.06)
            star = " ★ BEST" if is_opt else ""
            ax.set_title(f"{ks}x{ks} {star}\nPxl: {pct:.1f}%", fontsize=9,
                         fontweight="bold" if is_opt else "normal")
            ax.axis("off")
            if c_idx == 0:
                ax.set_ylabel(set_name, fontsize=10, fontweight="bold", labelpad=10)

    plt.suptitle("Matrix of Neighborhood Kernel Sizes (3x3 to 15x15) vs Key Parameter Sets",
                 fontsize=15, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(dir_kernels, "04_grid_kernels_vs_k.png"), dpi=200)
    plt.close()

    # =========================================================================
    # 5. Master Summary Overview Image
    # =========================================================================
    fig, axes = plt.subplots(3, 4, figsize=(18, 14))

    # Row 1: Key k0 variations
    for c_idx, k0_val in enumerate([0.20, 0.30, 0.40, 0.50]):
        res, _, px, pct = local_stats_enhancement(img_f, M, D, ksize=7, k0=k0_val, k1=0.06, k2=0.40)
        ax = axes[0, c_idx]
        ax.imshow(res, cmap="gray", vmin=0, vmax=255)
        ax.set_title(f"k0 = {k0_val:.2f} (Fixed: k1=0.06, k2=0.40, 7x7)\nPxl: {pct:.1f}%", fontsize=10)
        ax.axis("off")

    # Row 2: Key k1 variations
    for c_idx, k1_val in enumerate([0.02, 0.06, 0.10, 0.15]):
        res, _, px, pct = local_stats_enhancement(img_f, M, D, ksize=7, k0=0.40, k1=k1_val, k2=0.40)
        ax = axes[1, c_idx]
        ax.imshow(res, cmap="gray", vmin=0, vmax=255)
        note = " (Textbook)" if k1_val==0.02 else (" (★ Optimal Clean)" if k1_val==0.06 else "")
        ax.set_title(f"k1 = {k1_val:.2f}{note}\nPxl: {pct:.1f}%", fontsize=10)
        ax.axis("off")

    # Row 3: Kernel sizes with Optimal k
    for c_idx, ks in enumerate([3, 7, 11, 15]):
        res, _, px, pct = local_stats_enhancement(img_f, M, D, ksize=ks, k0=0.40, k1=0.06, k2=0.40)
        ax = axes[2, c_idx]
        ax.imshow(res, cmap="gray", vmin=0, vmax=255)
        note = " (★ Best Overall)" if ks==7 else ""
        ax.set_title(f"Kernel {ks}x{ks}{note}\nPxl: {pct:.1f}%", fontsize=10)
        ax.axis("off")

    axes[0, 0].set_ylabel("Varying k0\n(Mean Threshold)", fontsize=11, fontweight="bold", labelpad=10)
    axes[1, 0].set_ylabel("Varying k1\n(Noise Filter)", fontsize=11, fontweight="bold", labelpad=10)
    axes[2, 0].set_ylabel("Varying Kernel\n(Window Size)", fontsize=11, fontweight="bold", labelpad=10)

    plt.suptitle("Summary Overview of Local Enhancement Parameter Variants (k0, k1, k2, Window Sizes)",
                 fontsize=15, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(out_root, "00_summary_k_variants_overview.png"), dpi=200)
    plt.close()

    print("\n" + "=" * 80)
    print("ALL K-VARIANT IMAGES AND COMPARISON GRIDS CREATED SUCCESSFULLY!")
    print(f"Destination folder: {out_root}")
    print("=" * 80)


if __name__ == "__main__":
    main()

