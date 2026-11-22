import cv2
import matplotlib.pyplot as plt
import numpy as np


# ==========================================
# ข้อ 1: Zooming & Shrinking Functions
# ==========================================
def zoom_image_replication(gray_img, scale=2):
    """ขยายขนาดภาพ (scale=2 ทำให้ได้พื้นที่ 4 เท่า)"""
    h, w = gray_img.shape
    new_h, new_w = h * scale, w * scale

    # สร้าง Array ว่างขนาดใหม่
    zoomed_img = np.zeros((new_h, new_w), dtype=np.uint8)

    # วนลูปคัดลอกพิกเซล (Replication)
    for i in range(new_h):
        for j in range(new_w):
            zoomed_img[i, j] = gray_img[i // scale, j // scale]

    return zoomed_img


def shrink_image_subsampling(gray_img, scale=2):
    """ย่อขนาดภาพ (scale=2 ทำให้พื้นที่ลดลงเหลือ 1/4)"""
    h, w = gray_img.shape
    new_h, new_w = h // scale, w // scale

    # สร้าง Array ว่างขนาดใหม่
    shrunk_img = np.zeros((new_h, new_w), dtype=np.uint8)

    # ดึงเฉพาะพิกเซลที่ตำแหน่งกระโดดข้าม
    for i in range(new_h):
        for j in range(new_w):
            shrunk_img[i, j] = gray_img[i * scale, j * scale]

    return shrunk_img


# ==========================================
# ข้อ 2: Gray-level Quantization Function
# ==========================================
def reduce_bits(gray_img, target_bits):
    """ลดระดับบิตของภาพ Grayscale โดยไม่ใช้ Built-in Quantization"""
    num_levels = 2**target_bits
    step = 256 / num_levels

    h, w = gray_img.shape
    quantized_img = np.zeros((h, w), dtype=np.uint8)

    for i in range(h):
        for j in range(w):
            # หา index ระดับสี
            level = int(gray_img[i, j] // step)
            # ขยายสเกลกลับไป 0-255 เพื่อให้แสดงผลความสว่างได้ถูกต้อง
            quantized_img[i, j] = int(level * (255 / (num_levels - 1)))

    return quantized_img


# ==========================================
# ตัวอย่างการทดสอบกับไฟล์ภาพ
# ==========================================
filenames = [
    "flowers_6a74996980592.jpg",
    "cartoon_6a7499925e31c.jpg",
    "kittens_6a74997ef392f.jpg",
    "cherry_tree_6a7499ad866db.jpg",
]

# ทดสอบรันภาพแรกเป็นตัวอย่าง
img_path = filenames[0]
color_img = cv2.imread(img_path)

if color_img is None:
    print(f"[ERROR] ไม่สามารถโหลดภาพได้: {img_path}")
else:
    # 1. แปลงเป็น Grayscale ด้วย Built-in ตามที่โจทย์อนุญาต
    gray = cv2.cvtColor(color_img, cv2.COLOR_BGR2GRAY)

    # 2. รันข้อ 1
    zoomed = zoom_image_replication(gray, scale=2)
    shrunk = shrink_image_subsampling(gray, scale=2)

    # 3. รันข้อ 2
    img_1bit = reduce_bits(gray, 1)
    img_3bit = reduce_bits(gray, 3)
    img_6bit = reduce_bits(gray, 6)

    print(f"Original shape: {gray.shape}")
    print(f"Zoomed shape:   {zoomed.shape}")
    print(f"Shrunk shape:   {shrunk.shape}")

    # ==========================================
    # แสดงผลเปรียบเทียบภาพ Original vs ผลลัพธ์
    # ==========================================
    images = [
        ("Original (Grayscale)", gray),
        ("Zoomed x2", zoomed),
        ("Shrunk /2", shrunk),
        ("Quantize 1-bit", img_1bit),
        ("Quantize 3-bit", img_3bit),
        ("Quantize 6-bit", img_6bit),
    ]

    fig, axes = plt.subplots(2, 3, figsize=(15, 10))
    for ax, (title, img) in zip(axes.flat, images):
        ax.imshow(img, cmap="gray", vmin=0, vmax=255)
        ax.set_title(title)
        ax.axis("off")

    plt.tight_layout()
    plt.show()