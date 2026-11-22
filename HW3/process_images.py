import os
import cv2
import numpy as np
import matplotlib.pyplot as plt

# Create output directories
OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(os.path.join(OUTPUT_DIR, "part1_noise"), exist_ok=True)
os.makedirs(os.path.join(OUTPUT_DIR, "part2_blur"), exist_ok=True)

# Image paths
CABIN1_PATH = "noisy_cabin1_1_6abb759fe41b9.jpg"
CABIN2_PATH = "noisy_cabin1_2_6abb75b21c382.jpg"
STOP_SIGN_PATH = "blury_stop_sign_6abb75c59064c.jpg"
MOON_PATH = "blurry_moon_6abb75d5b98bd.jpeg"


def process_noisy_cabin1():
    """
    Process Cabin 1 (Salt-and-Pepper Noise)
    Demonstrate that Median Filter is the optimal choice.
    """
    print("Processing Cabin 1 (Salt & Pepper noise)...")
    img = cv2.imread(CABIN1_PATH, cv2.IMREAD_GRAYSCALE)
    if img is None:
        print(f"Error loading {CABIN1_PATH}")
        return

    # 1. Mean Filters
    mean_3 = cv2.blur(img, (3, 3))
    mean_5 = cv2.blur(img, (5, 5))

    # 2. Gaussian Filters
    gauss_3 = cv2.GaussianBlur(img, (3, 3), 0)
    gauss_5 = cv2.GaussianBlur(img, (5, 5), 0)

    # 3. Median Filters
    med_3 = cv2.medianBlur(img, 3)
    med_5 = cv2.medianBlur(img, 5)
    med_7 = cv2.medianBlur(img, 7)

    # 4. Bilateral Filter
    bilateral = cv2.bilateralFilter(img, 5, 75, 75)

    # Save individual best results
    cv2.imwrite(os.path.join(OUTPUT_DIR, "part1_noise", "cabin1_median_3x3.png"), med_3)
    cv2.imwrite(os.path.join(OUTPUT_DIR, "part1_noise", "cabin1_median_5x5.png"), med_5)

    # Plot comparison figure
    fig, axes = plt.subplots(2, 4, figsize=(18, 9))
    images = [
        (img, "Original (Salt & Pepper Noise)"),
        (mean_3, "Mean Filter (3x3)"),
        (mean_5, "Mean Filter (5x5)"),
        (gauss_3, "Gaussian Filter (3x3)"),
        (gauss_5, "Gaussian Filter (5x5)"),
        (bilateral, "Bilateral Filter (5x5)"),
        (med_3, "Median Filter (3x3) - BEST"),
        (med_5, "Median Filter (5x5) - Over-smoothed"),
    ]

    for ax, (im, title) in zip(axes.ravel(), images):
        ax.imshow(im, cmap='gray')
        ax.set_title(title, fontsize=12, fontweight='bold' if 'BEST' in title else 'normal')
        ax.axis('off')

    plt.tight_layout()
    comparison_path = os.path.join(OUTPUT_DIR, "part1_noise", "cabin1_comparison.png")
    plt.savefig(comparison_path, dpi=300)
    plt.close()
    print(f"Saved Cabin 1 comparison to {comparison_path}")


def process_noisy_cabin2():
    """
    Process Cabin 2 (Gaussian Noise)
    Demonstrate Gaussian, Mean, and Bilateral Filters.
    """
    print("Processing Cabin 2 (Gaussian Noise)...")
    img = cv2.imread(CABIN2_PATH, cv2.IMREAD_GRAYSCALE)
    if img is None:
        print(f"Error loading {CABIN2_PATH}")
        return

    # 1. Mean Filters
    mean_3 = cv2.blur(img, (3, 3))
    mean_5 = cv2.blur(img, (5, 5))

    # 2. Gaussian Filters
    gauss_3 = cv2.GaussianBlur(img, (3, 3), 1.0)
    gauss_5 = cv2.GaussianBlur(img, (5, 5), 1.5)

    # 3. Median Filters
    med_3 = cv2.medianBlur(img, 3)
    med_5 = cv2.medianBlur(img, 5)

    # 4. Bilateral Filters (Edge preserving)
    bilateral_1 = cv2.bilateralFilter(img, 5, 50, 50)
    bilateral_2 = cv2.bilateralFilter(img, 9, 75, 75)

    # Save individual best results
    cv2.imwrite(os.path.join(OUTPUT_DIR, "part1_noise", "cabin2_gauss_3x3.png"), gauss_3)
    cv2.imwrite(os.path.join(OUTPUT_DIR, "part1_noise", "cabin2_bilateral_5x5.png"), bilateral_1)

    # Plot comparison figure
    fig, axes = plt.subplots(2, 4, figsize=(18, 9))
    images = [
        (img, "Original (Gaussian Noise)"),
        (mean_3, "Mean Filter (3x3)"),
        (mean_5, "Mean Filter (5x5)"),
        (gauss_3, "Gaussian Filter (3x3, sigma=1) - BEST"),
        (gauss_5, "Gaussian Filter (5x5, sigma=1.5)"),
        (med_3, "Median Filter (3x3)"),
        (bilateral_1, "Bilateral Filter (d=5) - BEST Edge Preserving"),
        (bilateral_2, "Bilateral Filter (d=9)"),
    ]

    for ax, (im, title) in zip(axes.ravel(), images):
        ax.imshow(im, cmap='gray')
        ax.set_title(title, fontsize=12, fontweight='bold' if 'BEST' in title else 'normal')
        ax.axis('off')

    plt.tight_layout()
    comparison_path = os.path.join(OUTPUT_DIR, "part1_noise", "cabin2_comparison.png")
    plt.savefig(comparison_path, dpi=300)
    plt.close()
    print(f"Saved Cabin 2 comparison to {comparison_path}")


