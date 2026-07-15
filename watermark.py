import os
from PIL import Image, ImageStat, ImageOps

INPUT_DIR = "input"
OUTPUT_DIR = "output"
LOGO_FILE = "logo.png"
LOGO_WIDTH_RATIO = 0.70
MAX_FILE_SIZE = 1 * 1024 * 1024  # 1MB


def calc_brightness_region(img, x, y, w, h):
    region = img.convert("RGB").crop((x, y, x + w, y + h))
    stat = ImageStat.Stat(region)
    r, g, b = stat.mean
    return 0.299 * r + 0.587 * g + 0.114 * b


def apply_logo(base_img, logo):
    logo_w = int(min(base_img.width, base_img.height) * LOGO_WIDTH_RATIO)
    logo_h = int(logo.height * logo_w / logo.width)
    logo_resized = logo.resize((logo_w, logo_h), Image.LANCZOS)

    x = (base_img.width - logo_w) // 2
    y = (base_img.height - logo_h) // 2

    # คำนวณ brightness เฉพาะบริเวณที่จะวางโลโก้
    brightness = calc_brightness_region(base_img, x, y, logo_w, logo_h)

    # opacity: สว่าง → ต่ำ (0.3), มืด → สูง (0.7)
    # โลโก้ขาว: พื้นสว่าง → opacity สูง, พื้นมืด → opacity ต่ำ
    opacity = 0.10 + (brightness / 255) * 0.35
    opacity = max(0.10, min(0.50, opacity))

    r, g, b, a = logo_resized.split()
    a = a.point(lambda x: int(x * opacity))
    logo_resized = Image.merge("RGBA", (r, g, b, a))

    base_rgba = base_img.convert("RGBA")
    base_rgba.paste(logo_resized, (x, y), logo_resized)

    return base_rgba.convert("RGB"), brightness, opacity


def save_compressed(img, path):
    quality = 92
    while quality >= 20:
        img.save(path, "JPEG", quality=quality, optimize=True)
        if os.path.getsize(path) <= MAX_FILE_SIZE:
            return quality
        quality -= 5
    # ถ้า quality ต่ำสุดแล้วยังเกิน resize ลง
    scale = 0.9
    while os.path.getsize(path) > MAX_FILE_SIZE and scale > 0.3:
        w = int(img.width * scale)
        h = int(img.height * scale)
        img_resized = img.resize((w, h), Image.LANCZOS)
        img_resized.save(path, "JPEG", quality=20, optimize=True)
        scale -= 0.1
    return 20


def main():
    if not os.path.exists(LOGO_FILE):
        print(f"logo not found: {LOGO_FILE}")
        return

    logo = Image.open(LOGO_FILE).convert("RGBA")
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    supported = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
    files = [f for f in os.listdir(INPUT_DIR)
             if os.path.splitext(f)[1].lower() in supported]

    if not files:
        print("no images found in input/")
        return

    for fname in files:
        in_path = os.path.join(INPUT_DIR, fname)
        out_name = os.path.splitext(fname)[0] + ".jpg"
        out_path = os.path.join(OUTPUT_DIR, out_name)

        try:
            img = ImageOps.exif_transpose(Image.open(in_path))
            result, brightness, opacity = apply_logo(img, logo)
            quality = save_compressed(result, out_path)
            size_kb = os.path.getsize(out_path) / 1024
            print(f"OK  {fname} -> {out_name} | brightness={brightness:.0f} | opacity={opacity:.0%} | q={quality} | {size_kb:.0f}KB")
        except Exception as e:
            print(f"ERR {fname}: {e}")

    print("\ndone")


if __name__ == "__main__":
    main()
