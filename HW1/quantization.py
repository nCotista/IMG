import cv2
import matplotlib.pyplot as plt
import numpy as np


def reduce_bits(gray_img, target_bits):
    """ลดระดับบิตของภาพ Grayscale จาก 8-bit เป็น target_bits โดยไม่ใช้ Built-in"""
    num_levels = 2**target_bits
    step = 256 / num_levels

    h, w = gray_img.shape
    quantized_img = np.zeros((h, w), dtype=np.uint8)

    for i in range(h):
        for j in range(w):
            level = int(gray_img[i, j] // step)
            quantized_img[i, j] = int(level * (255 / (num_levels - 1)))

    return quantized_img


filenames = [
    "flowers_6a74996980592.jpg",
    "cartoon_6a7499925e31c.jpg",
    "kittens_6a74997ef392f.jpg",
    "cherry_tree_6a7499ad866db.jpg",
]

for idx, name in enumerate(filenames):
    print(f"[{idx}] {name}")

img_idx = int(input("เลือก index ของภาพที่ต้องการ: "))
img_path = filenames[img_idx]

color_img = cv2.imread(img_path)
if color_img is None:
    print(f"[ERROR] ไม่สามารถโหลดภาพได้: {img_path}")
else:
    gray = cv2.cvtColor(color_img, cv2.COLOR_BGR2GRAY)

    img_1bit = reduce_bits(gray, 1)
    img_3bit = reduce_bits(gray, 3)
    img_6bit = reduce_bits(gray, 6)

    images = [
        ("Original 8-bit", gray),
        ("1-bit", img_1bit),
        ("3-bit", img_3bit),
        ("6-bit", img_6bit),
    ]

    fig, axes = plt.subplots(1, 4, figsize=(18, 6))
    for ax, (title, img) in zip(axes, images):
        im = ax.imshow(img, cmap="gray", vmin=0, vmax=255)
        ax.set_title(f"{title}\n{img.shape[0]}x{img.shape[1]}")
        ax.axis("off")
        plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    fig.suptitle(img_path, fontsize=14)
    plt.tight_layout()
    plt.show()