def unsharp_mask(image, kernel_size=(5, 5), sigma=1.0, amount=1.5, threshold=0):
    """
    Unsharp masking: enhanced = image + amount * (image - blurred)
    """
    blurred = cv2.GaussianBlur(image, kernel_size, sigma)
    mask = cv2.subtract(image, blurred)
    sharpened = cv2.addWeighted(image, 1.0, mask, amount, 0)
    return sharpened, mask, blurred


def process_blurry_stop_sign():
    """
    Process Blurry Stop Sign (RGB image)
    """
    print("Processing Blurry Stop Sign...")
    img = cv2.imread(STOP_SIGN_PATH)
    if img is None:
        print(f"Error loading {STOP_SIGN_PATH}")
        return
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

    # 1. 2D Laplacian Sharpening Kernels
    # 4-neighbor kernel
    kernel_lap_4 = np.array([[0, -1, 0],
                             [-1, 5, -1],
                             [0, -1, 0]], dtype=np.float32)
    lap_4 = cv2.filter2D(img_rgb, -1, kernel_lap_4)

    # 8-neighbor kernel (stronger)
    kernel_lap_8 = np.array([[-1, -1, -1],
                             [-1,  9, -1],
                             [-1, -1, -1]], dtype=np.float32)
    lap_8 = cv2.filter2D(img_rgb, -1, kernel_lap_8)

    # 2. Unsharp Masking
    # Converting to YCrCb or LAB to sharpen luminance without color artifacts, or direct RGB
    # Method A: Direct RGB unsharp masking
    sharp_unsharp_1, mask1, _ = unsharp_mask(img_rgb, kernel_size=(5, 5), sigma=1.5, amount=1.5)
    sharp_unsharp_2, mask2, _ = unsharp_mask(img_rgb, kernel_size=(7, 7), sigma=2.0, amount=2.5)

    # Method B: Sharpen Luminance in LAB color space
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    l_sharp, _, _ = unsharp_mask(l, kernel_size=(5, 5), sigma=1.5, amount=2.0)
    lab_sharp = cv2.merge([l_sharp, a, b])
    sharp_lab = cv2.cvtColor(cv2.cvtColor(lab_sharp, cv2.COLOR_LAB2BGR), cv2.COLOR_BGR2RGB)

    # Save best results
    cv2.imwrite(os.path.join(OUTPUT_DIR, "part2_blur", "stop_sign_laplacian8.png"), cv2.cvtColor(lap_8, cv2.COLOR_RGB2BGR))
    cv2.imwrite(os.path.join(OUTPUT_DIR, "part2_blur", "stop_sign_unsharp_mask.png"), cv2.cvtColor(sharp_unsharp_2, cv2.COLOR_RGB2BGR))
    cv2.imwrite(os.path.join(OUTPUT_DIR, "part2_blur", "stop_sign_lab_unsharp.png"), cv2.cvtColor(sharp_lab, cv2.COLOR_RGB2BGR))

    # Plot comparison
    fig, axes = plt.subplots(2, 3, figsize=(15, 10))
    images = [
        (img_rgb, "Original Blurry Stop Sign"),
        (lap_4, "Laplacian 4-neighbor (3x3)"),
        (lap_8, "Laplacian 8-neighbor (3x3)"),
        (sharp_unsharp_1, "Unsharp Mask (5x5, k=1.5)"),
        (sharp_unsharp_2, "Unsharp Mask (7x7, k=2.5) - High Boost"),
        (sharp_lab, "LAB Luminance Unsharp Mask (5x5, k=2.0) - BEST"),
    ]

    for ax, (im, title) in zip(axes.ravel(), images):
        ax.imshow(im)
        ax.set_title(title, fontsize=12, fontweight='bold' if 'BEST' in title else 'normal')
        ax.axis('off')

    plt.tight_layout()
    comparison_path = os.path.join(OUTPUT_DIR, "part2_blur", "stop_sign_comparison.png")
    plt.savefig(comparison_path, dpi=300)
    plt.close()
    print(f"Saved Stop Sign comparison to {comparison_path}")


