#!/usr/bin/env python3
"""Deterministically generate MOONWAKE demo songs, Psych Engine charts, and week data.

Requires numpy and imageio-ffmpeg (scripts/requirements-music.txt). The generated
vocal phrases are chart-aligned. Point --soundfont (or MOONWAKE_SOUNDFONT) at a
local BF SF2 and install FluidSynth to render them from that soundfont. Without
those inputs, the legacy wordless synth demo is rendered as an explicit fallback.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SAMPLE_RATE = 22_050
BARS = 32

TRACKS = [
    {
        "title": "Tidebound", "slug": "tidebound", "bpm": 112, "seed": 1701,
        "feel": "nocturnal swing", "key": "D minor", "style": "swing",
        "progression": [[50, 53, 57, 60], [46, 50, 53, 57], [41, 45, 48, 52], [48, 52, 55, 62]],
        "melody_steps": [0, 3, 4, 7, 8, 11, 12, 15],
        "chart_steps": [0, 3, 4, 7, 8, 11, 12, 15],
        "melody_tones": [0, 2, 1, 3, 2, 1, 0, 2],
        "vowel": "oo",
    },
    {
        "title": "Static Bloom", "slug": "static-bloom", "bpm": 136, "seed": 2903,
        "feel": "warped signal / broken 16ths", "key": "F-sharp minor", "style": "glitch",
        "progression": [[42, 45, 49, 52], [47, 50, 54, 57], [40, 43, 47, 50], [45, 49, 52, 56]],
        "melody_steps": [0, 2, 5, 7, 8, 10, 13, 15],
        "chart_steps": [0, 2, 5, 7, 8, 10, 13, 15],
        "melody_tones": [0, 3, 1, 2, 3, 1, 2, 0],
        "vowel": "ah",
    },
    {
        "title": "Last Transmission", "slug": "last-transmission", "bpm": 96, "seed": 4117,
        "feel": "bittersweet dawn / open half-time", "key": "E minor", "style": "dawn",
        "progression": [[52, 55, 59, 62], [48, 52, 55, 59], [43, 47, 50, 55], [50, 54, 57, 62]],
        "melody_steps": [0, 4, 8, 12],
        "chart_steps": [0, 4, 8, 12],
        "melody_tones": [0, 2, 3, 1],
        "vowel": "oh",
    },
]


def midi_hz(note: int) -> float:
    return 440.0 * 2.0 ** ((note - 69) / 12.0)


def equal_power_pan(pan: float) -> tuple[float, float]:
    angle = (max(-1.0, min(1.0, pan)) + 1.0) * math.pi / 4.0
    return math.cos(angle), math.sin(angle)


def add_tone(buffer: np.ndarray, start: float, duration: float, note: int, *,
             style: str, kind: str, gain: float, pan: float = 0.0) -> None:
    start_frame = max(0, int(round(start * SAMPLE_RATE)))
    count = min(int(round(duration * SAMPLE_RATE)), buffer.shape[0] - start_frame)
    if count <= 0:
        return
    t = np.arange(count, dtype=np.float32) / SAMPLE_RATE
    f = midi_hz(note)
    phase = (2.0 * np.pi * f * t).astype(np.float32)
    if style == "glitch":
        wobble = np.sin(2.0 * np.pi * (5.2 if kind == "voice" else 7.0) * t) * (0.025 if kind == "voice" else 0.012)
        p = phase + (2.0 * np.pi * f * wobble * t)
        if kind == "pad":
            signal = (np.sin(p) + 0.32 * np.sin(2 * p) + 0.16 * np.sin(3 * p)) / 1.48
        elif kind == "bass":
            signal = np.sin(p) + 0.2 * np.sin(2 * p)
        elif kind == "voice":
            signal = np.sin(p) + 0.5 * np.sin(2 * p) + 0.21 * np.sin(3 * p) + 0.1 * np.sin(5 * p)
            signal = np.round(signal * 12.0) / 12.0
        else:
            signal = np.sin(p) + 0.3 * np.sin(2 * p)
        gate_rate = 11.0 if kind == "voice" else 17.0
        gate = (np.sin(2 * np.pi * gate_rate * t) > (-0.28 if kind == "voice" else -0.05)).astype(np.float32)
        signal = signal * (0.68 + 0.32 * gate)
    elif kind == "pad":
        signal = (np.sin(phase) + 0.28 * np.sin(2 * phase) + 0.08 * np.sin(3 * phase)) / 1.36
        signal *= 1.0 + 0.018 * np.sin(2 * np.pi * 0.7 * t)
    elif kind == "bass":
        signal = np.sin(phase) + 0.28 * np.sin(2 * phase) + 0.08 * np.sin(3 * phase)
    elif kind == "lead":
        signal = (np.sin(phase) + 0.2 * np.sin(2 * phase) + 0.08 * np.sin(4 * phase)) / 1.28
        signal *= 1.0 + 0.025 * np.sin(2 * np.pi * 4.5 * t)
    else:  # wordless synthetic vowel with a stable fundamental and formant-like partials
        if style == "dawn":
            signal = np.sin(phase) + 0.48 * np.sin(2 * phase) + 0.21 * np.sin(3 * phase) + 0.09 * np.sin(4 * phase)
        else:
            signal = np.sin(phase) + 0.38 * np.sin(2 * phase) + 0.18 * np.sin(3 * phase) + 0.07 * np.sin(5 * phase)
        signal = signal / 1.7
        signal *= 1.0 + 0.035 * np.sin(2 * np.pi * 5.1 * t)

    attack = min(0.035 if kind in ("bass", "lead") else 0.075, duration * 0.28)
    release = min(0.09 if kind != "pad" else 0.34, duration * 0.45)
    envelope = np.minimum(1.0, t / max(attack, 1e-4))
    envelope *= np.minimum(1.0, np.maximum(0.0, duration - t) / max(release, 1e-4))
    if kind == "lead":
        envelope *= np.exp(-t * (2.4 if style != "dawn" else 1.6))
    elif kind == "voice":
        envelope *= np.exp(-t * 0.7)
    elif kind == "bass":
        envelope *= np.exp(-t * 1.8)
    left, right = equal_power_pan(pan)
    mono = np.asarray(signal * envelope * gain, dtype=np.float32)
    buffer[start_frame:start_frame + count, 0] += mono * left
    buffer[start_frame:start_frame + count, 1] += mono * right


def add_drum(buffer: np.ndarray, start: float, kind: str, gain: float,
             pan: float, rng: np.random.Generator, style: str) -> None:
    duration = {"kick": 0.22, "snare": 0.20, "hat": 0.075, "glitch": 0.12}[kind]
    start_frame = max(0, int(round(start * SAMPLE_RATE)))
    count = min(int(duration * SAMPLE_RATE), buffer.shape[0] - start_frame)
    if count <= 0:
        return
    t = np.arange(count, dtype=np.float32) / SAMPLE_RATE
    if kind == "kick":
        freq = 48.0 + 72.0 * np.exp(-t * 24.0)
        phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE
        signal = np.sin(phase) * np.exp(-t * 18.0)
    else:
        noise = rng.standard_normal(count).astype(np.float32)
        if kind == "hat":
            noise = np.diff(np.r_[np.float32(0), noise])
            signal = noise * np.exp(-t * (60 if style == "glitch" else 46))
        elif kind == "snare":
            tone = np.sin(2.0 * np.pi * (170.0 - 60.0 * t) * t)
            signal = (0.7 * noise + 0.3 * tone) * np.exp(-t * 18.0)
        else:
            signal = noise * np.exp(-t * 24.0)
    left, right = equal_power_pan(pan)
    mono = np.asarray(signal * gain, dtype=np.float32)
    buffer[start_frame:start_frame + count, 0] += mono * left
    buffer[start_frame:start_frame + count, 1] += mono * right


def note_pattern(track: dict, bar: int) -> list[int]:
    base = track["chart_steps"]
    if track["style"] == "swing" and bar % 4 == 3:
        return [0, 3, 6, 8, 11, 14]
    if track["style"] == "glitch" and bar % 4 == 3:
        return [0, 1, 5, 7, 8, 10, 14, 15]
    if track["style"] == "dawn" and bar % 4 == 3:
        return [0, 4, 8, 10, 12]
    return base


def build_chart(track: dict) -> tuple[dict, list[tuple[float, float, int, str]]]:
    bpm = track["bpm"]
    beat_seconds = 60.0 / bpm
    step_ms = 60_000.0 / bpm / 4.0
    sections: list[dict] = []
    vocals: list[tuple[float, float, int, str]] = []
    for bar in range(BARS):
        must_hit = bar % 2 == 1
        notes: list[list[float | int | str]] = []
        steps = note_pattern(track, bar)
        chord = track["progression"][bar % len(track["progression"])]
        for i, step in enumerate(steps):
            lane = (i + bar * 3 + (1 if track["style"] == "glitch" else 0)) % 4
            # Psych 0.6.3 uses 0..3 for the active side and flips ownership
            # only for explicit 4..7 opponent/player crossover notes.
            lane_data = lane
            strum_ms = round((bar * 16 + step) * step_ms, 3)
            sustain = 0.0
            if track["style"] == "dawn" and bar % 8 == 7 and step == 0:
                sustain = round(beat_seconds * 1000.0 * 1.5, 3)
            notes.append([strum_ms, lane_data, sustain, ""])
            singer = "player" if must_hit else "morrow"
            # Voice pitches follow each bar's chord; the player sits higher while
            # Morrow answers in a warmer, lower register. Every cue is a chart note.
            midi = chord[(i + bar) % len(chord)] + (12 if singer == "player" else 0)
            if i % 2 == 0:
                duration = (sustain / 1000.0) if sustain else beat_seconds * (0.48 if i in (0, 4) else 0.34)
                vocals.append((strum_ms / 1000.0, max(0.16, duration), midi, singer))
            # Occasional two-note harmony/chord on phrase anchors, kept on the same side.
            if i in (0, 4) and len(steps) >= 6:
                harmony_lane = (lane + 2) % 4
                harmony_data = harmony_lane
                notes.append([strum_ms, harmony_data, 0.0, ""])
                harmony_midi = chord[(i + bar + 2) % len(chord)] + (12 if must_hit else 0)
                vocals.append((strum_ms / 1000.0, beat_seconds * 0.30, harmony_midi, singer))
        notes.sort(key=lambda note: (note[0], note[1]))
        sections.append({
            "sectionNotes": notes,
            "sectionBeats": 4,
            "typeOfSection": 0,
            "mustHitSection": must_hit,
            "gfSection": False,
            "altAnim": False,
            "changeBPM": False,
            "bpm": bpm,
        })
    song = {
        "song": track["title"],
        "notes": sections,
        "events": [],
        "bpm": bpm,
        "needsVoices": True,
        "speed": 1.0,
        "player1": "bf",
        "player2": "morrow",
        "gfVersion": "gf",
        "stage": "drowned-dial",
        "noteStyle": "Normal",
        "validScore": True,
    }
    return song, vocals


def render_instrumental(track: dict, length: float, rng: np.random.Generator) -> np.ndarray:
    buffer = np.zeros((int(math.ceil(length * SAMPLE_RATE)), 2), dtype=np.float32)
    beat = 60.0 / track["bpm"]
    style = track["style"]
    for bar in range(BARS):
        start = bar * 4.0 * beat
        chord = track["progression"][bar % len(track["progression"])]
        energy = 0.78 if bar < 4 else (0.88 if bar >= 28 else 1.0)
        # Wide, sustained harmony gives the song a recognizable harmonic bed.
        pad_duration = 3.82 * beat
        for j, midi in enumerate(chord):
            add_tone(buffer, start, pad_duration, midi + 12, style=style, kind="pad",
                     gain=0.045 * energy, pan=(-0.32 + j * 0.21))
        # Different rhythmic vocabularies reinforce each song's emotional arc.
        if style == "swing":
            bass_steps = [0, 6, 8, 14]
            lead_steps = [0, 3, 4, 7, 8, 11, 12, 15]
            kick_steps = [0, 8] + ([14] if bar % 4 == 3 else [])
            hat_steps = [0, 4, 8, 12, 3, 11]
        elif style == "glitch":
            bass_steps = [0, 4, 7, 8, 12, 15]
            lead_steps = [0, 2, 5, 7, 8, 10, 13, 15]
            kick_steps = [0, 6, 8, 11] + ([14] if bar % 2 else [])
            hat_steps = list(range(0, 16, 2))
        else:
            bass_steps = [0, 8, 12]
            lead_steps = [0, 4, 8, 12]
            kick_steps = [0, 8]
            hat_steps = [4, 12] + ([14] if bar % 4 == 3 else [])
        for step in bass_steps:
            root = chord[0] - 12
            add_tone(buffer, start + step * beat / 4, 0.31 * beat, root,
                     style=style, kind="bass", gain=0.14 * energy, pan=0.0)
        for n, step in enumerate(lead_steps):
            tone = track["melody_tones"][n % len(track["melody_tones"])]
            midi = chord[tone % 4] + 12
            duration = (0.43 if style == "dawn" else 0.30) * beat
            if style == "swing" and step % 4 == 3:
                duration *= 0.72
            add_tone(buffer, start + step * beat / 4, duration, midi,
                     style=style, kind="lead", gain=(0.095 if style == "dawn" else 0.082) * energy,
                     pan=(-0.18 if n % 2 == 0 else 0.18))
        # Kick/snare backbeat, with lighter brushed hats or deliberately broken noise.
        for step in kick_steps:
            add_drum(buffer, start + step * beat / 4, "kick", 0.28 * energy, 0, rng, style)
        for step in (4, 12):
            add_drum(buffer, start + step * beat / 4, "snare", (0.12 if style == "dawn" else 0.15) * energy,
                     -0.04 if step == 4 else 0.04, rng, style)
        for j, step in enumerate(hat_steps):
            add_drum(buffer, start + step * beat / 4, "hat", (0.034 if style == "dawn" else 0.045) * energy,
                     -0.24 if j % 2 == 0 else 0.24, rng, style)
        if style == "glitch" and bar % 4 == 3:
            for step in (13, 14, 15):
                add_drum(buffer, start + step * beat / 4, "glitch", 0.055, 0.1, rng, style)
    peak = float(np.max(np.abs(buffer))) or 1.0
    buffer *= min(1.0, 0.84 / peak)
    return np.tanh(buffer * 1.12).astype(np.float32)


def render_vocals(track: dict, length: float, events: list[tuple[float, float, int, str]]) -> np.ndarray:
    buffer = np.zeros((int(math.ceil(length * SAMPLE_RATE)), 2), dtype=np.float32)
    for start, duration, midi, singer in events:
        note = midi + (12 if singer == "player" else 0)
        pan = 0.24 if singer == "player" else -0.24
        gain = 0.105 if track["style"] == "glitch" else 0.13
        add_tone(buffer, start, duration, note, style=track["style"], kind="voice", gain=gain, pan=pan)
    peak = float(np.max(np.abs(buffer))) or 1.0
    buffer *= min(1.0, 0.58 / peak)
    return np.tanh(buffer * 1.1).astype(np.float32)


def midi_variable_length(value: int) -> bytes:
    value = max(0, int(value))
    encoded = [value & 0x7F]
    value >>= 7
    while value:
        encoded.insert(0, (value & 0x7F) | 0x80)
        value >>= 7
    return bytes(encoded)


def write_vocal_midi(path: Path, track: dict, events: list[tuple[float, float, int, str]],
                     singer: str, bank: int, program: int, length: float) -> None:
    """Write a stable single-channel SMF; beat timing stays tied to chart notes."""
    bpm = track["bpm"]
    ticks_per_beat = 480
    end_tick = round(length * bpm / 60.0 * ticks_per_beat)
    tempo = round(60_000_000 / bpm)
    scheduled: list[tuple[int, int, bytes]] = [
        (0, -4, b"\xff\x51\x03" + tempo.to_bytes(3, "big")),
        (0, -3, bytes((0xB0, 0, (bank >> 7) & 0x7F))),
        (0, -2, bytes((0xB0, 32, bank & 0x7F))),
        (0, -1, bytes((0xC0, program & 0x7F))),
    ]
    for start, duration, note, actor in events:
        if actor != singer:
            continue
        start_tick = max(0, round(start * bpm / 60.0 * ticks_per_beat))
        stop_tick = max(start_tick + 1, round((start + duration) * bpm / 60.0 * ticks_per_beat))
        velocity = 86 if singer == "player" else 78
        scheduled.append((start_tick, 1, bytes((0x90, note & 0x7F, velocity))))
        scheduled.append((stop_tick, 0, bytes((0x80, note & 0x7F, 0))))
    scheduled.sort(key=lambda event: (event[0], event[1], event[2]))

    body = bytearray()
    previous_tick = 0
    for tick, _, message in scheduled:
        body.extend(midi_variable_length(tick - previous_tick))
        body.extend(message)
        previous_tick = tick
    final_tick = max(end_tick, previous_tick)
    body.extend(midi_variable_length(final_tick - previous_tick))
    body.extend(b"\xff\x2f\x00")
    track_chunk = b"MTrk" + struct.pack(">I", len(body)) + body
    header = b"MThd" + struct.pack(">IHHH", 6, 0, 1, ticks_per_beat)
    path.write_bytes(header + track_chunk)


def read_stereo_wav(path: Path, frames: int) -> np.ndarray:
    with wave.open(str(path), "rb") as wav:
        channels, sample_width, sample_rate = wav.getnchannels(), wav.getsampwidth(), wav.getframerate()
        if sample_width != 2 or sample_rate != SAMPLE_RATE or channels not in (1, 2):
            raise ValueError(f"FluidSynth must render 16-bit mono/stereo at {SAMPLE_RATE} Hz: {path}")
        raw = wav.readframes(wav.getnframes())
    samples = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    samples = samples.reshape((-1, channels))
    if channels == 1:
        samples = np.repeat(samples, 2, axis=1)
    result = np.zeros((frames, 2), dtype=np.float32)
    count = min(frames, len(samples))
    result[:count] = samples[:count]
    return result


def render_soundfont_vocals(track: dict, length: float,
                            events: list[tuple[float, float, int, str]],
                            soundfont: Path, fluidsynth: str, temporary_dir: Path,
                            bf_bank: int, bf_program: int,
                            morrow_bank: int, morrow_program: int) -> np.ndarray:
    frames = int(math.ceil(length * SAMPLE_RATE))
    mixed = np.zeros((frames, 2), dtype=np.float32)
    for singer, bank, program, pan, gain in (
        ("player", bf_bank, bf_program, 0.20, 0.90),
        ("morrow", morrow_bank, morrow_program, -0.20, 0.86),
    ):
        midi_path = temporary_dir / f"{singer}.mid"
        wav_path = temporary_dir / f"{singer}.wav"
        write_vocal_midi(midi_path, track, events, singer, bank, program, length)
        command = [fluidsynth, "-ni", "-q", "-R", "-C", "-r", str(SAMPLE_RATE),
                   "-g", "0.72", "-F", str(wav_path), "-T", "wav", str(soundfont), str(midi_path)]
        try:
            subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                           env={**os.environ, "LC_ALL": "C", "TZ": "UTC"})
        except subprocess.CalledProcessError as exc:
            detail = exc.stderr.decode("utf-8", errors="replace").strip()[-1200:]
            raise RuntimeError(f"FluidSynth failed for {singer}: {detail or 'no diagnostic output'}") from exc
        if not wav_path.is_file():
            raise RuntimeError("FluidSynth completed without writing its requested WAV output")
        actor_audio = read_stereo_wav(wav_path, frames)
        left, right = equal_power_pan(pan)
        mixed[:, 0] += actor_audio[:, 0] * (left * gain)
        mixed[:, 1] += actor_audio[:, 1] * (right * gain)
    peak = float(np.max(np.abs(mixed))) or 1.0
    mixed *= min(1.0, 0.58 / peak)
    return np.tanh(mixed * 1.1).astype(np.float32)


def ogg_crc_table() -> list[int]:
    table = []
    for value in range(256):
        crc = value << 24
        for _ in range(8):
            crc = ((crc << 1) ^ 0x04C11DB7) & 0xFFFFFFFF if crc & 0x80000000 else (crc << 1) & 0xFFFFFFFF
        table.append(crc)
    return table


OGG_CRC_TABLE = ogg_crc_table()


def canonicalize_ogg(path: Path) -> None:
    """Fix Ogg page serials and CRCs so repeated Vorbis encodes are byte-identical."""
    data = bytearray(path.read_bytes())
    serial = int.from_bytes(hashlib.sha256(path.relative_to(ROOT).as_posix().encode()).digest()[:4], "little")
    offset = 0
    while offset < len(data):
        if data[offset:offset + 4] != b"OggS" or offset + 27 > len(data):
            raise ValueError(f"Malformed Ogg page in {path} at byte {offset}")
        segment_count = data[offset + 26]
        header_end = offset + 27 + segment_count
        if header_end > len(data):
            raise ValueError(f"Truncated Ogg segment table in {path}")
        page_end = header_end + sum(data[offset + 27:header_end])
        if page_end > len(data):
            raise ValueError(f"Truncated Ogg page body in {path}")
        data[offset + 14:offset + 18] = struct.pack("<I", serial)
        data[offset + 22:offset + 26] = b"\0\0\0\0"
        crc = 0
        for byte in data[offset:page_end]:
            crc = ((crc << 8) & 0xFFFFFFFF) ^ OGG_CRC_TABLE[((crc >> 24) ^ byte) & 0xFF]
        data[offset + 22:offset + 26] = struct.pack("<I", crc)
        offset = page_end
    path.write_bytes(data)


def write_ogg(samples: np.ndarray, destination: Path, temporary_dir: Path) -> None:
    pcm16 = np.clip(samples * 32767.0, -32768, 32767).astype("<i2", copy=False)
    wav_path = temporary_dir / (destination.stem + ".wav")
    with wave.open(str(wav_path), "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(pcm16.tobytes())
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([
        ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(wav_path), "-vn", "-map_metadata", "-1", "-c:a", "libvorbis",
        "-q:a", "4", "-ar", str(SAMPLE_RATE), "-ac", "2", str(destination),
    ], check=True)
    canonicalize_ogg(destination)


def write_chart(track: dict, song: dict) -> Path:
    folder = ROOT / "data" / track["slug"]
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{track['slug']}.json"
    path.write_text(json.dumps({"song": song}, indent=2) + "\n", encoding="utf-8")
    return path


def write_week() -> None:
    weeks = ROOT / "weeks"
    weeks.mkdir(exist_ok=True)
    week = {
        "songs": [[track["title"], "morrow", [75, 202, 190]] for track in TRACKS],
        "weekCharacters": ["morrow", "bf", "gf"],
        "weekBackground": "drowned-dial",
        "storyName": "MOONWAKE",
        "weekBefore": "",
        "weekName": "Dead Air",
        "freeplayColor": [75, 202, 190],
        "startUnlocked": True,
        "hiddenUntilUnlocked": False,
        "hideStoryMode": False,
        "hideFreeplay": False,
        "difficulties": "",
    }
    (weeks / "weekMoonwake.json").write_text(json.dumps(week, indent=2) + "\n", encoding="utf-8")
    (weeks / "weekList.txt").write_text("weekMoonwake\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--soundfont", type=Path, default=Path(os.environ["MOONWAKE_SOUNDFONT"])
                        if os.environ.get("MOONWAKE_SOUNDFONT") else None,
                        help="Local SF2/SF3 path (or set MOONWAKE_SOUNDFONT); never copied into the repo")
    parser.add_argument("--fluidsynth", default=os.environ.get("FLUIDSYNTH_BIN") or shutil.which("fluidsynth"),
                        help="FluidSynth executable (or set FLUIDSYNTH_BIN)")
    parser.add_argument("--bf-bank", type=int, default=int(os.environ.get("MOONWAKE_BF_BANK", "0")))
    parser.add_argument("--bf-program", type=int, default=int(os.environ.get("MOONWAKE_BF_PROGRAM", "53")))
    parser.add_argument("--morrow-bank", type=int, default=int(os.environ.get("MOONWAKE_MORROW_BANK", "0")))
    parser.add_argument("--morrow-program", type=int, default=int(os.environ.get("MOONWAKE_MORROW_PROGRAM", "54")))
    args = parser.parse_args()
    for label, bank in (("BF", args.bf_bank), ("Morrow", args.morrow_bank)):
        if not 0 <= bank <= 16383:
            parser.error(f"{label} bank must be 0..16383")
    for label, program in (("BF", args.bf_program), ("Morrow", args.morrow_program)):
        if not 0 <= program <= 127:
            parser.error(f"{label} program must be 0..127 (General MIDI zero-based)")
    soundfont = args.soundfont.expanduser().resolve() if args.soundfont else None
    if soundfont is not None and not soundfont.is_file():
        parser.error(f"Soundfont is not a readable file: {soundfont}")
    if soundfont is not None and not args.fluidsynth:
        parser.error("A soundfont was provided, but FluidSynth was not found; install it or set FLUIDSYNTH_BIN")
    if soundfont is None:
        print("NOTE: no SF2/SF3 provided; rendering wordless synthetic demo vocals. Set MOONWAKE_SOUNDFONT to use the BF soundfont.", file=sys.stderr)

    generated: list[tuple[dict, Path, Path, Path]] = []
    with tempfile.TemporaryDirectory(prefix="moonwake-audio-") as temp:
        temp_path = Path(temp)
        for track in TRACKS:
            song, vocal_events = build_chart(track)
            beat_length = 60.0 / track["bpm"]
            duration = BARS * 4 * beat_length
            song_temp = temp_path / track["slug"]
            song_temp.mkdir(parents=True, exist_ok=True)
            folder = ROOT / "songs" / track["slug"]
            folder.mkdir(parents=True, exist_ok=True)
            rng = np.random.default_rng(track["seed"])
            instrumental = render_instrumental(track, duration, rng)
            voices = (render_soundfont_vocals(track, duration, vocal_events, soundfont,
                                              args.fluidsynth, song_temp, args.bf_bank,
                                              args.bf_program, args.morrow_bank,
                                              args.morrow_program)
                      if soundfont is not None else render_vocals(track, duration, vocal_events))
            inst_path, voices_path = folder / "Inst.ogg", folder / "Voices.ogg"
            write_ogg(instrumental, inst_path, song_temp)
            write_ogg(voices, voices_path, song_temp)
            chart_path = write_chart(track, song)
            generated.append((track, inst_path, voices_path, chart_path))
    write_week()
    for track, inst, voices, chart in generated:
        seconds = BARS * 4 * 60 / track["bpm"]
        print(f"{track['title']}: {track['bpm']} BPM, {BARS} bars, {seconds:.1f}s; {inst.relative_to(ROOT)}, {voices.relative_to(ROOT)}, {chart.relative_to(ROOT)}")
    if soundfont is not None:
        print(f"Rendered chart-aligned vocal parts with {soundfont.name}; BF program {args.bf_bank}:{args.bf_program}, Morrow program {args.morrow_bank}:{args.morrow_program}.")


if __name__ == "__main__":
    main()
