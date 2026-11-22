import os
import cv2
import numpy as np
import matplotlib.pyplot as plt

STOP_PATH = "blury_stop_sign_6abb75c59064c.jpg"
OUTPUT_DIR = "output/stop_sign_experiments"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def contrast_stretch(l_channel, low_p=1, high_p=99):
    """Percentile-based contrast stretching for L channel."""
    v_min, v_max = np.percentile(l_channel, (low_p, high_p))
    stretched = np.clip((l_channel - v_min) * (255.0 / (v_max - v_min + 1e-5)), 0, 255)
    return stretched.astype(np.uint8)

def apply_clahe(l_channel, clip_limit=2.5, tile_size=(8, 8)):
    """Apply CLAHE to L channel."""
    clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_size)
    return clahe.apply(l_channel)

def lab_unsharp_pipeline(bgr_img, ksize=(5, 5), sigma=1.5, k=2.0, post_process=None):
    """
    Sharpen in LAB color space:
    1. Convert BGR to LAB
    2. Extract L (Luminance) channel
    3. Gaussian blur L channel
    4. Mask = L - L_blur
    5. L_sharp = L + k * Mask
    6. Optional post-processing on L: 'stretch' or 'clahe'
    7. Merge back with A, B channels and convert to RGB
    """
    lab = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    
    # Gaussian blur
    l_blur = cv2.GaussianBlur(l, ksize, sigma)
    # Mask (using float to avoid uint8 underflow)
    l_float = l.astype(np.float32)
    blur_float = l_blur.astype(np.float32)
    mask = l_float - blur_float
    l_sharp = np.clip(l_float + k * mask, 0, 255).astype(np.uint8)
    
    # Post processing
    if post_process == 'stretch':
        l_sharp = contrast_stretch(l_sharp)
    elif post_process == 'clahe':
        l_sharp = apply_clahe(l_sharp)
        
    lab_enhanced = cv2.merge([l_sharp, a, b])
    bgr_enhanced = cv2.cvtColor(lab_enhanced, cv2.COLOR_LAB2BGR)
    rgb_enhanced = cv2.cvtColor(bgr_enhanced, cv2.COLOR_BGR2RGB)
    return rgb_enhanced, bgr_enhanced, l_sharp