def process_blurry_moon():
    """
    Process Blurry Moon (Classic Gonzalez & Woods Laplacian Enhancement)
    """
    print("Processing Blurry Moon...")
    img = cv2.imread(MOON_PATH)
    if img is None:
        print(f"Error loading {MOON_PATH}")
        return
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # 1. Gonzalez & Woods textbook Laplacian filter on grayscale
    # Kernel with negative center: [[0, 1, 0], [1, -4, 1], [0, 1, 0]] -> subtract from original
    # Kernel with positive center: [[0, -1, 0], [-1, 4, -1], [0, -1, 0]] -> add to original
    # Combined filter: [[0, -1, 0], [-1, 5, -1], [0, -1, 0]]
    lap_kernel_4 = np.array([[0, -1, 0],
                             [-1, 5, -1],
                             [0, -1, 0]], dtype=np.float32)
    moon_lap4 = cv2.filter2D(gray, -1, lap_kernel_4)

    # 8-neighbor Laplacian combined: [[-1, -1, -1], [-1, 9, -1], [-1, -1, -1]]
    lap_kernel_8 = np.array([[-1, -1, -1],
                             [-1,  9, -1],
                             [-1, -1, -1]], dtype=np.float32)
    moon_lap8 = cv2.filter2D(gray, -1, lap_kernel_8)

    # Raw Laplacian for visualization
    raw_lap = cv2.Laplacian(gray, cv2.CV_64F, ksize=3)
    raw_lap_display = cv2.convertScaleAbs(raw_lap)

    # Unsharp Masking
    moon_unsharp, _, _ = unsharp_mask(gray, kernel_size=(5, 5), sigma=1.5, amount=2.0)
    moon_unsharp_color, _, _ = unsharp_mask(img_rgb, kernel_size=(5, 5), sigma=1.5, amount=2.0)

    # Save results
    cv2.imwrite(os.path.join(OUTPUT_DIR, "part2_blur", "moon_laplacian_4.png"), moon_lap4)
    cv2.imwrite(os.path.join(OUTPUT_DIR, "part2_blur", "moon_laplacian_8.png"), moon_lap8)
    cv2.imwrite(os.path.join(OUTPUT_DIR, "part2_blur", "moon_unsharp.png"), moon_unsharp)
    cv2.imwrite(os.path.join(OUTPUT_DIR, "part2_blur", "moon_unsharp_color.png"), cv2.cvtColor(moon_unsharp_color, cv2.COLOR_RGB2BGR))

    # Plot comparison
    fig, axes = plt.subplots(2, 3, figsize=(15, 10))
    images = [
        (gray, "Original Blurry Moon (Grayscale)", 'gray'),
        (raw_lap_display, "Laplacian Edge Map (ksize=3)", 'gray'),
        (moon_lap4, "Laplacian 4-neighbor (3x3)", 'gray'),
        (moon_lap8, "Laplacian 8-neighbor (3x3) - Crisp Details", 'gray'),
        (moon_unsharp, "Unsharp Masking (5x5, k=2.0)", 'gray'),
        (moon_unsharp_color, "Color Unsharp Masking (RGB)", None),
    ]

    for ax, (im, title, cmap) in zip(axes.ravel(), images):
        if cmap:
            ax.imshow(im, cmap=cmap)
        else:
            ax.imshow(im)
        ax.set_title(title, fontsize=12, fontweight='bold' if 'Crisp' in title else 'normal')
        ax.axis('off')

    plt.tight_layout()
    comparison_path = os.path.join(OUTPUT_DIR, "part2_blur", "moon_comparison.png")
    plt.savefig(comparison_path, dpi=300)
    plt.close()
    print(f"Saved Moon comparison to {comparison_path}")


def main():
    print("=== Starting Image Enhancement Pipeline ===")
    process_noisy_cabin1()
    process_noisy_cabin2()
    process_blurry_stop_sign()
    process_blurry_moon()
    print("=== All processing complete! Results saved in output/ ===")


if __name__ == "__main__":
    main()

