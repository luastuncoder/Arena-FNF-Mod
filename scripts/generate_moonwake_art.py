#!/usr/bin/env python3
"""Import the three MOONWAKE final-art sheets into Psych Engine PNG/Sparrow assets.

The source sheets are not committed because they contain baked checkerboards and
labeled contact-sheet panels. Pass the provided sheets as input files:

  python3 scripts/generate_moonwake_art.py \
    --morrow-sheet /path/to/morrow-poses.png \
    --icon-sheet /path/to/morrow-icons.png \
    --stage-sheet /path/to/drowned-dial-sheet.png

Pillow dependency: scripts/requirements-art.txt
"""
from __future__ import annotations

import argparse
import json
import math
import xml.etree.ElementTree as ET
from collections import deque
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
CHAR_OUT = ROOT / "images" / "characters"
ICON_OUT = ROOT / "images" / "icons"
STAGE_OUT = ROOT / "images" / "stages" / "drowned-dial"
FRAME_W, FRAME_H = 600, 680
STAGE_W, STAGE_H = 2048, 1080

# Coordinates correspond to the individual poses in the supplied two-row contact sheet.
# Left/right bounds overlap slightly at gutters to avoid shaving feather tips.
POSE_CROPS = {
    "idle": (0, 0, 245, 580),
    "singLEFT": (270, 25, 740, 570),
    "singDOWN": (800, 45, 1170, 575),
    "singUP": (1150, 0, 1550, 580),
    "singRIGHT": (1500, 25, 1888, 580),
    "singLEFTmiss": (45, 570, 400, 955),
    "singUPmiss": (390, 735, 825, 1248),
    "singDOWNmiss": (800, 570, 1220, 970),
    "singRIGHTmiss": (1080, 595, 1680, 1248),
}


def load_rgb(path: Path) -> Image.Image:
    im = Image.open(path)
    if im.mode not in ("RGB", "RGBA"):
        im = im.convert("RGB")
    return im.convert("RGB")


def checker_transparency(source: Image.Image) -> Image.Image:
    """Key the flattened neutral checkerboard to real transparency.

    The generated checker tiles are near-neutral RGB (light gray/white), while the
    supplied Morrow artwork is warm cream, teal, navy, or brass. The strict chroma
    test removes checker pixels even in enclosed gaps between wings and antennae.
    """
    im = source.convert("RGB")
    w, h = im.size
    rgb = im.load()
    alpha = Image.new("L", (w, h), 255)
    ap = alpha.load()
    for y in range(h):
        for x in range(w):
            r, g, b = rgb[x, y]
            if min(r, g, b) >= 207 and max(r, g, b) - min(r, g, b) <= 18:
                ap[x, y] = 0
    rgba = im.convert("RGBA")
    rgba.putalpha(alpha)
    return rgba


