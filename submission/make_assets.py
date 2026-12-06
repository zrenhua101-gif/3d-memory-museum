# -*- coding: utf-8 -*-
"""Prepare compressed JPEGs and the teaser image for the submission package."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

BASE = Path(r"D:\新建文件夹 (5)\3D记忆馆")
OUT = BASE / "submission" / "assets"
OUT.mkdir(parents=True, exist_ok=True)
SHOTS = BASE / "screenshots"

FONT = r"C:\Windows\Fonts\malgun.ttf"
FONT_B = r"C:\Windows\Fonts\malgunbd.ttf"
FONT_L = r"C:\Windows\Fonts\malgunsl.ttf"


def load_shot(name: str) -> Image.Image:
    return Image.open(SHOTS / name).convert("RGB")


def save_jpg(img: Image.Image, name: str, quality: int = 88) -> Path:
    p = OUT / name
    img.save(p, "JPEG", quality=quality, optimize=True, progressive=True)
    return p


def grade(img: Image.Image) -> Image.Image:
    img = ImageEnhance.Contrast(img).enhance(1.035)
    img = ImageEnhance.Color(img).enhance(1.04)
    img = ImageEnhance.Brightness(img).enhance(0.985)
    return img


def fit_cover(img: Image.Image, size) -> Image.Image:
    w, h = size
    scale = max(w / img.width, h / img.height)
    nw, nh = int(img.width * scale + 0.5), int(img.height * scale + 0.5)
    img = img.resize((nw, nh), Image.LANCZOS)
    left = (nw - w) // 2
    top = (nh - h) // 2
    return img.crop((left, top, left + w, top + h))


def vertical_gradient(size, top_rgba, bottom_rgba):
    w, h = size
    g = Image.new("RGBA", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        g.putpixel((0, y), tuple(int(top_rgba[i] * (1 - t) + bottom_rgba[i] * t) for i in range(4)))
    return g.resize((w, h))


def horizontal_gradient(size, left_rgba, right_rgba):
    w, h = size
    g = Image.new("RGBA", (w, 1))
    for x in range(w):
        t = x / max(1, w - 1)
        g.putpixel((x, 0), tuple(int(left_rgba[i] * (1 - t) + right_rgba[i] * t) for i in range(4)))
    return g.resize((w, h))


def text(draw, xy, s, font, fill, anchor="la", spacing=0):
    draw.multiline_text(xy, s, font=font, fill=fill, anchor=anchor, spacing=spacing)


def make_teaser():
    W, H = 1920, 1080
    base = fit_cover(load_shot("01_hall_overview.png"), (W, H))
    base = grade(base)
    base = base.filter(ImageFilter.GaussianBlur(0.4))

    img = base.convert("RGBA")

    # Darken the left half for the title, and the bottom for credits.
    left = horizontal_gradient((W, H), (8, 10, 14, 232), (8, 10, 14, 0))
    img = Image.alpha_composite(img, left)
    bottom = vertical_gradient((W, H), (8, 10, 14, 0), (8, 10, 14, 210))
    img = Image.alpha_composite(img, bottom)

    # Subtle warm light leak from the upper-right.
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((W - 720, -260, W + 240, 520), fill=(196, 158, 92, 26))
    glow = glow.filter(ImageFilter.GaussianBlur(150))
    img = Image.alpha_composite(img, glow)

    d = ImageDraw.Draw(img)

    gold = (198, 166, 106, 255)
    ink = (244, 242, 236, 255)
    muted = (188, 190, 197, 255)

    # Left gold rule
    d.rectangle((118, 206, 123, 806), fill=gold)

    # Overline
    f_over = ImageFont.truetype(FONT_B, 25)
    text(d, (158, 204), "CAPSTONE PROJECT  ·  2026", f_over, gold)

    # Title
    f_title = ImageFont.truetype(FONT_B, 112)
    text(d, (152, 266), "기억을 걷다", f_title, ink)

    f_sub = ImageFont.truetype(FONT_B, 48)
    text(d, (156, 418), "3D 기억 박물관", f_sub, (222, 205, 172, 255))

    f_desc = ImageFont.truetype(FONT_L, 28)
    text(d, (158, 504), "6개의 전시품, 한 번의 클릭,\n그리고 다시 돌아오는 시선", f_desc, muted, spacing=12)

    # Feature chips
    f_chip = ImageFont.truetype(FONT_B, 21)
    chips = ["6 EXHIBITS", "FOCUS MODE", "FIRST-PERSON", "10 DEMO SHOTS"]
    x = 158
    y = 690
    for i, c in enumerate(chips):
        bb = d.textbbox((0, 0), c, font=f_chip)
        cw = bb[2] - bb[0]
        if i:
            d.line((x - 22, y + 4, x - 22, y + 26), fill=(198, 166, 106, 120), width=1)
            x += 0
        d.text((x, y), c, font=f_chip, fill=(214, 210, 200, 240))
        x += cw + 38

    # Bottom meta
    f_meta = ImageFont.truetype(FONT, 22)
    d.text((158, 946), "C++14  ·  Win32 API  ·  OpenGL 1.1  ·  Visual Studio 2022", font=f_meta,
           fill=(176, 179, 187, 220))
    d.text((158, 984), "museum.cpp 2,429 lines  ·  external libraries 0  ·  external assets 0", font=f_meta,
           fill=(140, 144, 153, 210))

    # Top right date
    f_date = ImageFont.truetype(FONT_B, 20)
    date = "2026. 12. 09"
    bb = d.textbbox((0, 0), date, font=f_date)
    d.text((W - 120 - (bb[2] - bb[0]), 74), date, font=f_date, fill=(206, 202, 192, 220))

    # Hairline frame
    d.rectangle((52, 52, W - 52, H - 52), outline=(198, 166, 106, 80), width=1)

    out = OUT / "teaser_1920x1080.png"
    img.convert("RGB").save(out, "PNG", optimize=True)
    img.convert("RGB").resize((1280, 720), Image.LANCZOS).save(
        OUT / "teaser_1280x720.jpg", "JPEG", quality=90, optimize=True, progressive=True)
    return out


def main():
    mapping = {
        "01_hall_overview.png": "01_hall.jpg",
        "02_side_aisle.png": "02_aisle.jpg",
        "03_clock_closeup.png": "03_clock.jpg",
        "04_diorama.png": "04_diorama.jpg",
        "06_camera_rotate_45.png": "06_rotation.jpg",
        "07_lighting_on.png": "07_lighting_on.jpg",
        "08_lighting_off.png": "08_lighting_off.jpg",
        "09_clock_selected.png": "09_clock_focus.jpg",
        "10_camera_selected.png": "10_camera_focus.jpg",
        "photo_03.png": "11_mouse.jpg",
        "photo_04.png": "12_mouse_focus.jpg",
    }
    for src, dst in mapping.items():
        img = fit_cover(load_shot(src), (1600, 900))
        save_jpg(grade(img), dst, 87)
    teaser = make_teaser()
    print("teaser", teaser)
    for p in sorted(OUT.glob("*")):
        print(p.name, p.stat().st_size)


if __name__ == "__main__":
    main()
