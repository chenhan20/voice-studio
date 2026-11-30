"""Render a multi-character dialogue (.wav + .srt from dialogue.py) into a fun, lively 9:16 YouTube Short.

Features:
  - Live Podcast / Discord-style character roster showing all speakers at once:
    the currently speaking character lights up, glows, and pulses with real-time voice energy!
  - Spinning minimalist vinyl disc tinted with the active speaker's accent color
  - Live scrolling group-chat speech bubbles with crisp, punchy Chinese subtitles
  - Optional --speed (e.g. 1.08) to tighten banter pacing and stay under 60s

Usage:
  .venv/bin/python youtube/render_dialogue.py output/battle_11_14.wav output/battle_11_14.srt \
    --title "4 位台灣腔 AI 角色搶主角大亂鬥！" --speed 1.08 --out output/youtube/battle_11_14.mp4
"""

from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_short as rs

SPEAKER_LINE_RE = re.compile(r"^\[([^\]]+)\]\s*(.+)$")


def build_base_backdrop(banner_title: str, accent: tuple[int, int, int], seed: int) -> Image.Image:
    yy, xx = np.mgrid[0 : rs.HEIGHT, 0 : rs.WIDTH]
    cx, cy = rs.WIDTH / 2.0, 620.0
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    glow = np.clip(1.0 - dist / 740.0, 0.0, 1.0) ** 2.1 * 0.20

    arr = np.zeros((rs.HEIGHT, rs.WIDTH, 3), dtype=np.float32)
    for c in range(3):
        arr[:, :, c] = rs.BG_COLOR[c] * (1.0 - glow) + accent[c] * glow
    rng = np.random.default_rng(seed=seed)
    arr = np.clip(arr + rng.normal(0.0, 1.6, size=(rs.HEIGHT, rs.WIDTH, 1)).astype(np.float32), 0, 255).astype(np.uint8)

    base = Image.fromarray(arr, mode="RGB")
    draw = ImageDraw.Draw(base)

    f_header = rs.load_font(24, bold=True)
    f_banner = rs.load_font(34, bold=True)
    f_footer = rs.load_font(22, bold=False)

    draw.text((76, 92), "VOICE STUDIO  ·  AI 角色配音小劇場", font=f_header, fill=rs.TEXT_MUTED)
    draw.line((76, 138, rs.WIDTH - 76, 138), fill=(46, 46, 52), width=1)

    bw = draw.textlength(banner_title, font=f_banner)
    draw.text(((rs.WIDTH - bw) / 2, 166), banner_title, font=f_banner, fill=rs.TEXT_PRIMARY)

    footer_text = "全部免費開源 · GitHub 搜尋 chenhan20/voice-studio"
    fw = draw.textlength(footer_text, font=f_footer)
    draw.text(((rs.WIDTH - fw) / 2, 1806), footer_text, font=f_footer, fill=rs.TEXT_SUBTLE)
    return base


def draw_roster_bar(
    draw: ImageDraw.ImageDraw,
    roster: list[tuple[str, tuple[int, int, int]]],
    active_speaker: str,
    energy: float,
    f_avatar: object,
    f_name: object,
) -> None:
    """Draw Discord/Podcast-style 4-speaker live roster pills; active speaker glows & pulses."""
    n = len(roster)
    cy = 310
    margin = 135
    xs = [rs.WIDTH // 2] if n == 1 else [int(margin + i * (rs.WIDTH - 2 * margin) / (n - 1)) for i in range(n)]

    for (spk, col), cx in zip(roster, xs):
        is_active = spk == active_speaker
        r = 56 if is_active else 46
        if is_active:
            # Outer pulsing voice ring
            pulse_r = r + 8 + int(energy * 16)
            draw.ellipse((cx - pulse_r, cy - pulse_r, cx + pulse_r, cy + pulse_r), outline=col, width=4)
            draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col, outline=rs.TEXT_PRIMARY, width=3)
            label_color = rs.TEXT_PRIMARY
            glyph_color = (20, 20, 22)
        else:
            dim_col = tuple(int(c * 0.35) for c in col)
            draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(28, 28, 33), outline=dim_col, width=2)
            label_color = rs.TEXT_SUBTLE
            glyph_color = rs.TEXT_MUTED

        # First 2 chars of speaker name inside badge
        short = spk[:2]
        sw = draw.textlength(short, font=f_avatar)
        draw.text((cx - sw / 2, cy - 16), short, font=f_avatar, fill=glyph_color)

        nw = draw.textlength(spk, font=f_name)
        draw.text((cx - nw / 2, cy + 72), spk, font=f_name, fill=label_color)


