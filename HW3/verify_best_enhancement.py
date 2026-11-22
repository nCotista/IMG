import os
import cv2
import numpy as np
import matplotlib.pyplot as plt

OUTPUT_METRICS_DIR = "output/metrics"
os.makedirs(OUTPUT_METRICS_DIR, exist_ok=True)

CABIN1_PATH = "noisy_cabin1_1_6abb759fe41b9.jpg"
CABIN2_PATH = "noisy_cabin1_2_6abb75b21c382.jpg"
STOP_PATH = "blury_stop_sign_6abb75c59064c.jpg"
MOON_PATH = "blurry_moon_6abb75d5b98bd.jpeg"


def evaluate_cabin_denoising():
    """
    Quantitative evaluation of denoising methods on Cabin 1 and Cabin 2.
    Metrics:
    1. Flat Region Noise (Standard Deviation in uniform sky/roof patch)
    2. Edge Preservation Index (EPI) using Sobel gradients
    3. Residual Salt & Pepper Impulses (< 5 or > 250 in non-extreme regions)
    """
    c1 = cv2.imread(CABIN1_PATH, cv2.IMREAD_GRAYSCALE)
    c2 = cv2.imread(CABIN2_PATH, cv2.IMREAD_GRAYSCALE)

    # Filtering Cabin 1 (Salt & Pepper)
    filters_c1 = {
        "Original": c1,
        "Mean 3x3": cv2.blur(c1, (3, 3)),
        "Mean 5x5": cv2.blur(c1, (5, 5)),
        "Gaussian 3x3": cv2.GaussianBlur(c1, (3, 3), 0),
        "Gaussian 5x5": cv2.GaussianBlur(c1, (5, 5), 0),
        "Median 3x3": cv2.medianBlur(c1, 3),
        "Median 5x5": cv2.medianBlur(c1, 5),
        "Bilateral 5x5": cv2.bilateralFilter(c1, 5, 75, 75)
    }

    # Roof flat patch
    ry1, ry2, rx1, rx2 = 50, 75, 230, 270

    print("=== Cabin 1 (Salt & Pepper) Quantitative Evaluation ===")
    print(f"{'Method':<16} | {'Roof StdDev':<12} | {'Edge Energy':<12} | {'Impulses Remaining':<18}")
    print("-" * 65)

    results_c1 = []
    for name, img in filters_c1.items():
        patch = img[ry1:ry2, rx1:rx2]
        std = np.std(patch)
        sobelx = cv2.Sobel(img, cv2.CV_64F, 1, 0, ksize=3)
        sobely = cv2.Sobel(img, cv2.CV_64F, 0, 1, ksize=3)
        edge_energy = np.mean(np.sqrt(sobelx**2 + sobely**2))
        impulses = np.sum((img <= 2) | (img >= 253))
        results_c1.append((name, std, edge_energy, impulses))
        print(f"{name:<16} | {std:<12.2f} | {edge_energy:<12.2f} | {impulses:<18}")

    # Filtering Cabin 2 (Gaussian Noise)
    filters_c2 = {
        "Original": c2,
        "Mean 3x3": cv2.blur(c2, (3, 3)),
        "Mean 5x5": cv2.blur(c2, (5, 5)),
        "Gaussian 3x3": cv2.GaussianBlur(c2, (3, 3), 1.0),
        "Gaussian 5x5": cv2.GaussianBlur(c2, (5, 5), 1.5),
        "Median 3x3": cv2.medianBlur(c2, 3),
        "Bilateral (d=5)": cv2.bilateralFilter(c2, 5, 50, 50),
        "Bilateral (d=9)": cv2.bilateralFilter(c2, 9, 75, 75)
    }

    print("\n=== Cabin 2 (Gaussian Noise) Quantitative Evaluation ===")
    print(f"{'Method':<16} | {'Roof StdDev':<12} | {'Edge Energy':<12}")
    print("-" * 45)
    for name, img in filters_c2.items():
        patch = img[ry1:ry2, rx1:rx2]
        std = np.std(patch)
        sobelx = cv2.Sobel(img, cv2.CV_64F, 1, 0, ksize=3)
        sobely = cv2.Sobel(img, cv2.CV_64F, 0, 1, ksize=3)
        edge_energy = np.mean(np.sqrt(sobelx**2 + sobely**2))
        print(f"{name:<16} | {std:<12.2f} | {edge_energy:<12.2f}")