def keep_main_artwork(frame: Image.Image) -> Image.Image:
    """Drop disconnected neighboring fragments left inside a coarse pose crop."""
    alpha = frame.getchannel("A")
    width, height = alpha.size
    mask = alpha.tobytes()
    visited = bytearray(width * height)
    components: list[tuple[int, list[int]]] = []
    for start, value in enumerate(mask):
        if value == 0 or visited[start]:
            continue
        visited[start] = 1
        queue = deque([start])
        pixels = [start]
        while queue:
            pos = queue.popleft()
            x, y = pos % width, pos // width
            for neighbor in (pos - 1 if x else -1, pos + 1 if x + 1 < width else -1,
                             pos - width if y else -1, pos + width if y + 1 < height else -1):
                if neighbor >= 0 and not visited[neighbor] and mask[neighbor]:
                    visited[neighbor] = 1
                    queue.append(neighbor)
                    pixels.append(neighbor)
        components.append((len(pixels), pixels))
    if not components:
        return frame
    largest = max(area for area, _ in components)
    # Pose artwork is a single connected silhouette; discard every other island,
    # including large fragments of adjacent poses caught by overlapping crop boxes.
    keep = [pixels for area, pixels in components if area == largest]
    cleaned = Image.new("L", (width, height), 0)
    cp = cleaned.load()
    for group in keep:
        for pos in group:
            cp[pos % width, pos // width] = 255
    result = frame.copy()
    result.putalpha(cleaned)
    return result


def fit_character(frame: Image.Image) -> Image.Image:
    frame = keep_main_artwork(frame)
    bbox = frame.getchannel("A").getbbox()
    if not bbox:
        raise ValueError("A Morrow pose crop is empty after checker removal")
    art = frame.crop(bbox)
    target_w, target_h = FRAME_W - 28, FRAME_H - 28
    scale = min(target_w / art.width, target_h / art.height)
    new_size = (max(1, round(art.width * scale)), max(1, round(art.height * scale)))
    art = art.resize(new_size, Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (FRAME_W, FRAME_H), (0, 0, 0, 0))
    # Align every figure to the same bottom baseline; source poses cropped at the
    # sheet edge remain naturally cropped rather than inventing missing anatomy.
    x = (FRAME_W - art.width) // 2
    y = FRAME_H - art.height - 12
    canvas.alpha_composite(art, (x, y))
    return canvas


def generate_character(sheet: Image.Image) -> None:
    config_path = ROOT / "characters" / "morrow.json"
    config = json.loads(config_path.read_text())
    clean = checker_transparency(sheet)
    entries: list[tuple[dict, Image.Image]] = []
    for animation in config["animations"]:
        crop = POSE_CROPS[animation["anim"]]
        pose = clean.crop(crop)
        entries.append((animation, fit_character(pose)))

    columns = 3
    rows = math.ceil(len(entries) / columns)
    atlas = Image.new("RGBA", (FRAME_W * columns, FRAME_H * rows), (0, 0, 0, 0))
    xml = ET.Element("TextureAtlas", {"imagePath": "morrow.png"})
    for index, (animation, frame) in enumerate(entries):
        x, y = (index % columns) * FRAME_W, (index // columns) * FRAME_H
        atlas.alpha_composite(frame, (x, y))
        ET.SubElement(xml, "SubTexture", {
            "name": f"{animation['name']}0000",
            "x": str(x), "y": str(y),
            "width": str(FRAME_W), "height": str(FRAME_H),
            "frameX": "0", "frameY": "0",
            "frameWidth": str(FRAME_W), "frameHeight": str(FRAME_H),
        })

    CHAR_OUT.mkdir(parents=True, exist_ok=True)
    atlas.save(CHAR_OUT / "morrow.png", optimize=True)
    ET.indent(xml, space="  ")
    ET.ElementTree(xml).write(CHAR_OUT / "morrow.xml", encoding="utf-8", xml_declaration=True)

    # A labeled visual review sheet is separate from the engine atlas texture.
    label_h = 40
    preview = Image.new("RGB", (FRAME_W * columns, (FRAME_H + label_h) * rows), "#111625")
    pd = ImageDraw.Draw(preview)
    for index, (animation, frame) in enumerate(entries):
        col, row = index % columns, index // columns
        x, y = col * FRAME_W, row * (FRAME_H + label_h)
        preview.paste(frame, (x, y), frame)
        pd.text((x + 10, y + FRAME_H + 10), animation["name"], fill="#E7D9B4")
    preview.save(CHAR_OUT / "morrow-poses-preview.png", optimize=True)


def crop_icon(source: Image.Image, box: tuple[int, int, int, int]) -> Image.Image:
    art = source.crop(box)
    bbox = art.getchannel("A").getbbox()
    if not bbox:
        raise ValueError(f"Health icon crop {box} is empty")
    art = art.crop(bbox)
    # Square-fit with clear breathing room and a transparent margin.
    size = max(art.width, art.height)
    square = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    square.alpha_composite(art, ((size - art.width) // 2, (size - art.height) // 2))
    square = square.resize((140, 140), Image.Resampling.LANCZOS)
    cell = Image.new("RGBA", (150, 150), (0, 0, 0, 0))
    cell.alpha_composite(square, (5, 5))
    return cell


def generate_icon(sheet: Image.Image) -> None:
    clean = checker_transparency(sheet)
    mid = clean.width // 2
    composed = crop_icon(clean, (0, 0, mid, clean.height))
    strained = crop_icon(clean, (mid, 0, clean.width, clean.height))
    strip = Image.new("RGBA", (300, 150), (0, 0, 0, 0))
    strip.alpha_composite(composed, (0, 0))
    strip.alpha_composite(strained, (150, 0))
    ICON_OUT.mkdir(parents=True, exist_ok=True)
    strip.save(ICON_OUT / "icon-morrow.png", optimize=True)


def generate_stage(sheet: Image.Image) -> None:
    """Clean the wide panorama and emit aligned transparent region patches.

    The attached lower cards are a labeled moodboard, not clean layer exports. The
    panorama is therefore retained as the authoritative backdrop; aligned secondary
    PNGs are cut from that same image so they can be split/repainted later without
    inventing object edges or carrying card labels into the game.
    """
    out_dir = STAGE_OUT
    out_dir.mkdir(parents=True, exist_ok=True)
    source_crop = sheet.crop((186, 20, sheet.width - 12, 705))
    clean = checker_transparency(source_crop)
    scaled = clean.resize((STAGE_W, 720), Image.Resampling.LANCZOS)
    panorama = Image.new("RGBA", (STAGE_W, STAGE_H), (0, 0, 0, 0))
    panorama.alpha_composite(scaled, (0, 0))

    # Opaque dark atmospheric fill behind the transparent margins of the panorama.
    fill = Image.new("RGBA", (STAGE_W, STAGE_H), (0, 0, 0, 255))
    fp = fill.load()
    top = (9, 18, 39)
    bottom = (13, 35, 48)
    for y in range(STAGE_H):
        t = y / (STAGE_H - 1)
        c = tuple(round(a * (1 - t) + b * t) for a, b in zip(top, bottom))
        for x in range(STAGE_W):
            fp[x, y] = (*c, 255)
    # The source is flattened, so sky.png is the safe full-scene backplate;
    # subordinate region patches are aligned overlays rather than claimed object masks.
    backplate = Image.alpha_composite(fill, panorama)
    backplate.save(out_dir / "sky.png", optimize=True)

    # Pixel-aligned transparent patches from the same cleaned panorama. They
    # intentionally overlap the full composite backdrop exactly and add no seams.
    patches = {
        "sea.png": (0, 320, STAGE_W, 525),
        "structures.png": (950, 0, 1810, 565),
        "boardwalk.png": (0, 450, STAGE_W, 720),
    }
    for filename, box in patches.items():
        patch = Image.new("RGBA", (STAGE_W, STAGE_H), (0, 0, 0, 0))
        patch.alpha_composite(panorama.crop(box), (box[0], box[1]))
        patch.save(out_dir / filename, optimize=True)

    # Soft, separate beacon flare follows the established lighthouse-to-right angle.
    from PIL import ImageFilter
    beam = Image.new("RGBA", (STAGE_W, STAGE_H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(beam)
    bd.polygon([(1150, 180), (STAGE_W, 88), (STAGE_W, 430), (1150, 275)], fill=(238, 216, 164, 45))
    glow = beam.filter(ImageFilter.GaussianBlur(34))
    beam = Image.alpha_composite(glow, beam)
    beam.save(out_dir / "lighting-fx.png", optimize=True)

    preview = Image.alpha_composite(backplate, beam)
    preview.resize((1280, 675), Image.Resampling.LANCZOS).convert("RGB").save(out_dir / "stage-preview.png", optimize=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Import MOONWAKE art sheets into engine-ready PNGs and Sparrow XML.")
    parser.add_argument("--morrow-sheet", type=Path, required=True)
    parser.add_argument("--icon-sheet", type=Path, required=True)
    parser.add_argument("--stage-sheet", type=Path, required=True)
    args = parser.parse_args()
    generate_character(load_rgb(args.morrow_sheet))
    generate_icon(load_rgb(args.icon_sheet))
    generate_stage(load_rgb(args.stage_sheet))
    print("Imported Morrow poses, health icons, and Drowned Dial stage layers.")


if __name__ == "__main__":
    main()