def run_experiments():
    bgr = cv2.imread(STOP_PATH)
    if bgr is None:
        print("Error: Image not found!")
        return

    rgb_orig = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    gray_orig = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)

    experiments = {
        "1. Baseline (5x5, s=1.5, k=2.0)": lab_unsharp_pipeline(bgr, (5, 5), 1.5, 2.0),
        "2. Larger Kernel (7x7, s=2.0, k=2.5)": lab_unsharp_pipeline(bgr, (7, 7), 2.0, 2.5),
        "3. Wide Footprint (9x9, s=2.5, k=3.0)": lab_unsharp_pipeline(bgr, (9, 9), 2.5, 3.0),
        "4. Aggressive Boost (9x9, s=2.5, k=3.5)": lab_unsharp_pipeline(bgr, (9, 9), 2.5, 3.5),
        "5. 7x7 (k=2.5) + Contrast Stretch": lab_unsharp_pipeline(bgr, (7, 7), 2.0, 2.5, post_process='stretch'),
        "6. 7x7 (k=2.5) + CLAHE": lab_unsharp_pipeline(bgr, (7, 7), 2.0, 2.5, post_process='clahe'),
        "7. 9x9 (k=3.0) + CLAHE (Ultimate)": lab_unsharp_pipeline(bgr, (9, 9), 2.5, 3.0, post_process='clahe'),
    }

    # Save individual images and compute metrics
    y_slice = 88
    x_start, x_end = 40, 120
    x_axis = np.arange(x_start, x_end)
    orig_prof = gray_orig[y_slice, x_start:x_end]

    print("=== Stop Sign Advanced Experiment Results ===")
    print(f"{'Experiment Name':<42} | {'Laplacian Var':<14} | {'Letter Contrast':<16}")
    print("-" * 78)
    
    # Baseline original contrast
    c_orig = (np.max(orig_prof) - np.min(orig_prof)) / (np.max(orig_prof) + np.min(orig_prof) + 1e-5)
    lap_orig = cv2.Laplacian(gray_orig, cv2.CV_64F).var()
    print(f"{'Original Blurry':<42} | {lap_orig:<14.2f} | {c_orig:<16.3f}")

    metrics = [("Original Blurry", lap_orig, c_orig)]

    for name, (rgb, bgr_out, l_out) in experiments.items():
        fname = name.split(". ")[1].replace(" ", "_").replace("(", "").replace(")", "").replace("+", "_plus_").replace("=", "").replace(",", "")
        cv2.imwrite(os.path.join(OUTPUT_DIR, f"{fname}.png"), bgr_out)

        gray = cv2.cvtColor(bgr_out, cv2.COLOR_BGR2GRAY)
        lap_var = cv2.Laplacian(gray, cv2.CV_64F).var()
        prof = gray[y_slice, x_start:x_end].astype(np.float64)
        c_val = (np.max(prof) - np.min(prof)) / (np.max(prof) + np.min(prof) + 1e-5)
        print(f"{name:<42} | {lap_var:<14.2f} | {c_val:<16.3f}")
        metrics.append((name, lap_var, c_val))

    # Plot 1: Visual Comparison Grid
    fig, axes = plt.subplots(2, 4, figsize=(20, 10))
    axes[0, 0].imshow(rgb_orig)
    axes[0, 0].set_title("Original Blurry", fontsize=12, fontweight='bold')
    axes[0, 0].axis('off')

    plot_items = list(experiments.items())
    for idx, (name, (rgb, _, _)) in enumerate(plot_items):
        r = (idx + 1) // 4
        c = (idx + 1) % 4
        axes[r, c].imshow(rgb)
        axes[r, c].set_title(name, fontsize=11, fontweight='bold' if 'Ultimate' in name or 'CLAHE' in name else 'normal')
        axes[r, c].axis('off')

    plt.tight_layout()
    comparison_grid_path = os.path.join(OUTPUT_DIR, "stop_sign_advanced_comparison.png")
    plt.savefig(comparison_grid_path, dpi=300)
    plt.close()
    print(f"\nSaved visual comparison grid to: {comparison_grid_path}")

    # Plot 2: Intensity Scanline Profile Comparison (Edge Steepness & Contrast)
    plt.figure(figsize=(14, 7))
    plt.plot(x_axis, orig_prof, 'k--', label=f'Original Blurry (Contrast: {c_orig:.2f})', linewidth=2)
    
    # Compare Baseline vs 9x9 vs 9x9+CLAHE
    exp1_gray = cv2.cvtColor(experiments["1. Baseline (5x5, s=1.5, k=2.0)"][1], cv2.COLOR_BGR2GRAY)
    exp3_gray = cv2.cvtColor(experiments["3. Wide Footprint (9x9, s=2.5, k=3.0)"][1], cv2.COLOR_BGR2GRAY)
    exp7_gray = cv2.cvtColor(experiments["7. 9x9 (k=3.0) + CLAHE (Ultimate)"][1], cv2.COLOR_BGR2GRAY)

    p1 = exp1_gray[y_slice, x_start:x_end]
    p3 = exp3_gray[y_slice, x_start:x_end]
    p7 = exp7_gray[y_slice, x_start:x_end]

    plt.plot(x_axis, p1, 'b-', label='Baseline 5x5, k=2.0 (Steeper)', linewidth=1.8)
    plt.plot(x_axis, p3, 'orange', label='Wide 9x9, s=2.5, k=3.0 (Much Steeper & Higher Peaks)', linewidth=2.2)
    plt.plot(x_axis, p7, 'r-', label='9x9 + CLAHE (Ultimate: Maximum Edge Slope & Letter Contrast)', linewidth=2.5)

    plt.axhline(y=np.max(p7), color='red', linestyle=':', alpha=0.6, label=f'Peak White: {np.max(p7)}')
    plt.axhline(y=np.min(p7), color='red', linestyle=':', alpha=0.6, label=f'Trough Red: {np.min(p7)}')

    plt.title("Intensity Cross-Section: Edge Acutance & Letter Contrast Comparison", fontsize=14, fontweight='bold')
    plt.xlabel("Pixel X Coordinate Across Letter 'T'", fontsize=12)
    plt.ylabel("Intensity (0 - 255)", fontsize=12)
    plt.grid(True, alpha=0.3)
    plt.legend(loc='lower right', fontsize=11)
    plt.tight_layout()

    profile_path = os.path.join(OUTPUT_DIR, "stop_sign_advanced_profile.png")
    plt.savefig(profile_path, dpi=300)
    plt.close()
    print(f"Saved intensity scanline profile to: {profile_path}")

if __name__ == "__main__":
    run_experiments()
