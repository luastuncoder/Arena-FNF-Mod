#!/usr/bin/env python3
"""Build Psych 0.6.3 menu artwork from the checked-in Morrow and stage PNGs.

Run after the art import step:
    python3 scripts/generate_moonwake_menu_art.py

Outputs the root mod icon, Story Mode background, Morrow's menu portrait/atlas,
and a canonical HealthIcon filename for current Psych Engine lookup.
"""
from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance

ROOT = Path(__file__).resolve().parents[1]


def require(path: Path) -> None:
    if not path.is_file():
        raise FileNotFoundError(f"Required imported asset is missing: {path.relative_to(ROOT)}")


def generate_pack_icon() -> None:
    stage_path = ROOT / "images/stages/drowned-dial/stage-preview.png"
    icon_path = ROOT / "images/icons/icon-morrow.png"
    require(stage_path)
    require(icon_path)
    stage = Image.open(stage_path).convert("RGBA")
    # Keep the lighthouse and its warm radio booth legible at the 150 px menu size.
    tile = stage.crop((520, 0, 1195, 675)).resize((150, 150), Image.Resampling.LANCZOS)
    tile = ImageEnhance.Brightness(tile).enhance(0.62)
    shade = Image.new("RGBA", tile.size, (10, 15, 35, 64))
    tile = Image.alpha_composite(tile, shade)
    portrait = Image.open(icon_path).convert("RGBA").crop((0, 0, 150, 150))
    portrait.thumbnail((94, 94), Image.Resampling.LANCZOS)
    tile.alpha_composite(portrait, ((150 - portrait.width) // 2, (150 - portrait.height) // 2))
    draw = ImageDraw.Draw(tile)
    draw.ellipse((3, 3, 146, 146), outline=(75, 202, 190, 235), width=3)
    draw.ellipse((8, 8, 141, 141), outline=(231, 166, 74, 190), width=1)
    tile.save(ROOT / "pack.png", optimize=True, compress_level=9)


def generate_story_background() -> None:
    stage_path = ROOT / "images/stages/drowned-dial/stage-preview.png"
    require(stage_path)
    stage = Image.open(stage_path).convert("RGB")
    # The stage preview has a 16:9 canvas. Fit exactly to a common Psych menu size.
    background = stage.resize((1280, 720), Image.Resampling.LANCZOS).convert("RGBA")
    tint = Image.new("RGBA", background.size, (8, 17, 38, 78))
    background = Image.alpha_composite(background, tint)
    # A restrained lower vignette keeps Story Mode labels readable without
    # obscuring the lighthouse, radio dial, or boardwalk landmarks.
    vignette = Image.new("RGBA", background.size, (0, 0, 0, 0))
    pixels = vignette.load()
    for y in range(720):
        alpha = round(94 * max(0.0, (y - 260) / 460) ** 1.35)
        for x in range(1280):
            pixels[x, y] = (5, 9, 24, alpha)
    background = Image.alpha_composite(background, vignette)
    output = ROOT / "images/menubackgrounds/menu_drowned-dial.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    background.save(output, optimize=True, compress_level=9)


def generate_menu_character() -> None:
    source_png = ROOT / "images/characters/morrow.png"
    source_xml = ROOT / "images/characters/morrow.xml"
    require(source_png)
    require(source_xml)
    atlas = Image.open(source_png).convert("RGBA")
    frame = atlas.crop((0, 0, 600, 680))
    bounds = frame.getchannel("A").getbbox()
    if bounds is None:
        raise ValueError("Morrow's idle frame is empty")
    portrait = frame.crop(bounds)
    # Add a little transparency around the silhouette so it survives the menu's
    # camera easing and never clips antennae or coat edges at the sides.
    padded = Image.new("RGBA", (portrait.width + 24, portrait.height + 16), (0, 0, 0, 0))
    padded.alpha_composite(portrait, (12, 8))
    directory = ROOT / "images/menucharacters"
    directory.mkdir(parents=True, exist_ok=True)
    padded.save(directory / "morrow.png", optimize=True, compress_level=9)
    xml = ET.Element("TextureAtlas", {"imagePath": "morrow.png"})
    ET.SubElement(xml, "SubTexture", {
        "name": "Morrow Idle0000", "x": "0", "y": "0",
        "width": str(padded.width), "height": str(padded.height),
        "frameX": "0", "frameY": "0",
        "frameWidth": str(padded.width), "frameHeight": str(padded.height),
    })
    ET.indent(xml, space="  ")
    ET.ElementTree(xml).write(directory / "morrow.xml", encoding="utf-8", xml_declaration=True)
    config = {
        "image": "morrow",
        "position": [0, 0],
        "scale": 0.78,
        "idle_anim": "Morrow Idle",
        "confirm_anim": "",
        "flipX": False,
    }
    (directory / "morrow.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")


def generate_current_icon_alias() -> None:
    legacy = ROOT / "images/icons/icon-morrow.png"
    require(legacy)
    current = ROOT / "images/icons/morrow.png"
    current.parent.mkdir(parents=True, exist_ok=True)
    current.write_bytes(legacy.read_bytes())


def main() -> None:
    generate_pack_icon()
    generate_story_background()
    generate_menu_character()
    generate_current_icon_alias()
    print("Generated pack.png, Story Mode background, Morrow menu portrait, and canonical health icon.")


if __name__ == "__main__":
    main()
