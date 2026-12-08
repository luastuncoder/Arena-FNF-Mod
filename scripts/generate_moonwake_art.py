#!/usr/bin/env python3
"""Generate MOONWAKE's placeholder art and Sparrow atlas using Pillow.

Run from any directory with Pillow installed:
    python3 scripts/generate_moonwake_art.py
The character atlas prefixes are read directly from characters/morrow.json.
"""
from __future__ import annotations

import json
import math
import random
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Iterable

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
OUT_CHAR = ROOT / "images" / "characters"
OUT_ICON = ROOT / "images" / "icons"
OUT_STAGE = ROOT / "images" / "stages" / "drowned-dial"
SCALE = 2
FRAME_W, FRAME_H = 320, 420
ATLAS_COLS = 4

INK = "#171D36"
INK_LIGHT = "#303653"
TEAL = "#4BCABE"
TEAL_DARK = "#287F82"
FOG = "#C9C7BE"
FOG_LIGHT = "#E6E0D2"
BRASS = "#E7A64A"
BRASS_LIGHT = "#FFE0A0"


def scaled_box(box: tuple[float, float, float, float]) -> tuple[int, int, int, int]:
    return tuple(round(v * SCALE) for v in box)  # type: ignore[return-value]


def draw_morrow(direction: str, miss: bool, frame: int) -> Image.Image:
    """Draw one antialiased, transparent character cel on a consistent baseline."""
    im = Image.new("RGBA", (FRAME_W * SCALE, FRAME_H * SCALE), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    lean = {"LEFT": -10, "RIGHT": 10, "UP": 0, "DOWN": 0}.get(direction, 0)
    bob = [-2, 0, 2, 0][frame % 4] if direction == "IDLE" and not miss else 0
    crouch = 17 if direction == "DOWN" and not miss else 0
    if miss:
        lean += 3 if direction == "LEFT" else (-3 if direction == "RIGHT" else 0)
        bob += 5
    hx = 160 + lean
    hy = 105 + bob + crouch - (7 if direction == "UP" and not miss else 0)

    def pt(x: float, y: float) -> tuple[int, int]:
        return round(x * SCALE), round(y * SCALE)

    def poly(points: Iterable[tuple[float, float]], fill: str, outline: str = INK, width: int = 4) -> None:
        pts = [pt(x, y) for x, y in points]
        d.polygon(pts, fill=fill)
        if outline:
            d.line(pts + [pts[0]], fill=outline, width=width * SCALE, joint="curve")

    def ellipse(box: tuple[float, float, float, float], fill: str, outline: str = INK, width: int = 3) -> None:
        d.ellipse(scaled_box(box), fill=fill, outline=outline or None, width=width * SCALE if outline else 1)

    def line(points: Iterable[tuple[float, float]], fill: str, width: int = 4) -> None:
        d.line([pt(x, y) for x, y in points], fill=fill, width=width * SCALE, joint="curve")

    def rounded(box: tuple[float, float, float, float], radius: int, fill: str,
                outline: str = INK, width: int = 3) -> None:
        d.rounded_rectangle(scaled_box(box), radius=radius * SCALE, fill=fill,
                            outline=outline or None, width=width * SCALE if outline else 1)

    # Grounding shadow and moth-wing rain cape.
    ellipse((91, 382 + crouch * 0.25, 230, 405 + crouch * 0.25), "#101524", "", 0)
    poly([(hx - 23, hy + 42), (hx - 93, 191 + crouch), (hx - 101, 336 + crouch),
          (hx - 55, 326 + crouch), (hx - 12, 218 + crouch)], "#2B666B", INK, 5)
    poly([(hx + 22, hy + 41), (hx + 91, 187 + crouch), (hx + 98, 330 + crouch),
          (hx + 55, 323 + crouch), (hx + 12, 215 + crouch)], "#31565F", INK, 5)
    for side in (-1, 1):
        line([(hx + side * 38, hy + 66), (hx + side * 72, 204 + crouch),
              (hx + side * 67, 295 + crouch)], "#70A6A0", 2)
        line([(hx + side * 44, hy + 83), (hx + side * 84, 245 + crouch)], "#A1B9A4", 2)

    # Boots and coat body.
    if direction == "DOWN" and not miss:
        boot_y = 374
        poly([(hx - 48, boot_y - 13), (hx - 8, boot_y - 13), (hx - 5, boot_y + 14),
              (hx - 58, boot_y + 14)], "#24283B", INK, 4)
        poly([(hx + 8, boot_y - 13), (hx + 48, boot_y - 13), (hx + 59, boot_y + 14),
              (hx + 7, boot_y + 14)], "#24283B", INK, 4)
    else:
        poly([(hx - 45, 359 + crouch * .3), (hx - 5, 359 + crouch * .3),
              (hx - 4, 391), (hx - 61, 391)], "#24283B", INK, 4)
        poly([(hx + 5, 359 + crouch * .3), (hx + 45, 359 + crouch * .3),
              (hx + 62, 391), (hx + 5, 391)], "#24283B", INK, 4)
    line([(hx - 51, 384), (hx - 15, 384)], "#87908D", 2)
    line([(hx + 18, 384), (hx + 49, 384)], "#87908D", 2)

    top = 170 + crouch
    bottom = 375
    poly([(hx - 35, top), (hx + 33, top), (hx + 62, bottom - 12),
          (hx + 37, bottom), (hx - 40, bottom), (hx - 64, bottom - 12)], "#202840", INK, 5)
    poly([(hx - 32, top + 8), (hx - 5, top + 22), (hx - 20, top + 62),
          (hx - 50, top + 31)], "#E3DED0", INK, 3)
    poly([(hx + 31, top + 8), (hx + 5, top + 22), (hx + 20, top + 62),
          (hx + 49, top + 31)], "#D7D0C1", INK, 3)
    line([(hx, top + 34), (hx + 2, bottom - 17)], "#4BCABE", 3)
    for button_y in (top + 83, top + 120, top + 157):
        ellipse((hx - 3, button_y - 2, hx + 3, button_y + 4), BRASS, INK, 1)

    # Expressive sleeves: each direction reads as a deliberate held-note gesture.
    if miss:
        if direction in ("LEFT", "RIGHT"):
            arm_end = (hx + (-63 if direction == "LEFT" else 63), 295)
        elif direction == "UP":
            arm_end = (hx + 45, 168)
        else:
            arm_end = (hx - 48, 317)
    elif direction == "LEFT":
        arm_end = (hx - 105, 230)
    elif direction == "RIGHT":
        arm_end = (hx + 105, 226)
    elif direction == "UP":
        arm_end = (hx + 54, 111)
    elif direction == "DOWN":
        arm_end = (hx + 55, 320)
    else:
        arm_end = (hx + 47, 259)
    ax, ay = arm_end
    if direction == "LEFT":
        shoulder = (hx - 34, top + 34)
    elif direction == "RIGHT":
        shoulder = (hx + 33, top + 34)
    elif direction == "UP":
        shoulder = (hx + 27, top + 22)
    elif direction == "DOWN":
        shoulder = (hx + 30, top + 45)
    else:
        shoulder = (hx + 30, top + 46)
    elbow = ((shoulder[0] + ax) / 2, (shoulder[1] + ay) / 2 - (12 if direction == "UP" else 0))
    line([shoulder, elbow, (ax - 8, ay)], "#171D36", 26)
    line([shoulder, elbow, (ax - 8, ay)], "#303A55", 18)
    ellipse((ax - 12, ay - 10, ax + 12, ay + 12), FOG_LIGHT, INK, 3)
    # Lantern and brass tuning-dial clasp.
    rounded((hx + 35, top + 87, hx + 54, top + 115), 5, BRASS, INK, 2)
    ellipse((hx + 40, top + 92, hx + 49, top + 101), "#FFF0BA", "", 0)
    ellipse((hx - 11, top + 50, hx + 12, top + 73), BRASS, INK, 3)
    line([(hx, top + 54), (hx + 2, top + 69)], INK, 2)

    # Antennae with feathered bulbs, face, and expressive moth eyes.
    ant_color = "#292D43"
    line([(hx - 24, hy - 33), (hx - 34, hy - 57), (hx - 50, hy - 73)], ant_color, 6)
    line([(hx + 23, hy - 33), (hx + 36, hy - 57), (hx + 54, hy - 70)], ant_color, 6)
    ellipse((hx - 57, hy - 80, hx - 44, hy - 66), "#E8D7AE", INK, 2)
    ellipse((hx + 48, hy - 78, hx + 61, hy - 64), "#E8D7AE", INK, 2)
    ellipse((hx - 47, hy - 12, hx + 47, hy + 70), FOG_LIGHT, INK, 5)
    # Soft cheek markings and eye sockets.
    ellipse((hx - 38, hy + 18, hx - 19, hy + 36), "#D8A99B", "", 0)
    ellipse((hx + 20, hy + 18, hx + 39, hy + 36), "#D8A99B", "", 0)
    eye_y = hy + (11 if direction == "DOWN" else -1 if direction == "UP" else 5)
    if miss:
        # Heavy lowered lids with a worried/static eye.
        line([(hx - 30, eye_y + 8), (hx - 19, eye_y + 3), (hx - 9, eye_y + 8)], INK, 4)
        if direction == "LEFT":
            line([(hx + 8, eye_y + 8), (hx + 18, eye_y + 3), (hx + 29, eye_y + 8)], INK, 4)
        else:
            ellipse((hx + 8, eye_y - 3, hx + 30, eye_y + 13), "#718C88", INK, 2)
            line([(hx + 8, eye_y + 1), (hx + 29, eye_y + 1)], INK, 3)
        line([(hx - 4, hy + 40), (hx + 5, hy + 44), (hx + 14, hy + 40)], "#8F655D", 3)
        # A small static glint marks the strained state.
        line([(hx + 34, hy - 8), (hx + 40, hy - 16), (hx + 36, hy - 21)], BRASS, 2)
    elif direction == "IDLE" and frame == 3:
        line([(hx - 29, eye_y + 3), (hx - 18, eye_y + 8), (hx - 8, eye_y + 3)], TEAL_DARK, 4)
        line([(hx + 8, eye_y + 3), (hx + 19, eye_y + 8), (hx + 29, eye_y + 3)], TEAL_DARK, 4)
        line([(hx - 7, hy + 39), (hx, hy + 43), (hx + 8, hy + 39)], "#805D55", 3)
    else:
        gaze = -4 if direction == "LEFT" else (4 if direction == "RIGHT" else 0)
        ellipse((hx - 31, eye_y - 5, hx - 8, eye_y + 15), TEAL, INK, 2)
        ellipse((hx + 8, eye_y - 5, hx + 31, eye_y + 15), TEAL, INK, 2)
        ellipse((hx - 22 + gaze, eye_y - 1, hx - 15 + gaze, eye_y + 8), "#F5F4E8", "", 0)
        ellipse((hx + 17 + gaze, eye_y - 1, hx + 24 + gaze, eye_y + 8), "#F5F4E8", "", 0)
        if direction == "UP":
            line([(hx - 28, eye_y - 8), (hx - 18, eye_y - 13), (hx - 8, eye_y - 8)], INK, 3)
            line([(hx + 8, eye_y - 8), (hx + 18, eye_y - 13), (hx + 28, eye_y - 8)], INK, 3)
        if direction == "DOWN":
            line([(hx - 30, eye_y - 9), (hx - 19, eye_y - 5)], INK, 3)
            line([(hx + 19, eye_y - 5), (hx + 30, eye_y - 9)], INK, 3)
        if direction == "IDLE":
            line([(hx - 30, eye_y - 9), (hx - 19, eye_y - 12), (hx - 8, eye_y - 9)], INK, 3)
            line([(hx + 8, eye_y - 9), (hx + 19, eye_y - 12), (hx + 30, eye_y - 9)], INK, 3)
        mouth_y = hy + 43
        if direction == "UP":
            ellipse((hx - 4, mouth_y - 2, hx + 4, mouth_y + 8), "#805D55", "", 0)
        else:
            line([(hx - 6, mouth_y), (hx, mouth_y + (5 if direction in ("LEFT", "RIGHT") else 3)),
                  (hx + 7, mouth_y)], "#805D55", 3)

    # Distinctive ear/wing spots and coat seam catchlights.
    ellipse((hx - 39, hy + 48, hx - 31, hy + 56), "#F0D9A8", "", 0)
    ellipse((hx + 31, hy + 48, hx + 39, hy + 56), "#F0D9A8", "", 0)
    line([(hx - 47, top + 126), (hx - 37, top + 177)], "#506179", 2)

    return im.resize((FRAME_W, FRAME_H), Image.Resampling.LANCZOS)


def generate_character() -> None:
    config = json.loads((ROOT / "characters" / "morrow.json").read_text())
    animations = config["animations"]
    # Frame count chosen for each animation; prefixes always come from the engine config.
    counts = {"idle": 4}
    for animation in animations:
        counts.setdefault(animation["anim"], 2)

    entries: list[tuple[str, str, int, Image.Image]] = []
    for animation in animations:
        anim_id = animation["anim"]
        prefix = animation["name"]
        miss = anim_id.endswith("miss")
        direction = "IDLE" if anim_id == "idle" else anim_id.replace("sing", "").replace("miss", "").upper()
        for index in range(counts[anim_id]):
            entries.append((anim_id, prefix, index, draw_morrow(direction, miss, index)))

    rows = math.ceil(len(entries) / ATLAS_COLS)
    atlas = Image.new("RGBA", (ATLAS_COLS * FRAME_W, rows * FRAME_H), (0, 0, 0, 0))
    xml = ET.Element("TextureAtlas", {"imagePath": "morrow.png"})
    for sheet_index, (anim_id, prefix, frame_index, frame) in enumerate(entries):
        col, row = sheet_index % ATLAS_COLS, sheet_index // ATLAS_COLS
        x, y = col * FRAME_W, row * FRAME_H
        atlas.alpha_composite(frame, (x, y))
        ET.SubElement(xml, "SubTexture", {
            "name": f"{prefix}{frame_index:04d}",
            "x": str(x), "y": str(y),
            "width": str(FRAME_W), "height": str(FRAME_H),
            "frameX": "0", "frameY": "0",
            "frameWidth": str(FRAME_W), "frameHeight": str(FRAME_H),
        })

    OUT_CHAR.mkdir(parents=True, exist_ok=True)
    atlas.save(OUT_CHAR / "morrow.png", optimize=True)
    ET.indent(xml, space="  ")
    ET.ElementTree(xml).write(OUT_CHAR / "morrow.xml", encoding="utf-8", xml_declaration=True)

    # Separate labeled sheet for humans; labels are intentionally not baked into the game atlas.
    cell_w, cell_h, pad, label_h = 320, 420, 18, 42
    preview = Image.new("RGB", (3 * (cell_w + pad) + pad, 3 * (cell_h + label_h + pad) + pad), "#101524")
    pd = ImageDraw.Draw(preview)
    for idx, animation in enumerate(animations):
        row, col = divmod(idx, 3)
        x, y = pad + col * (cell_w + pad), pad + row * (cell_h + label_h + pad)
        first = next(entry[3] for entry in entries if entry[0] == animation["anim"])
        preview.paste(first, (x, y), first)
        pd.text((x + 5, y + cell_h + 9), animation["name"], fill="#E7D9B4")
    preview.save(OUT_CHAR / "morrow-poses-preview.png", optimize=True)

    # Psych's health-icon strip is two 150x150 frames side-by-side.
    icon = Image.new("RGBA", (300 * SCALE, 150 * SCALE), (0, 0, 0, 0))
    for state in range(2):
        ox = state * 150 * SCALE
        face = Image.new("RGBA", (150 * SCALE, 150 * SCALE), (0, 0, 0, 0))
        fd = ImageDraw.Draw(face)
        def q(v: float) -> int:
            return round(v * SCALE)
        # Deep roundel and warm edge glow; each state occupies exactly one icon cell.
        fd.ellipse((q(7), q(7), q(143), q(143)), fill="#202840", outline="#4BCABE" if state == 0 else "#E7A64A", width=q(4))
        fd.ellipse((q(22), q(26), q(128), q(133)), fill="#C9C7BE", outline="#171D36", width=q(5))
        fd.line([(q(54), q(34)), (q(43), q(16)), (q(32), q(13))], fill="#292D43", width=q(5))
        fd.line([(q(96), q(34)), (q(109), q(16)), (q(120), q(13))], fill="#292D43", width=q(5))
        fd.ellipse((q(26), q(8), q(39), q(21)), fill="#E8D7AE", outline="#171D36", width=q(2))
        fd.ellipse((q(113), q(8), q(126), q(21)), fill="#E8D7AE", outline="#171D36", width=q(2))
        if state == 0:
            fd.ellipse((q(43), q(65), q(68), q(91)), fill="#4BCABE", outline="#171D36", width=q(3))
            fd.ellipse((q(82), q(65), q(107), q(91)), fill="#4BCABE", outline="#171D36", width=q(3))
            fd.ellipse((q(52), q(71), q(59), q(81)), fill="#F5F4E8")
            fd.ellipse((q(91), q(71), q(98), q(81)), fill="#F5F4E8")
            fd.arc((q(60), q(88), q(90), q(110)), 15, 165, fill="#805D55", width=q(3))
            fd.ellipse((q(68), q(105), q(82), q(119)), fill="#E7A64A", outline="#171D36", width=q(2))
        else:
            fd.line([(q(43), q(75)), (q(54), q(69)), (q(67), q(75))], fill="#171D36", width=q(5))
            fd.ellipse((q(82), q(69), q(107), q(91)), fill="#718C88", outline="#171D36", width=q(3))
            fd.line([(q(83), q(76)), (q(106), q(76))], fill="#171D36", width=q(4))
            fd.arc((q(60), q(100), q(90), q(121)), 195, 345, fill="#805D55", width=q(3))
            fd.line([(q(110), q(47)), (q(118), q(36)), (q(115), q(29))], fill="#E7A64A", width=q(3))
            fd.line([(q(40), q(109)), (q(49), q(113))], fill="#D8A99B", width=q(5))
        # Neck/collar and cape edge complete the same silhouette in both moods.
        fd.polygon([(q(39), q(118)), (q(75), q(108)), (q(111), q(118)), (q(135), q(150)), (q(15), q(150))], fill="#202840", outline="#171D36")
        fd.polygon([(q(46), q(119)), (q(75), q(130)), (q(104), q(119)), (q(91), q(145)), (q(59), q(145))], fill="#E3DED0", outline="#171D36")
        face = face.resize((150, 150), Image.Resampling.LANCZOS)
        icon.alpha_composite(face, (state * 150 * SCALE, 0))
    OUT_ICON.mkdir(parents=True, exist_ok=True)
    icon.resize((300, 150), Image.Resampling.LANCZOS).save(OUT_ICON / "icon-morrow.png", optimize=True)


def gradient(size: tuple[int, int], top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    w, h = size
    im = Image.new("RGB", size)
    pix = im.load()
    for y in range(h):
        t = y / max(1, h - 1)
        c = tuple(round(a * (1 - t) + b * t) for a, b in zip(top, bottom))
        for x in range(w):
            pix[x, y] = c
    return im


def glow_layer(size: tuple[int, int], draw_fn) -> Image.Image:
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer))
    blur = layer.filter(ImageFilter.GaussianBlur(34))
    return Image.alpha_composite(blur, layer)