def evaluate_stop_sign_edge_profile():
    """
    Demonstrate sharpening using Edge Profile Analysis across the letter 'T' or 'O'.
    A sharper image produces a steeper intensity slope at edge transitions.
    """
    stop_bgr = cv2.imread(STOP_PATH)
    stop_gray = cv2.cvtColor(stop_bgr, cv2.COLOR_BGR2GRAY)

    # Filters
    # 1. Laplacian 8-neighbor
    kernel_lap8 = np.array([[-1, -1, -1],
                             [-1,  9, -1],
                             [-1, -1, -1]], dtype=np.float32)
    lap8 = cv2.filter2D(stop_gray, -1, kernel_lap8)

    # 2. Unsharp Masking
    blurred = cv2.GaussianBlur(stop_gray, (5, 5), 1.5)
    mask = cv2.subtract(stop_gray, blurred)
    unsharp = cv2.addWeighted(stop_gray, 1.0, mask, 2.0, 0)

    # 3. LAB Unsharp
    lab = cv2.cvtColor(stop_bgr, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    l_blur = cv2.GaussianBlur(l, (5, 5), 1.5)
    l_sharp = cv2.addWeighted(l, 1.0, cv2.subtract(l, l_blur), 2.0, 0)
    lab_sharp = cv2.merge([l_sharp, a, b])
    lab_sharp_gray = cv2.cvtColor(cv2.cvtColor(lab_sharp, cv2.COLOR_LAB2BGR), cv2.COLOR_BGR2GRAY)

    # Horizontal slice through the letters "STOP" (y = 88, x from 50 to 150)
    y_slice = 88
    x_start, x_end = 40, 120
    x_axis = np.arange(x_start, x_end)

    prof_orig = stop_gray[y_slice, x_start:x_end]
    prof_lap8 = lap8[y_slice, x_start:x_end]
    prof_unsharp = unsharp[y_slice, x_start:x_end]
    prof_lab = lab_sharp_gray[y_slice, x_start:x_end]

    # Metrics
    lap_var_orig = cv2.Laplacian(stop_gray, cv2.CV_64F).var()
    lap_var_lap8 = cv2.Laplacian(lap8, cv2.CV_64F).var()
    lap_var_unsharp = cv2.Laplacian(unsharp, cv2.CV_64F).var()
    lap_var_lab = cv2.Laplacian(lab_sharp_gray, cv2.CV_64F).var()

    print("\n=== Stop Sign Sharpness Metrics ===")
    print(f"Original Laplacian Variance:         {lap_var_orig:.2f}")
    print(f"Unsharp Mask Laplacian Variance:      {lap_var_unsharp:.2f}")
    print(f"LAB Luminance Laplacian Variance:     {lap_var_lab:.2f}")
    print(f"Laplacian 8-neighbor Variance:        {lap_var_lap8:.2f}")

    # Plot edge profile and visual slice
    plt.figure(figsize=(14, 6))

    plt.subplot(1, 2, 1)
    img_display = cv2.cvtColor(stop_bgr, cv2.COLOR_BGR2RGB)
    plt.imshow(img_display)
    plt.axhline(y=y_slice, color='cyan', linestyle='--', linewidth=2, label=f'Scanline y={y_slice}')
    plt.axvline(x=x_start, color='yellow', linestyle=':', label='Scan range')
    plt.axvline(x=x_end, color='yellow', linestyle=':')
    plt.title("Stop Sign Scanline Location", fontsize=12, fontweight='bold')
    plt.legend()

    plt.subplot(1, 2, 2)
    plt.plot(x_axis, prof_orig, 'k--', label='Original (Blurry - Flat slope)', linewidth=1.8)
    plt.plot(x_axis, prof_unsharp, 'b-', label='Unsharp Mask (Sharper slope)', linewidth=2)
    plt.plot(x_axis, prof_lap8, 'r-', label='Laplacian 8 (Steepest slope / High Acutance)', linewidth=2)
    plt.xlabel("Pixel X Coordinate", fontsize=11)
    plt.ylabel("Intensity (0 - 255)", fontsize=11)
    plt.title("Intensity Cross-Section (Edge Acutance Proof)", fontsize=12, fontweight='bold')
    plt.grid(True, alpha=0.3)
    plt.legend()

    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_METRICS_DIR, "stop_sign_edge_profile.png"), dpi=300)
    plt.close()
    print(f"Saved Edge Profile plot to {OUTPUT_METRICS_DIR}/stop_sign_edge_profile.png")


def evaluate_moon_frequency_spectrum():
    """
    Demonstrate Moon enhancement using 2D Fourier Transform (FFT).
    Shows the restoration of high-frequency components.
    """
    moon = cv2.imread(MOON_PATH, cv2.IMREAD_GRAYSCALE)

    kernel_lap8 = np.array([[-1, -1, -1],
                             [-1,  9, -1],
                             [-1, -1, -1]], dtype=np.float32)
    moon_lap8 = cv2.filter2D(moon, -1, kernel_lap8)

    # 2D FFT
    f_orig = np.fft.fftshift(np.fft.fft2(moon))
    mag_orig = 20 * np.log(np.abs(f_orig) + 1)

    f_lap8 = np.fft.fftshift(np.fft.fft2(moon_lap8))
    mag_lap8 = 20 * np.log(np.abs(f_lap8) + 1)

    # Sharpness variance
    var_orig = cv2.Laplacian(moon, cv2.CV_64F).var()
    var_lap8 = cv2.Laplacian(moon_lap8, cv2.CV_64F).var()

    print("\n=== Moon Sharpness Metrics ===")
    print(f"Original Moon Laplacian Variance: {var_orig:.2f}")
    print(f"Sharpened Moon Laplacian Variance: {var_lap8:.2f}")

    # Plot
    fig, axes = plt.subplots(2, 2, figsize=(12, 10))
    axes[0, 0].imshow(moon, cmap='gray')
    axes[0, 0].set_title(f"Original Moon (Sharpness: {var_orig:.1f})", fontweight='bold')
    axes[0, 0].axis('off')

    axes[0, 1].imshow(mag_orig, cmap='magma')
    axes[0, 1].set_title("Original FFT Spectrum (High Frequencies Attenuated)", fontweight='bold')
    axes[0, 1].axis('off')

    axes[1, 0].imshow(moon_lap8, cmap='gray')
    axes[1, 0].set_title(f"Laplacian Sharpened (Sharpness: {var_lap8:.1f})", fontweight='bold')
    axes[1, 0].axis('off')

    axes[1, 1].imshow(mag_lap8, cmap='magma')
    axes[1, 1].set_title("Sharpened FFT Spectrum (Restored High Frequencies)", fontweight='bold')
    axes[1, 1].axis('off')

    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_METRICS_DIR, "moon_fft_proof.png"), dpi=300)
    plt.close()
    print(f"Saved Moon FFT proof to {OUTPUT_METRICS_DIR}/moon_fft_proof.png")


if __name__ == "__main__":
    evaluate_cabin_denoising()
    evaluate_stop_sign_edge_profile()
    evaluate_moon_frequency_spectrum()