def draw_chat_bubble(
    draw: ImageDraw.ImageDraw,
    speaker: str,
    text: str,
    accent: tuple[int, int, int],
    y_top: int,
    f_spk: object,
    f_txt: object,
    is_active: bool = True,
) -> int:
    """Draw a sleek speech bubble card and return its bottom y."""
    box_x0, box_x1 = 76, rs.WIDTH - 76
    pad_x, pad_y = 32, 24
    max_text_w = (box_x1 - box_x0) - pad_x * 2

    lines = rs.wrap_cjk_text(draw, text, f_txt, max_width=max_text_w)[:4]
    line_h = 54 if is_active else 44
    header_h = 40 if is_active else 32
    box_h = pad_y * 2 + header_h + len(lines) * line_h
    y_bot = y_top + box_h

    if is_active:
        fill = (30, 30, 36)
        outline = accent
        border_w = 3
        text_fill = rs.TEXT_PRIMARY
        spk_fill = accent
    else:
        fill = (23, 23, 27)
        outline = (48, 48, 56)
        border_w = 1
        text_fill = (128, 125, 118)
        spk_fill = tuple(int(c * 0.65) for c in accent)

    draw.rounded_rectangle((box_x0, y_top, box_x1, y_bot), radius=24, fill=fill, outline=outline, width=border_w)
    # Left accent stripe inside bubble
    if is_active:
        draw.rounded_rectangle((box_x0 + 12, y_top + 20, box_x0 + 18, y_bot - 20), radius=3, fill=accent)

    tx = box_x0 + pad_x + (6 if is_active else 0)
    draw.text((tx, y_top + pad_y - 2), f"{speaker} 說：", font=f_spk, fill=spk_fill)
    for i, ln in enumerate(lines):
        draw.text((tx, y_top + pad_y + header_h + i * line_h), ln, font=f_txt, fill=text_fill)
    return y_bot