def generate_stage() -> None:
    random.seed(52)
    OUT_STAGE.mkdir(parents=True, exist_ok=True)
    w, h = 1920, 1080

    # Sky: clouded navy gradient, low moon and fine distant stars.
    sky = gradient((w, h), (15, 23, 49), (34, 52, 76)).convert("RGBA")
    haze = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    hd = ImageDraw.Draw(haze)
    for _ in range(16):
        x, y = random.randint(-100, w + 100), random.randint(80, 530)
        rx, ry = random.randint(100, 300), random.randint(25, 85)
        hd.ellipse((x - rx, y - ry, x + rx, y + ry), fill=(82, 103, 124, random.randint(8, 20)))
    sky = Image.alpha_composite(sky, haze.filter(ImageFilter.GaussianBlur(58)))
    sd = ImageDraw.Draw(sky)
    for _ in range(170):
        x, y = random.randint(10, w - 10), random.randint(18, 560)
        r = random.choice((1, 1, 2, 2, 3))
        sd.ellipse((x - r, y - r, x + r, y + r), fill=(202, 218, 218, random.randint(100, 220)))
    # Moon glow and disc.
    moon_glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    mgd = ImageDraw.Draw(moon_glow)
    mgd.ellipse((1370, 88, 1710, 428), fill=(235, 224, 185, 100))
    sky = Image.alpha_composite(sky, moon_glow.filter(ImageFilter.GaussianBlur(65)))
    sd = ImageDraw.Draw(sky)
    sd.ellipse((1455, 173, 1625, 343), fill="#DED8C3", outline="#F3E8C7", width=5)
    sd.ellipse((1483, 205, 1510, 231), fill="#C7C1AE")
    sd.ellipse((1563, 274, 1595, 301), fill="#C7C1AE")
    sd.ellipse((1526, 308, 1540, 322), fill="#C7C1AE")
    sky.save(OUT_STAGE / "sky.png", optimize=True)

    # Water: transparent upper half, low quiet tide, moonlit glints and wave marks.
    sea = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sea_draw = ImageDraw.Draw(sea)
    for y in range(505, h):
        t = (y - 505) / (h - 505)
        col = (int(28 - 13 * t), int(69 - 31 * t), int(83 - 31 * t), 245)
        sea_draw.line((0, y, w, y), fill=col)
    sea_draw.line((0, 505, w, 505), fill=(143, 187, 177, 180), width=3)
    for i in range(85):
        y = random.randint(525, 1045)
        x = random.randint(0, w - 220)
        length = random.randint(20, 180)
        alpha = random.randint(20, 100)
        color = (147, 196, 190, alpha) if random.random() > .35 else (15, 42, 55, alpha)
        sea_draw.arc((x, y, x + length, y + random.randint(5, 20)), 190, 350, fill=color, width=random.choice((1, 2, 3)))
    for i in range(26):
        y = random.randint(560, 930)
        cx = random.randint(1300, 1690)
        width = random.randint(18, 110)
        sea_draw.line((cx - width, y, cx + width, y), fill=(239, 223, 178, random.randint(20, 95)), width=random.choice((1, 2, 3)))
    sea.save(OUT_STAGE / "sea.png", optimize=True)

    # Beacon: translucent triangular cone on its own layer for song-state alpha shifts.
    def draw_beacon(d: ImageDraw.ImageDraw) -> None:
        d.polygon([(423, 330), (1710, 150), (1735, 550), (423, 374)], fill=(250, 222, 154, 42))
        d.line([(423, 330), (1710, 150)], fill=(255, 232, 179, 74), width=5)
    beacon = glow_layer((w, h), draw_beacon)
    beacon.save(OUT_STAGE / "beacon.png", optimize=True)

    # Lighthouse tower and attached radio booth, with the radio lamp split for beat flicker.
    structure = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    st = ImageDraw.Draw(structure)
    # Lighthouse body, tapered by masonry shoulders.
    st.polygon([(188, 805), (225, 300), (420, 300), (465, 805)], fill="#30334A", outline="#171D36")
    st.polygon([(212, 650), (438, 650), (455, 805), (198, 805)], fill="#3A3D53")
    for y in (424, 535, 646, 752):
        st.rounded_rectangle((270, y, 343, y + 95), radius=27, fill="#182139", outline="#51566A", width=5)
        st.line((307, y + 7, 307, y + 88), fill="#62677A", width=3)
    # Lantern housing and cap.
    st.polygon([(194, 310), (226, 256), (420, 256), (452, 310)], fill="#5A554C", outline="#171D36")
    st.rounded_rectangle((230, 194, 415, 260), radius=9, fill="#B28C53", outline="#171D36", width=7)
    st.rectangle((247, 207, 397, 246), fill="#F3D18B", outline="#7C6547", width=4)
    st.polygon([(207, 193), (232, 158), (412, 158), (439, 193)], fill="#5D594F", outline="#171D36")
    st.line((201, 315, 447, 315), fill="#988360", width=8)
    # Radio booth, deliberately separate from the tower's silhouette.
    st.rounded_rectangle((960, 485, 1488, 818), radius=22, fill="#252B42", outline="#171D36", width=9)
    st.polygon([(927, 492), (1010, 426), (1435, 426), (1517, 492)], fill="#625A4D", outline="#171D36")
    st.line((965, 507, 1480, 507), fill="#C09A5D", width=9)
    # Wide fogged windows and center mullions.
    st.rounded_rectangle((1010, 540, 1337, 704), radius=16, fill="#31515C", outline="#A88D63", width=8)
    st.line((1173, 546, 1173, 697), fill="#A88D63", width=7)
    st.line((1017, 624, 1330, 624), fill="#A88D63", width=5)
    st.line((1034, 567, 1145, 567), fill="#91BAB2", width=5)
    st.line((1194, 650, 1306, 650), fill="#78A5A3", width=4)
    # Round dial face, ticks and needle.
    st.ellipse((1355, 544, 1451, 640), fill="#D2BD8C", outline="#171D36", width=7)
    st.ellipse((1370, 559, 1436, 625), fill="#314651", outline="#E7D39E", width=4)
    for angle in range(0, 360, 45):
        a = math.radians(angle)
        x1, y1 = 1403 + math.cos(a) * 23, 592 + math.sin(a) * 23
        x2, y2 = 1403 + math.cos(a) * 29, 592 + math.sin(a) * 29
        st.line((x1, y1, x2, y2), fill="#D9C99F", width=3)
    st.line((1403, 592, 1420, 576), fill="#F4B84F", width=4)
    st.ellipse((1398, 587, 1408, 597), fill="#F4B84F")
    # Door, cable, aerial and little brackets.
    st.rounded_rectangle((982, 702, 1055, 818), radius=8, fill="#171D32", outline="#85765E", width=5)
    st.ellipse((1037, 755, 1048, 766), fill="#E7A64A")
    st.line((1465, 426, 1478, 311, 1478, 426), fill="#B5B0A3", width=7)
    st.line((1454, 352, 1502, 352), fill="#B5B0A3", width=5)
    st.arc((905, 718, 1107, 892), 10, 170, fill="#C08D54", width=7)
    structure.save(OUT_STAGE / "lighthouse-booth.png", optimize=True)

    # Separate amber ON AIR light for stage scripting.
    def draw_radio_glow(d: ImageDraw.ImageDraw) -> None:
        d.rounded_rectangle((1389, 461, 1465, 489), radius=10, fill=(246, 181, 77, 150))
        d.rounded_rectangle((1397, 465, 1456, 485), radius=7, fill=(255, 216, 130, 255), outline=(73, 46, 32, 255), width=3)
        d.text((1402, 468), "ON AIR", fill=(52, 40, 33, 255), stroke_width=0)
    radio = glow_layer((w, h), draw_radio_glow)
    radio.save(OUT_STAGE / "radio-glow.png", optimize=True)

    # Boardwalk: weathered pier deck and rope rail, characters remain in front of this layer.
    boardwalk = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(boardwalk)
    bd.rectangle((0, 760, w, 1080), fill="#453C3C")
    bd.rectangle((0, 760, w, 793), fill="#79634F")
    bd.line((0, 771, w, 771), fill="#AA8B66", width=8)
    # Plank seams and grain.
    for x in range(-10, w + 40, 160):
        bd.line((x, 800, x, 1080), fill="#2D2D39", width=6)
        bd.line((x + 24, 842, x + 117, 842), fill="#725D4F", width=3)
        bd.ellipse((x + 37, 810, x + 44, 817), fill="#B49166")
        bd.ellipse((x + 102, 810, x + 109, 817), fill="#B49166")
    for y in range(861, 1070, 76):
        bd.line((0, y, w, y), fill="#574748", width=3)
    # Posts and rope behind the walking surface, tied off with small brass loops.
    for x in (120, 600, 1110, 1630, 1850):
        bd.rounded_rectangle((x - 15, 630, x + 15, 805), radius=8, fill="#5C4D43", outline="#302D39", width=6)
        bd.ellipse((x - 7, 651, x + 7, 665), fill="#B38C58")
    bd.line((120, 663, 600, 671, 1110, 660, 1630, 670, 1850, 663), fill="#B49A70", width=12, joint="curve")
    bd.line((120, 675, 600, 683, 1110, 672, 1630, 682, 1850, 675), fill="#3D3940", width=3, joint="curve")
    # A few puddles / tide sheen on the planks.
    for x, y, rx in ((330, 928, 64), (900, 1008, 42), (1510, 898, 88)):
        bd.ellipse((x - rx, y - 10, x + rx, y + 10), fill=(87, 137, 137, 80))
        bd.arc((x - rx + 10, y - 6, x + rx - 8, y + 6), 190, 345, fill=(169, 195, 174, 100), width=3)
    boardwalk.save(OUT_STAGE / "boardwalk.png", optimize=True)

    # Song-state overlays: faint cool static, and a warm dawn edge for the finale.
    static = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(static)
    for y in range(0, h, 7):
        if y % 3 == 0:
            sd.line((0, y, w, y), fill=(159, 210, 218, random.randint(18, 50)), width=2)
    for _ in range(450):
        x, y = random.randrange(w), random.randrange(h)
        sd.rectangle((x, y, x + random.randint(1, 7), y + 1), fill=(170, 219, 226, random.randint(20, 70)))
    static.save(OUT_STAGE / "static-wash.png", optimize=True)
    dawn = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dawn)
    for y in range(500, h):
        alpha = int(68 * ((y - 500) / (h - 500)) ** 1.8)
        dd.line((0, y, w, y), fill=(232, 153, 95, alpha))
    dawn.save(OUT_STAGE / "dawn-wash.png", optimize=True)

    # Composite reference sheet for checking layer alignment; the game uses separate PNGs.
    preview = Image.open(OUT_STAGE / "sky.png").convert("RGBA")
    for layer_name in ("sea", "beacon", "lighthouse-booth", "radio-glow", "boardwalk"):
        preview = Image.alpha_composite(preview, Image.open(OUT_STAGE / f"{layer_name}.png").convert("RGBA"))
    preview.resize((1280, 720), Image.Resampling.LANCZOS).convert("RGB").save(
        OUT_STAGE / "stage-preview.png", optimize=True
    )


def main() -> None:
    generate_character()
    generate_stage()
    outputs = sorted(p.relative_to(ROOT) for p in (OUT_CHAR, OUT_ICON, OUT_STAGE) for p in p.glob("*"))
    print("Generated MOONWAKE art:")
    for path in outputs:
        print(f"  {path}")


if __name__ == "__main__":
    main()
