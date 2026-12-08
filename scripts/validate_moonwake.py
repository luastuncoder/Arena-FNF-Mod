#!/usr/bin/env python3
"""Dependency-free Psych Engine 0.6.3 content/path sanity checker for MOONWAKE."""
from __future__ import annotations

import json
import re
import struct
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def load_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ValueError(f"Invalid JSON {path.relative_to(ROOT)}: {exc}") from exc
    require(isinstance(value, dict), f"Expected a JSON object: {path.relative_to(ROOT)}")
    return value


def png_size(path: Path) -> tuple[int, int]:
    with path.open("rb") as source:
        header = source.read(24)
    require(header[:8] == b"\x89PNG\r\n\x1a\n", f"Not a PNG: {path.relative_to(ROOT)}")
    return struct.unpack(">II", header[16:24])


def ogg_crc_table() -> list[int]:
    table = []
    for value in range(256):
        crc = value << 24
        for _ in range(8):
            crc = ((crc << 1) ^ 0x04C11DB7) & 0xFFFFFFFF if crc & 0x80000000 else (crc << 1) & 0xFFFFFFFF
        table.append(crc)
    return table


OGG_CRC_TABLE = ogg_crc_table()


def validate_ogg(path: Path) -> None:
    data = path.read_bytes()
    require(data.startswith(b"OggS") and b"\x01vorbis" in data,
            f"Missing Ogg Vorbis signature: {path.relative_to(ROOT)}")
    offset = 0
    serial = None
    expected_sequence = 0
    pages = 0
    while offset < len(data):
        require(data[offset:offset + 4] == b"OggS" and offset + 27 <= len(data),
                f"Malformed Ogg page: {path.relative_to(ROOT)} byte {offset}")
        require(data[offset + 4] == 0, f"Unsupported Ogg page version: {path.relative_to(ROOT)}")
        page_serial = struct.unpack_from("<I", data, offset + 14)[0]
        sequence = struct.unpack_from("<I", data, offset + 18)[0]
        if serial is None:
            serial = page_serial
        require(page_serial == serial, f"Ogg stream serial changed: {path.relative_to(ROOT)}")
        require(sequence == expected_sequence,
                f"Ogg page sequence mismatch in {path.relative_to(ROOT)} at page {pages}")
        expected_sequence += 1
        segments = data[offset + 26]
        body_start = offset + 27 + segments
        require(body_start <= len(data), f"Truncated Ogg lacing table: {path.relative_to(ROOT)}")
        end = body_start + sum(data[offset + 27:body_start])
        require(end <= len(data), f"Truncated Ogg body: {path.relative_to(ROOT)}")
        page = bytearray(data[offset:end])
        stored_crc = struct.unpack_from("<I", page, 22)[0]
        page[22:26] = b"\0\0\0\0"
        crc = 0
        for byte in page:
            crc = ((crc << 8) & 0xFFFFFFFF) ^ OGG_CRC_TABLE[((crc >> 24) ^ byte) & 0xFF]
        require(crc == stored_crc, f"Ogg CRC mismatch: {path.relative_to(ROOT)} page {pages}")
        offset = end
        pages += 1
    require(offset == len(data) and pages > 1, f"Incomplete Ogg stream: {path.relative_to(ROOT)}")


def slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def main() -> int:
    json_paths = sorted(ROOT.rglob("*.json"))
    for path in json_paths:
        load_json(path)

    pack = load_json(ROOT / "pack.json")
    require(pack.get("name") == "MOONWAKE: Dead Air", "pack.json name mismatch")
    require(pack.get("runsGlobally") is False, "pack.json should set runsGlobally to false")
    require(isinstance(pack.get("color"), list) and len(pack["color"]) == 3, "pack.json color must be RGB")
    require((ROOT / "pack.png").is_file(), "Mods menu icon missing: pack.png")
    require(png_size(ROOT / "pack.png") == (150, 150), "Mods menu pack.png must be a 150x150 tile")

    char = load_json(ROOT / "characters/morrow.json")
    image_stub = char.get("image", "")
    character_png = ROOT / "images" / f"{image_stub}.png"
    character_xml = ROOT / "images" / f"{image_stub}.xml"
    require(character_png.is_file() and character_xml.is_file(), "Morrow image/Sparrow XML path mismatch")
    xml = ET.parse(character_xml).getroot()
    require(xml.get("imagePath") == character_png.name, "Sparrow imagePath does not match Morrow atlas")
    prefixes = {entry["name"] for entry in char.get("animations", [])}
    subtextures = [node.get("name", "") for node in xml.findall("SubTexture")]
    require(prefixes and all(f"{prefix}0000" in subtextures for prefix in prefixes),
            "A configured Morrow animation prefix has no Sparrow frame")
    icon_id = char.get("healthicon", "")
    icon_path = ROOT / "images/icons" / f"{icon_id}.png"
    legacy_icon_path = ROOT / "images/icons" / f"icon-{icon_id}.png"
    require(icon_path.is_file() and legacy_icon_path.is_file(),
            f"Canonical/legacy health icon missing for {icon_id}")
    width, height = png_size(icon_path)
    require(width >= 300 and height >= 150, "Psych Engine health icon must be at least 300x150")
    require(png_size(icon_path) == png_size(legacy_icon_path), "Canonical and legacy health icon sizes differ")

    menu_character = load_json(ROOT / "images/menucharacters/morrow.json")
    menu_image = menu_character.get("image", "")
    menu_png = ROOT / "images/menucharacters" / f"{menu_image}.png"
    menu_xml = ROOT / "images/menucharacters" / f"{menu_image}.xml"
    require(menu_png.is_file() and menu_xml.is_file(), "Story Mode Morrow menu portrait/Sparrow atlas missing")
    menu_atlas = ET.parse(menu_xml).getroot()
    idle_prefix = menu_character.get("idle_anim", "")
    require(menu_atlas.get("imagePath") == menu_png.name and
            any(node.get("name") == f"{idle_prefix}0000" for node in menu_atlas.findall("SubTexture")),
            "Story Mode menu portrait animation prefix or atlas imagePath mismatch")

    stage = load_json(ROOT / "stages/drowned-dial.json")
    engine_stage_fields = ("directory", "defaultZoom", "isPixelStage", "boyfriend", "girlfriend",
                           "opponent", "hide_girlfriend", "camera_boyfriend", "camera_opponent",
                           "camera_girlfriend", "camera_speed")
    require(all(field in stage for field in engine_stage_fields),
            "drowned-dial.json is missing Psych Engine StageData fields")
    for field in ("boyfriend", "girlfriend", "opponent", "camera_boyfriend", "camera_opponent", "camera_girlfriend"):
        require(isinstance(stage[field], list) and len(stage[field]) == 2,
                f"Stage position must be a 2-number array: {field}")
    stage_script = ROOT / "stages/drowned-dial.lua"
    require(stage_script.is_file(), "Stage Lua script missing")
    lua = stage_script.read_text(encoding="utf-8")
    layer_calls = re.findall(r'addLayer\(\s*"([^"]+)"\s*,\s*"([^"]+)"', lua)
    require(layer_calls, "No addLayer calls found in Drowned Dial Lua")
    for tag, asset in layer_calls:
        image = ROOT / "images" / f"{asset}.png"
        require(image.is_file(), f"Lua layer {tag} points to missing image: {image.relative_to(ROOT)}")
        require(png_size(image) == (2048, 1080), f"Stage layer canvas mismatch: {image.relative_to(ROOT)}")

    week = load_json(ROOT / "weeks/weekMoonwake.json")
    listed_weeks = [line.strip() for line in (ROOT / "weeks/weekList.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
    require("weekMoonwake" in listed_weeks, "weekMoonwake is not registered in weeks/weekList.txt")
    require({"freeplayColor", "hiddenUntilUnlocked", "difficulties"}.issubset(week),
            "weekMoonwake.json is missing standard WeekData optional fields")
    require(len(week.get("songs", [])) == 3, "Dead Air week should contain all three songs")
    background = week.get("weekBackground", "")
    week_background = ROOT / "images/menubackgrounds" / f"menu_{background}.png"
    require(week_background.is_file(), f"Story Mode week background missing: {week_background.relative_to(ROOT)}")
    require(png_size(week_background)[0] >= 640 and png_size(week_background)[1] >= 360,
            "Story Mode week background is unexpectedly small")

    checked_songs = 0
    for entry in week["songs"]:
        title, opponent = entry[0], entry[1]
        song_slug = slug(title)
        chart_path = ROOT / "data" / song_slug / f"{song_slug}.json"
        chart = load_json(chart_path).get("song", {})
        require(chart.get("song") == title, f"Week/chart title mismatch: {title}")
        require(chart.get("player2") == opponent == "morrow", f"Opponent mismatch: {title}")
        require(chart.get("stage") == "drowned-dial", f"Stage name mismatch in chart: {title}")
        require(chart.get("needsVoices") is True, f"Chart should load Voices.ogg: {title}")
        bpm = float(chart.get("bpm", 0))
        sections = chart.get("notes", [])
        require(bpm > 0 and sections, f"Chart BPM/sections missing: {title}")
        step_ms = 60_000.0 / bpm / 4.0
        for index, section in enumerate(sections):
            must_hit = bool(section.get("mustHitSection"))
            require(must_hit == (index % 2 == 1), f"Expected alternating opponent/player sections: {title}")
            section_start = index * 4 * 60_000.0 / bpm
            for note in section.get("sectionNotes", []):
                require(len(note) >= 4, f"Malformed note tuple in {title}")
                strum, lane, sustain, _ = note[:4]
                lane = int(lane)
                require(0 <= lane <= 3, f"Expected Psych 0.6.3 direction lane 0..3 in {title}: {lane}")
                relative_steps = (float(strum) - section_start) / step_ms
                require(abs(relative_steps - round(relative_steps)) < 0.01,
                        f"Note is off the 16th grid in {title}: {strum}ms")
                require(float(sustain) >= 0, f"Negative sustain in {title}")
        folder = ROOT / "songs" / song_slug
        for stem in ("Inst.ogg", "Voices.ogg"):
            audio = folder / stem
            require(audio.is_file() and audio.stat().st_size > 0,
                    f"Missing audio stem for {title}: {audio.relative_to(ROOT)}")
            validate_ogg(audio)
        checked_songs += 1

    print(f"PASS: parsed {len(json_paths)} JSON files; pack/week/menu/character/icon assets; Psych stage JSON/Lua layers;")
    print(f"      weekList/WeekData and {checked_songs} chart/audio pairs (Ogg CRCs, section sides, 16th grids).")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        raise SystemExit(1)
