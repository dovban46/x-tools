"""Generate avatar and banner for @QuietSignalDail. Run: python tools/make_brand.py"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "assets"
OUT.mkdir(exist_ok=True)
BG, FLAT, ACCENT, TEXT, MUTED = "#0B0F14", "#2B3541", "#3DDCCB", "#F2F5F7", "#8FA0AF"
S = 4  # supersampling


def pulse(x0, x1, y, cx, h):
    """flat line with one clear spike: the 'quiet signal'."""
    w = (x1 - x0)
    return [(x0, y), (cx - 0.12 * w, y), (cx - 0.06 * w, y + 0.12 * h), (cx, y - h),
            (cx + 0.06 * w, y + 0.28 * h), (cx + 0.12 * w, y), (x1, y)]


def line(d, pts, color, width):
    pts = [(x * S, y * S) for x, y in pts]
    d.line(pts, fill=color, width=width * S, joint="curve")
    r = width * S / 2
    for x, y in (pts[0], pts[-1]):
        d.ellipse((x - r, y - r, x + r, y + r), fill=color)


def finish(img, size, name):
    img.resize(size, Image.LANCZOS).convert("RGB").save(OUT / name, optimize=True)


def avatar():
    n = 400
    img = Image.new("RGB", (n * S, n * S), BG)
    d = ImageDraw.Draw(img)
    pts = [(55, 215), (130, 215), (165, 240), (200, 90), (240, 262), (270, 215), (345, 215)]
    line(d, pts[:3], FLAT, 14)
    line(d, pts[2:5], ACCENT, 14)
    line(d, pts[4:], FLAT, 14)
    finish(img, (n, n), "avatar.png")


def banner():
    w, h = 1500, 500
    img = Image.new("RGB", (w * S, h * S), BG)
    d = ImageDraw.Draw(img)
    pts = pulse(0, w, 300, 1230, 140)
    line(d, pts[:3], FLAT, 8)
    line(d, pts[2:5], ACCENT, 8)
    line(d, pts[4:], FLAT, 8)
    big = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 70 * S)
    small = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 34 * S)
    d.text((300 * S, 110 * S), "QuietSignal", font=big, fill=TEXT)
    d.text((304 * S, 200 * S), "Practical AI workflows. Real costs. No hype.", font=small, fill=MUTED)
    finish(img, (w, h), "banner.png")


if __name__ == "__main__":
    avatar()
    banner()
    print("ok", OUT)
