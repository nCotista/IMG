import cv2
import matplotlib.pyplot as plt
import numpy as np


def zoom_image_replication(gray_img, scale=2):
    """ขยายขนาดภาพด้วย Replication (scale=2 ทำให้พื้นที่ได้ 4 เท่า)"""
    h, w = gray_img.shape
    new_h, new_w = h * scale, w * scale

    zoomed_img = np.zeros((new_h, new_w), dtype=np.uint8)

    for i in range(new_h):
        for j in range(new_w):
            zoomed_img[i, j] = gray_img[i // scale, j // scale]

    return zoomed_img


def shrink_image_replication(gray_img, scale=2):
    """ย่อขนาดภาพให้เหลือ 1/4 ด้วยการ Replication (เฉลี่ยบล็อก)"""
    h, w = gray_img.shape
    new_h, new_w = h // scale, w // scale

    shrunk_img = np.zeros((new_h, new_w), dtype=np.uint8)

    for i in range(new_h):
        for j in range(new_w):
            block = gray_img[i * scale : (i + 1) * scale,
                             j * scale : (j + 1) * scale]
            shrunk_img[i, j] = int(np.mean(block))

    return shrunk_img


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

    zoomed = zoom_image_replication(gray, scale=2)
    shrunk = shrink_image_replication(gray, scale=2)

    print(f"Original: {gray.shape}, Zoomed: {zoomed.shape}, Shrunk: {shrunk.shape}")

    images = [
        ("Original (Grayscale)", gray),
        ("Zoomed x2 (4x area)", zoomed),
        ("Shrunk /2 (1/4 area)", shrunk),
    ]

    fig, axes = plt.subplots(1, 3, figsize=(15, 6))
    for ax, (title, img) in zip(axes, images):
        h, w = img.shape
        im = ax.imshow(img, cmap="gray", vmin=0, vmax=255)
        ax.set_title(f"{title}\n{h}x{w} px")
        ax.set_xlabel("width (px)")
        ax.set_ylabel("height (px)")

        bar_w = w // 4
        x0 = int(w * 0.05)
        y0 = int(h * 0.93)
        ax.plot([x0, x0 + bar_w], [y0, y0], color="red", lw=3)
        ax.plot([x0, x0], [y0 - 6, y0 + 6], color="red", lw=2)
        ax.plot([x0 + bar_w, x0 + bar_w], [y0 - 6, y0 + 6], color="red", lw=2)
        ax.text(x0 + bar_w // 2, y0 + int(h * 0.02), f"{bar_w} px",
                color="red", ha="center", va="top", fontsize=10)

    fig.suptitle(img_path, fontsize=14)
    plt.tight_layout()
    plt.show()