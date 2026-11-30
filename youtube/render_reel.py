"""Render a ~58-second 9:16 YouTube Shorts '60s All-Character Vinyl Showcase Reel'.

Cycles through all characters in voices.json (~4.6s per voice, RMS-normalized,
with smooth audio fades and live per-character vinyl color/title/waveform switching)
so viewers can audition the entire open-source voice library in a single <60s Short!

Usage:
  .venv/bin/python youtube/render_reel.py
  .venv/bin/python youtube/render_reel.py --target-sec 58
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw

# Reuse styling & helpers from render_short.py
sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_short as rs

TARGET_SR = 24000


def trim_and_clip(audio: np.ndarray, max_sec: float, sr: int = TARGET_SR) -> np.ndarray:
    if audio.size == 0:
        return audio
    # Trim leading near-silence
    peak = float(np.max(np.abs(audio)))
    if peak > 1e-5:
        active = np.where(np.abs(audio) > peak * 0.02)[0]
        if active.size > 0:
            start = max(0, int(active[0]) - int(0.04 * sr))
            end = min(len(audio), int(active[-1]) + int(0.08 * sr))
            audio = audio[start:end]

    max_len = int(max_sec * sr)
    if len(audio) > max_len:
        audio = audio[:max_len].copy()
        # Smooth 120ms fade-out at clip boundary
        fade_n = min(int(0.12 * sr), len(audio))
        audio[-fade_n:] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)

    # Gentle 25ms fade-in
    fin = min(int(0.025 * sr), len(audio))
    audio[:fin] *= np.linspace(0.0, 1.0, fin, dtype=np.float32)

    # Match loudness across engines
    rms = float(np.sqrt(np.mean(audio**2)))
    if rms > 1e-5:
        audio = audio * (0.12 / rms)
    return np.clip(audio, -0.95, 0.95).astype(np.float32)


def build_reel_slide(idx: int, total: int, name: str, cfg: dict, accent: tuple[int, int, int]) -> Image.Image:
    """Build per-character static slide for the 60s showcase reel."""
    yy, xx = np.mgrid[0 : rs.HEIGHT, 0 : rs.WIDTH]
    cx, cy = rs.WIDTH / 2.0, 690.0
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    glow = np.clip(1.0 - dist / 680.0, 0.0, 1.0) ** 2.2 * 0.17

    arr = np.zeros((rs.HEIGHT, rs.WIDTH, 3), dtype=np.float32)
    for c in range(3):
        arr[:, :, c] = rs.BG_COLOR[c] * (1.0 - glow) + accent[c] * glow
    rng = np.random.default_rng(seed=idx * 131 + 7)
    arr = np.clip(arr + rng.normal(0.0, 1.7, size=(rs.HEIGHT, rs.WIDTH, 1)).astype(np.float32), 0, 255).astype(np.uint8)

    base = Image.fromarray(arr, mode="RGB")
    draw = ImageDraw.Draw(base)

    f_header = rs.load_font(25, bold=True)
    f_badge = rs.load_font(21, bold=True)
    f_banner = rs.load_font(26, bold=True)
    f_title = rs.load_font(78, bold=True)
    f_meta = rs.load_font(27, bold=False)
    f_quote = rs.load_font(33, bold=False)
    f_footer = rs.load_font(23, bold=False)

    # Top bar
    top_y = 104
    draw.text((84, top_y), f"60S 全角色試聽合輯  ·  {idx:02d} / {total:02d}", font=f_header, fill=rs.TEXT_MUTED)

    eng = cfg.get("engine", "")
    if "breeze" in eng:
        engine_label = "BREEZE-TTS-2 · 台灣腔"
    elif "voxcpm" in eng:
        engine_label = "VOXCPM2 · 自然口語"
    elif "qwen3" in eng:
        engine_label = "QWEN3-TTS · 原創"
    else:
        engine_label = "EDGE-TTS · 雲端"
    badge_w = int(draw.textlength(engine_label, font=f_badge)) + 36
    badge_x1 = rs.WIDTH - 84
    badge_x0 = badge_x1 - badge_w
    draw.rounded_rectangle((badge_x0, top_y - 6, badge_x1, top_y + 36), radius=21, outline=accent, width=2)
    draw.text((badge_x0 + 18, top_y + 4), engine_label, font=f_badge, fill=accent)

    draw.line((84, top_y + 56, rs.WIDTH - 84, top_y + 56), fill=(46, 46, 52), width=1)

    # Subtitle banner above vinyl
    sub_banner = "60 秒聽完 12 款免費開源中文 AI 聲線（附口音標示）"
    sb_w = draw.textlength(sub_banner, font=f_banner)
    draw.text(((rs.WIDTH - sb_w) / 2, 212), sub_banner, font=f_banner, fill=rs.TEXT_PRIMARY)

    # Minimal tonearm
    arm_base = (850, 420)
    arm_tip = (745, 725)
    draw.ellipse((arm_base[0] - 24, arm_base[1] - 24, arm_base[0] + 24, arm_base[1] + 24), fill=(32, 32, 36), outline=(72, 72, 78), width=2)
    draw.line((arm_base, arm_tip), fill=(110, 108, 104), width=5)
    draw.ellipse((arm_tip[0] - 7, arm_tip[1] - 7, arm_tip[0] + 7, arm_tip[1] + 7), fill=accent)

    # Character name
    title_y = 1025
    title_w = draw.textlength(name, font=f_title)
    draw.text(((rs.WIDTH - title_w) / 2, title_y), name, font=f_title, fill=rs.TEXT_PRIMARY)

    # Tag + Region pill line
    tag = cfg.get("tag", "原創")
    region = cfg.get("region", "華語")
    meta_str = f"#{tag}   ·   {region}"
    meta_w = draw.textlength(meta_str, font=f_meta)
    draw.text(((rs.WIDTH - meta_w) / 2, title_y + 98), meta_str, font=f_meta, fill=accent)

    # Quote
    quote = cfg.get("sample_text") or cfg.get("description", "")
    lines = rs.wrap_cjk_text(draw, f"「{quote}」", f_quote, max_width=860)[:3]
    quote_y = 1440
    for idx_line, line in enumerate(lines):
        lw = draw.textlength(line, font=f_quote)
        draw.text(((rs.WIDTH - lw) / 2, quote_y + idx_line * 54), line, font=f_quote, fill=rs.TEXT_MUTED)

    # Footer
    footer_y = 1776
    footer_text = "全部免費開源 · GitHub 搜尋 chenhan20/voice-studio · 歡迎發 PR"
    fw = draw.textlength(footer_text, font=f_footer)
    draw.text(((rs.WIDTH - fw) / 2, footer_y), footer_text, font=f_footer, fill=rs.TEXT_SUBTLE)

    return base


def render_60s_reel(target_sec: float = 57.5, gap_sec: float = 0.16) -> Path:
    voices: dict[str, dict] = json.loads(rs.VOICES_FILE.read_text(encoding="utf-8"))
    items = list(voices.items())
    total = len(items)
    per_voice_max = max(2.5, (target_sec - gap_sec * (total - 1)) / total)
    gap_samples = np.zeros(int(gap_sec * TARGET_SR), dtype=np.float32)

    segments: list[dict] = []
    audio_chunks: list[np.ndarray] = []
    cursor_sec = 0.0

    for idx, (name, cfg) in enumerate(items, start=1):
        audio_path = rs.find_sample_audio(name)
        if not audio_path:
            raise FileNotFoundError(f"找不到角色「{name}」試聽檔")
        raw = rs.decode_audio_mono(audio_path, sr=TARGET_SR)
        clip = trim_and_clip(raw, max_sec=per_voice_max, sr=TARGET_SR)
        dur = len(clip) / TARGET_SR
        accent = rs.hex_to_rgb(cfg.get("accent", "#E07A5F"))
        segments.append(
            {
                "idx": idx,
                "name": name,
                "cfg": cfg,
                "accent": accent,
                "start_sec": cursor_sec,
                "end_sec": cursor_sec + dur + (gap_sec if idx < total else 0.0),
                "base": build_reel_slide(idx, total, name, cfg, accent),
                "vinyl": rs.create_vinyl_sprite(560, accent),
            }
        )
        audio_chunks.append(clip)
        cursor_sec += dur
        if idx < total:
            audio_chunks.append(gap_samples)
            cursor_sec += gap_sec

    full_audio = np.concatenate(audio_chunks)
    total_dur = len(full_audio) / TARGET_SR
    total_frames = max(1, int(math.ceil(total_dur * rs.FPS)))
    bars = rs.compute_bar_envelope(full_audio, TARGET_SR, total_frames, num_bars=36)

    rs.OUT_VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    out_mp4 = rs.OUT_VIDEO_DIR / "00_全角色60秒試聽合輯.mp4"

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=True) as tmp_wav:
        sf.write(tmp_wav.name, full_audio, TARGET_SR)
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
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
            tmp_wav.name,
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

        vinyl_cx, vinyl_cy = rs.WIDTH // 2, 690
        wave_y_center = 1315
        bar_count = bars.shape[1]
        bar_w, bar_gap = 10, 12
        total_wave_w = bar_count * bar_w + (bar_count - 1) * bar_gap
        wave_x0 = (rs.WIDTH - total_wave_w) // 2
        bar_x0, bar_x1, bar_y = 84, rs.WIDTH - 84, 1732
        bar_span = bar_x1 - bar_x0

        seg_i = 0
        try:
            for f in range(total_frames):
                t = f / rs.FPS
                while seg_i + 1 < len(segments) and t >= segments[seg_i]["end_sec"]:
                    seg_i += 1
                seg = segments[seg_i]
                accent = seg["accent"]

                frame = seg["base"].copy()
                angle = -t * 42.0
                rot = seg["vinyl"].rotate(angle, resample=Image.Resampling.BILINEAR)
                frame.paste(rot, (vinyl_cx - rot.width // 2, vinyl_cy - rot.height // 2), rot)

                draw = ImageDraw.Draw(frame)
                row = bars[f]
                for b in range(bar_count):
                    h = int(12 + row[b] * 116)
                    x0 = wave_x0 + b * (bar_w + bar_gap)
                    y0 = wave_y_center - h // 2
                    y1 = wave_y_center + h // 2
                    color = accent if row[b] > 0.48 else rs.TEXT_PRIMARY
                    draw.rounded_rectangle((x0, y0, x0 + bar_w, y1), radius=5, fill=color)

                # Segmented progress bar with chapter tick marks
                prog = f / max(1, total_frames - 1)
                draw.line((bar_x0, bar_y, bar_x1, bar_y), fill=(48, 48, 54), width=5)
                draw.line((bar_x0, bar_y, int(bar_x0 + bar_span * prog), bar_y), fill=accent, width=5)
                for s in segments[1:]:
                    tx = int(bar_x0 + bar_span * (s["start_sec"] / total_dur))
                    draw.line((tx, bar_y - 5, tx, bar_y + 5), fill=rs.BG_COLOR, width=2)

                proc.stdin.write(frame.tobytes())
        finally:
            proc.stdin.close()
            ret = proc.wait()
            if ret != 0:
                raise RuntimeError(f"ffmpeg 編碼失敗 (exit={ret})")

    # Write upload metadata JSON with full timestamp chapters!
    rs.META_DIR.mkdir(parents=True, exist_ok=True)
    chapter_lines = []
    for s in segments:
        mm, ss = divmod(int(s["start_sec"]), 60)
        chapter_lines.append(f"{mm:02d}:{ss:02d} #{s['idx']:02d} {s['name']}（{s['cfg'].get('region', '')}）")

    meta = {
        "index": 0,
        "character": "全角色60秒試聽合輯",
        "video_path": str(out_mp4.relative_to(rs.ROOT_DIR)),
        "duration_sec": round(total_dur, 2),
        "title": f"【60秒一次聽完】{total} 款免費開源中文 AI 配音角色大集合！（含台灣腔 Breeze-TTS-2）#Shorts",
        "description": (
            f"🎧 60 秒帶你一次試聽 voice-studio 全系列 {total} 款免費開源中文 AI 配音角色！\n"
            f"收錄聯發科純正台灣腔 Breeze-TTS-2、面壁 VoxCPM2、Qwen3-TTS VoiceDesign 與 Edge-TTS，全都清楚標示口音，直接下載配去你的影片與背景音樂！\n\n"
            f"⏱️ 角色時間軸：\n"
            + "\n".join(chapter_lines)
            + "\n\n---\n"
            + "🌐 線上黑膠試聽館：https://chenhan20.github.io/voice-studio/\n"
            + "💻 GitHub 開源免費下載＆發 PR 投稿：https://github.com/chenhan20/voice-studio\n"
            + "#Shorts #AI配音 #中文TTS #台灣腔TTS #BreezeTTS2 #VoxCPM2 #Qwen3TTS #免費配音 #聲音黑膠館"
        ),
        "tags": [
            "Shorts",
            "AI配音",
            "中文TTS",
            "台灣腔TTS",
            "BreezeTTS2",
            "VoxCPM2",
            "Qwen3TTS",
            "EdgeTTS",
            "免費配音",
            "聲音黑膠館",
            "VoiceStudio",
        ],
        "category_id": "22",
    }
    (rs.META_DIR / "00_全角色60秒試聽合輯.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"[reel] 已輸出 60 秒全角色試聽合輯：{out_mp4} ({total_dur:.1f}s, {total} 位角色)")
    return out_mp4


def main() -> None:
    parser = argparse.ArgumentParser(description="Render 60s all-character YouTube Shorts showcase reel")
    parser.add_argument("--target-sec", type=float, default=57.5, help="目標總秒數（預設 57.5 秒，確保符合 60 秒內 Shorts）")
    args = parser.parse_args()
    render_60s_reel(target_sec=args.target_sec)


if __name__ == "__main__":
    main()
