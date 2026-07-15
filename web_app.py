import io
import os
import socket
import uuid
import zipfile

from flask import Flask, render_template, request, send_file, send_from_directory
from PIL import Image, ImageOps, ImageStat

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_FILE = os.path.join(BASE_DIR, "logo.png")
LOGO_WIDTH_RATIO = 0.70
MAX_FILE_SIZE = int(os.environ.get("MAX_FILE_SIZE", 1 * 1024 * 1024))
MAX_UPLOAD_SIZE = int(os.environ.get("MAX_UPLOAD_SIZE", 25 * 1024 * 1024))
TEMP_DIR = os.path.join(BASE_DIR, "temp")
PORT = int(os.environ.get("PORT", 5051))

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_SIZE


def calc_brightness_region(img, x, y, w, h):
    region = img.convert("RGB").crop((x, y, x + w, y + h))
    stat = ImageStat.Stat(region)
    r, g, b = stat.mean
    return 0.299 * r + 0.587 * g + 0.114 * b


def apply_logo(base_img, logo, opacity):
    logo_w = int(min(base_img.width, base_img.height) * LOGO_WIDTH_RATIO)
    logo_h = int(logo.height * logo_w / logo.width)
    logo_resized = logo.resize((logo_w, logo_h), Image.LANCZOS)

    x = (base_img.width - logo_w) // 2
    y = (base_img.height - logo_h) // 2
    brightness = calc_brightness_region(base_img, x, y, logo_w, logo_h)

    opacity = max(0.05, min(0.90, opacity))
    r, g, b, a = logo_resized.split()
    a = a.point(lambda v: int(v * opacity))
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

    scale = 0.9
    while os.path.getsize(path) > MAX_FILE_SIZE and scale > 0.3:
        w = int(img.width * scale)
        h = int(img.height * scale)
        img.resize((w, h), Image.LANCZOS).save(path, "JPEG", quality=20, optimize=True)
        scale -= 0.1
    return 20


def clean_filename(fname):
    if os.path.basename(fname) != fname:
        return None
    if not fname.lower().endswith(".jpg"):
        return None
    return fname


@app.route("/")
def index():
    return render_template("index.html", opacity=35)


@app.route("/process", methods=["POST"])
def process():
    files = request.files.getlist("images")
    if not files or not files[0].filename:
        return render_template("index.html", error="ไม่ได้เลือกรูป", opacity=35)
    if not os.path.exists(LOGO_FILE):
        return render_template("index.html", error="ไม่พบไฟล์ logo.png", opacity=35)

    try:
        opacity_percent = int(request.form.get("opacity", 35))
    except ValueError:
        opacity_percent = 35
    opacity_percent = max(5, min(90, opacity_percent))
    opacity = opacity_percent / 100

    logo = Image.open(LOGO_FILE).convert("RGBA")
    os.makedirs(TEMP_DIR, exist_ok=True)

    results = []
    for f in files:
        try:
            img = ImageOps.exif_transpose(Image.open(f))
            result, brightness, applied_opacity = apply_logo(img, logo, opacity)
            fname = uuid.uuid4().hex + ".jpg"
            out_path = os.path.join(TEMP_DIR, fname)
            quality = save_compressed(result, out_path)
            size_kb = os.path.getsize(out_path) // 1024
            results.append(
                {
                    "original": f.filename,
                    "file": fname,
                    "brightness": round(brightness),
                    "opacity": f"{applied_opacity:.0%}",
                    "quality": quality,
                    "size_kb": size_kb,
                }
            )
        except Exception as e:
            results.append({"original": f.filename, "error": str(e)})

    return render_template("results.html", results=results)


@app.route("/view/<fname>")
def view(fname):
    fname = clean_filename(fname)
    if not fname:
        return "not found", 404

    path = os.path.join(TEMP_DIR, fname)
    if not os.path.exists(path):
        return "not found", 404
    return send_from_directory(TEMP_DIR, fname, mimetype="image/jpeg")


@app.route("/download_all", methods=["POST"])
def download_all():
    fnames = request.form.getlist("files")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for fname in fnames:
            fname = clean_filename(fname)
            if not fname:
                continue
            path = os.path.join(TEMP_DIR, fname)
            if os.path.exists(path):
                zf.write(path, fname)
    buf.seek(0)
    return send_file(
        buf,
        mimetype="application/zip",
        as_attachment=True,
        download_name="watermarked.zip",
    )


def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


if __name__ == "__main__":
    local_ip = get_local_ip()
    print(f"PC:     http://localhost:{PORT}")
    print(f"Mobile: http://{local_ip}:{PORT}")
    app.run(host="0.0.0.0", port=PORT, debug=False)