def render_dialogue_short(
    audio_path: Path,
    srt_path: Path,
    banner_title: str,
    out_mp4: Path,
    speed: float = 1.0,
) -> Path:
    voices: dict[str, dict] = json.loads(rs.VOICES_FILE.read_text(encoding="utf-8"))
    raw_caps = rs.parse_srt(srt_path)
    if not raw_caps:
        raise ValueError(f"SRT 字幕檔是空的：{srt_path}")

    parsed: list[tuple[float, float, str, str]] = []
    roster: list[tuple[str, tuple[int, int, int]]] = []
    speaker_assets: dict[str, dict] = {}

    for s0, s1, txt in raw_caps:
        m = SPEAKER_LINE_RE.match(txt)
        if m:
            spk, line_txt = m.group(1).strip(), m.group(2).strip()
        else:
            spk, line_txt = next(iter(voices.keys())), txt
        parsed.append((s0 / speed, s1 / speed, spk, line_txt))
        if spk not in speaker_assets:
            cfg = voices.get(spk, {"engine": "edge-tts", "tag": "角色", "region": "華語", "accent": "#E07A5F"})
            accent = rs.hex_to_rgb(cfg.get("accent", "#E07A5F"))
            roster.append((spk, accent))
            speaker_assets[spk] = {
                "accent": accent,
                "base": build_base_backdrop(banner_title, accent, seed=len(roster) * 53 + 11),
                "vinyl": rs.create_vinyl_sprite(380, accent),
            }

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=True) as tmp_audio:
        audio_input = audio_path
        if abs(speed - 1.0) > 1e-3:
            subprocess.run(
                [ffmpeg, "-y", "-v", "error", "-i", str(audio_path), "-filter:a", f"atempo={speed}", tmp_audio.name],
                check=True,
            )
            audio_input = Path(tmp_audio.name)

        sr = 24000
        samples = rs.decode_audio_mono(audio_input, sr=sr)
        duration = len(samples) / sr
        total_frames = max(1, int(math.ceil(duration * rs.FPS)))
        bars = rs.compute_bar_envelope(samples, sr, total_frames, num_bars=32)

        f_avatar = rs.load_font(28, bold=True)
        f_rname = rs.load_font(22, bold=True)
        f_spk_big = rs.load_font(28, bold=True)
        f_txt_big = rs.load_font(38, bold=True)
        f_spk_prev = rs.load_font(22, bold=True)
        f_txt_prev = rs.load_font(28, bold=False)

        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        cmd = [
            ffmpeg,
            "-y",
            "-v",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{rs.WIDTH}x{rs.HEIGHT}",
            "-r",
            str(rs.FPS),
            "-i",
            "-",
            "-i",
            str(audio_input),
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "20",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ]

        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        assert proc.stdin is not None

        vinyl_cx, vinyl_cy = rs.WIDTH // 2, 650
        wave_y_center = 925
        bar_count = bars.shape[1]
        bar_w, bar_gap = 10, 12
        total_wave_w = bar_count * bar_w + (bar_count - 1) * bar_gap
        wave_x0 = (rs.WIDTH - total_wave_w) // 2
        bar_x0, bar_x1, bar_y = 76, rs.WIDTH - 76, 1766

        active_idx = 0
        try:
            for f in range(total_frames):
                t = f / rs.FPS
                while active_idx + 1 < len(parsed) and t >= parsed[active_idx + 1][0] - 0.05:
                    active_idx += 1
                s0, s1, spk, line_txt = parsed[active_idx]
                asset = speaker_assets[spk]
                accent = asset["accent"]
                row = bars[f]
                energy = float(np.mean(row))

                frame = asset["base"].copy()
                rot = asset["vinyl"].rotate(-t * 48.0, resample=Image.Resampling.BILINEAR)
                frame.paste(rot, (vinyl_cx - rot.width // 2, vinyl_cy - rot.height // 2), rot)

                draw = ImageDraw.Draw(frame)

                # Live 4-speaker roster bar
                draw_roster_bar(draw, roster, spk, energy, f_avatar, f_rname)

                # Audio-reactive waveform
                for b in range(bar_count):
                    h = int(10 + row[b] * 92)
                    x0 = wave_x0 + b * (bar_w + bar_gap)
                    y0 = wave_y_center - h // 2
                    y1 = wave_y_center + h // 2
                    color = accent if row[b] > 0.45 else rs.TEXT_PRIMARY
                    draw.rounded_rectangle((x0, y0, x0 + bar_w, y1), radius=5, fill=color)

                # Previous speaker chat bubble (faded context above) + Current active chat bubble
                cur_y = 1030
                if active_idx > 0:
                    _, _, prev_spk, prev_txt = parsed[active_idx - 1]
                    prev_col = speaker_assets[prev_spk]["accent"]
                    cur_y = draw_chat_bubble(
                        draw, prev_spk, prev_txt, prev_col, cur_y, f_spk_prev, f_txt_prev, is_active=False
                    ) + 24

                draw_chat_bubble(
                    draw, spk, line_txt, accent, cur_y, f_spk_big, f_txt_big, is_active=True
                )

                # Progress bar
                prog = f / max(1, total_frames - 1)
                draw.line((bar_x0, bar_y, bar_x1, bar_y), fill=(48, 48, 54), width=5)
                draw.line((bar_x0, bar_y, int(bar_x0 + (bar_x1 - bar_x0) * prog), bar_y), fill=accent, width=5)

                proc.stdin.write(frame.tobytes())
        finally:
            proc.stdin.close()
            ret = proc.wait()
            if ret != 0:
                raise RuntimeError(f"ffmpeg 編碼失敗 (exit={ret})")

    print(f"[render-dialogue] 完成：{out_mp4} ({duration:.1f}s)")
    return out_mp4


def main() -> None:
    parser = argparse.ArgumentParser(description="Render multi-character dialogue Shorts video")
    parser.add_argument("audio", type=Path, help="dialogue.py 產出的 .wav 路徑")
    parser.add_argument("srt", type=Path, help="dialogue.py 產出的 .srt 路徑")
    parser.add_argument("--title", default="AI 角色配音大亂鬥", help="頂部小劇場標題")
    parser.add_argument("--speed", type=float, default=1.0, help="整體對話加速倍率（例如 1.08 讓節奏更緊湊）")
    parser.add_argument("--out", type=Path, help="輸出 .mp4 路徑")
    args = parser.parse_args()

    out_mp4 = args.out or (rs.OUT_VIDEO_DIR / f"{args.audio.stem}.mp4")
    render_dialogue_short(args.audio, args.srt, args.title, out_mp4, speed=args.speed)


if __name__ == "__main__":
    main()
