"""Render minimalist vinyl/Podcast style 9:16 YouTube Shorts (.mp4) for voice-studio characters.

Usage:
  .venv/bin/python youtube/render_short.py --all
  .venv/bin/python youtube/render_short.py 熱血球評
  .venv/bin/python youtube/render_short.py 熱血球評 --audio output/custom.wav
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT_DIR = Path(__file__).resolve().parent.parent
VOICES_FILE = ROOT_DIR / "voices.json"
SAMPLES_DIR = ROOT_DIR / "samples"
OUT_VIDEO_DIR = ROOT_DIR / "output" / "youtube"
META_DIR = ROOT_DIR / "youtube" / "metadata"

WIDTH = 1080
HEIGHT = 1920
FPS = 30
BG_COLOR = (20, 20, 22)
TEXT_PRIMARY = (244, 241, 222)
TEXT_MUTED = (162, 158, 148)
TEXT_SUBTLE = (108, 105, 98)


def hex_to_rgb(hex_color: str, default: tuple[int, int, int] = (224, 122, 95)) -> tuple[int, int, int]:
    h = hex_color.strip().lstrip("#")
    if len(h) != 6:
        return default
    try:
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    except ValueError:
        return default


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "/System/Library/Fonts/STHeiti Medium.ttc",
            "/System/Library/Fonts/Hiragino Sans GB.ttc",
            "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
            "C:/Windows/Fonts/msjhbd.ttc",
        ]
        if bold
        else [
            "/System/Library/Fonts/STHeiti Light.ttc",
            "/System/Library/Fonts/Hiragino Sans GB.ttc",
            "/System/Library/Fonts/STHeiti Medium.ttc",
            "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
            "C:/Windows/Fonts/msjh.ttc",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def wrap_cjk_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int) -> list[str]:
    lines: list[str] = []
    cur = ""
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        candidate = cur + ch
        if draw.textlength(candidate, font=font) <= max_width:
            cur = candidate
        else:
            if cur:
                lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def find_sample_audio(name: str) -> Path | None:
    for ext in (".wav", ".mp3", ".m4a", ".flac"):
        p = SAMPLES_DIR / f"{name}{ext}"
        if p.is_file():
            return p
    return None


def decode_audio_mono(audio_path: Path, sr: int = 24000) -> np.ndarray:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg,
        "-v",
        "error",
        "-i",
        str(audio_path),
        "-f",
        "f32le",
        "-ac",
        "1",
        "-ar",
        str(sr),
        "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, check=True)
    samples = np.frombuffer(proc.stdout, dtype=np.float32)
    return samples


def compute_bar_envelope(samples: np.ndarray, sr: int, total_frames: int, num_bars: int = 36) -> np.ndarray:
    """Compute smooth audio-reactive spectrum/energy bars per video frame."""
    hop = max(1, int(sr / FPS))
    win = max(hop * 2, 1024)
    half = num_bars // 2
    bars = np.zeros((total_frames, num_bars), dtype=np.float32)
    hann = np.hanning(win).astype(np.float32)

    for i in range(total_frames):
        start = i * hop
        seg = samples[start : start + win]
        if len(seg) < win:
            seg = np.pad(seg, (0, win - len(seg)))
        spec = np.abs(np.fft.rfft(seg * hann))
        # Focus on speech band (~100Hz - 5000Hz)
        lo = max(1, int(100 * win / sr))
        hi = min(len(spec) - 1, int(5000 * win / sr))
        band = spec[lo:hi]
        edges = np.geomspace(1, max(2, len(band)), half + 1).astype(int) - 1
        vals = np.zeros(half, dtype=np.float32)
        for b in range(half):
            a, c = edges[b], max(edges[b] + 1, edges[b + 1])
            vals[b] = float(np.mean(band[a:c])) if a < len(band) else 0.0
        # Symmetric layout: strongest bass/mid toward center
        sym = np.concatenate([vals[::-1], vals])
        bars[i] = sym

    # Normalize & temporal smoothing
    p95 = float(np.percentile(bars, 96)) if bars.size else 1.0
    if p95 > 1e-6:
        bars = np.clip(bars / p95, 0.0, 1.0)
    bars = np.power(bars, 0.72)
    for i in range(1, total_frames):
        bars[i] = 0.55 * bars[i] + 0.45 * bars[i - 1]
    return bars


def create_vinyl_sprite(size: int, accent: tuple[int, int, int]) -> Image.Image:
    """Create a minimalist matte vinyl record sprite with subtle grooves and accent label."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx = cy = size // 2
    r_outer = size // 2 - 8

    # Soft outer rim
    draw.ellipse((cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer), fill=(15, 15, 17, 255), outline=(44, 44, 48, 255), width=3)

    # Subtle matte vinyl grooves
    for r in range(int(r_outer * 0.42), r_outer - 10, 7):
        alpha = 26 if (r % 21 == 0) else 13
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 255, 255, alpha), width=1)

    # Minimalist diagonal light sheen wedges (gives clear visual cue while rotating)
    for start_deg in (28, 208):
        draw.pieslice(
            (cx - r_outer + 6, cy - r_outer + 6, cx + r_outer - 6, cy + r_outer - 6),
            start=start_deg,
            end=start_deg + 24,
            fill=(255, 255, 255, 16),
        )

    # Center label in character's accent color
    r_label = int(r_outer * 0.36)
    draw.ellipse((cx - r_label, cy - r_label, cx + r_label, cy + r_label), fill=(*accent, 255))

    # Inner ring & small notch marker on the label so rotation is subtly legible
    r_inner_ring = int(r_label * 0.78)
    draw.ellipse(
        (cx - r_inner_ring, cy - r_inner_ring, cx + r_inner_ring, cy + r_inner_ring),
        outline=(244, 241, 222, 160),
        width=2,
    )
    # Minimal indicator dot at 12 o'clock on the label
    dot_y = cy - int(r_label * 0.56)
    draw.ellipse((cx - 5, dot_y - 5, cx + 5, dot_y + 5), fill=(244, 241, 222, 230))

    # Center spindle hole
    r_hole = 14
    draw.ellipse((cx - r_hole, cy - r_hole, cx + r_hole, cy + r_hole), fill=(20, 20, 22, 255), outline=(244, 241, 222, 110), width=2)
    return img


def parse_srt(srt_path: Path) -> list[tuple[float, float, str]]:
    """Parse standard .srt into [(start_sec, end_sec, text), ...]."""
    import re

    def to_sec(ts: str) -> float:
        h, m, rest = ts.split(":")
        s, ms = rest.replace(".", ",").split(",")
        return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0

    content = srt_path.read_text(encoding="utf-8").strip()
    entries: list[tuple[float, float, str]] = []
    for block in re.split(r"\r?\n\r?\n", content):
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if len(lines) < 3 or "-->" not in lines[1]:
            continue
        t0, t1 = [p.strip() for p in lines[1].split("-->")]
        entries.append((to_sec(t0), to_sec(t1), " ".join(lines[2:])))
    return entries


def build_static_canvas(
    index: int,
    name: str,
    cfg: dict,
    accent: tuple[int, int, int],
    draw_static_quote: bool = True,
) -> Image.Image:
    """Build static studio background, typography, and layout."""
    # Base charcoal with soft radial accent glow behind the vinyl
    yy, xx = np.mgrid[0:HEIGHT, 0:WIDTH]
    cx, cy = WIDTH / 2.0, 690.0
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    glow = np.clip(1.0 - dist / 680.0, 0.0, 1.0) ** 2.2 * 0.16

    arr = np.zeros((HEIGHT, WIDTH, 3), dtype=np.float32)
    for c in range(3):
        arr[:, :, c] = BG_COLOR[c] * (1.0 - glow) + accent[c] * glow
    # Subtle fine film grain
    rng = np.random.default_rng(seed=index * 97 + 13)
    noise = rng.normal(0.0, 1.8, size=(HEIGHT, WIDTH, 1)).astype(np.float32)
    arr = np.clip(arr + noise, 0, 255).astype(np.uint8)

    base = Image.fromarray(arr, mode="RGB")
    draw = ImageDraw.Draw(base)

    # Fonts
    f_header = load_font(26, bold=True)
    f_badge = load_font(22, bold=True)
    f_title = load_font(78, bold=True)
    f_meta = load_font(28, bold=False)
    f_quote = load_font(34, bold=False)
    f_footer = load_font(24, bold=False)

    # Top studio bar
    top_y = 110
    draw.text((84, top_y), f"VOICE STUDIO  ·  NO. {index:02d}", font=f_header, fill=TEXT_MUTED)

    eng = cfg.get("engine", "")
    if "breeze" in eng:
        engine_label = "BREEZE-TTS-2 · 台灣腔"
    elif "voxcpm" in eng:
        engine_label = "VOXCPM2 · 自然口語"
    elif "qwen3" in eng:
        engine_label = "QWEN3-TTS · 原創聲線"
    else:
        engine_label = "EDGE-TTS · 雲端快出"
    badge_w = int(draw.textlength(engine_label, font=f_badge)) + 40
    badge_x1 = WIDTH - 84
    badge_x0 = badge_x1 - badge_w
    draw.rounded_rectangle((badge_x0, top_y - 6, badge_x1, top_y + 38), radius=22, outline=(*accent,), width=2)
    draw.text((badge_x0 + 20, top_y + 4), engine_label, font=f_badge, fill=accent)

    # Subtle divider line
    draw.line((84, top_y + 58, WIDTH - 84, top_y + 58), fill=(46, 46, 52), width=1)

    # Minimalist tonearm hint on top-right of the vinyl
    arm_base = (850, 420)
    arm_tip = (745, 725)
    draw.ellipse((arm_base[0] - 24, arm_base[1] - 24, arm_base[0] + 24, arm_base[1] + 24), fill=(32, 32, 36), outline=(72, 72, 78), width=2)
    draw.line((arm_base, arm_tip), fill=(110, 108, 104), width=5)
    draw.ellipse((arm_tip[0] - 7, arm_tip[1] - 7, arm_tip[0] + 7, arm_tip[1] + 7), fill=accent)

    # Character title (centered below vinyl)
    title_y = 1030
    title_w = draw.textlength(name, font=f_title)
    draw.text(((WIDTH - title_w) / 2, title_y), name, font=f_title, fill=TEXT_PRIMARY)

    # Tag pill + author credit
    tag = cfg.get("tag", "原創角色")
    author = cfg.get("author", "voice-studio")
    meta_str = f"#{tag}   ·   by @{author}"
    meta_w = draw.textlength(meta_str, font=f_meta)
    draw.text(((WIDTH - meta_w) / 2, title_y + 98), meta_str, font=f_meta, fill=accent)

    # Quote / audition transcript (centered wrapped lines) — skipped when live SRT captions are active
    if draw_static_quote:
        quote = cfg.get("sample_text") or cfg.get("description", "")
        lines = wrap_cjk_text(draw, f"「{quote}」", f_quote, max_width=860)[:4]
        quote_y = 1435
        for idx_line, line in enumerate(lines):
            lw = draw.textlength(line, font=f_quote)
            draw.text(((WIDTH - lw) / 2, quote_y + idx_line * 54), line, font=f_quote, fill=TEXT_MUTED)

    # Footer
    footer_y = 1775
    footer_text = "GitHub 開源中文配音庫 · 歡迎發 PR 投稿你的角色聲線"
    fw = draw.textlength(footer_text, font=f_footer)
    draw.text(((WIDTH - fw) / 2, footer_y), footer_text, font=f_footer, fill=TEXT_SUBTLE)

    return base


def write_metadata(index: int, name: str, cfg: dict, video_path: Path, duration: float) -> dict:
    META_DIR.mkdir(parents=True, exist_ok=True)
    tag = cfg.get("tag", "AI配音")
    engine = cfg.get("engine", "")
    if "breeze" in engine:
        engine_desc = "聯發科開源 Breeze-TTS-2（本機 MLX 純正台灣腔）"
        engine_tag = "BreezeTTS2"
    elif "voxcpm" in engine:
        engine_desc = "面壁智能 VoxCPM2（本機 MLX 自然口語）"
        engine_tag = "VoxCPM2"
    elif "qwen3" in engine:
        engine_desc = "本機 Qwen3-TTS VoiceDesign 原創聲線"
        engine_tag = "Qwen3TTS"
    else:
        engine_desc = f"Edge-TTS ({cfg.get('voice', '')})"
        engine_tag = "EdgeTTS"
    author = cfg.get("author", "voice-studio")
    sample_text = cfg.get("sample_text", "")

    title = f"【聲音黑膠館 #{index:02d}】{name}｜{tag} AI配音試聽 #Shorts"
    description = (
        f"🎙️ 角色名稱：{name}\n"
        f"🏷️ 風格標籤：{tag}\n"
        f"⚙️ 聲音引擎：{engine_desc}\n"
        f"📝 角色特色：{cfg.get('description', '')}\n"
        f"👤 角色作者：@{author}\n\n"
        f"💬 試聽台詞：\n「{sample_text}」\n\n"
        f"---\n"
        f"🎧 這個聲音完全免費開源！歡迎到 GitHub 下載使用，或發 PR 投稿你自己設計的角色聲線：\n"
        f"https://github.com/chenhan20/voice-studio\n"
        f"#Shorts #AI配音 #中文TTS #聲音黑膠館 #VoiceStudio #{tag}"
    )
    tags = [
        "Shorts",
        "AI配音",
        "中文TTS",
        "短影音配音",
        "免費配音",
        "VoiceStudio",
        "聲音黑膠館",
        name,
        tag,
        engine_tag,
    ]
    meta = {
        "index": index,
        "character": name,
        "video_path": str(video_path.relative_to(ROOT_DIR)),
        "duration_sec": round(duration, 2),
        "title": title,
        "description": description,
        "tags": tags,
        "category_id": "22",  # People & Blogs
    }
    (META_DIR / f"{index:02d}_{name}.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return meta


def render_character(
    index: int,
    name: str,
    cfg: dict,
    audio_override: Path | None = None,
    srt_override: Path | None = None,
) -> dict:
    audio_path = audio_override or find_sample_audio(name)
    if audio_path is None or not audio_path.is_file():
        raise FileNotFoundError(f"找不到角色「{name}」的試聽音檔（請先放在 samples/{name}.wav 或 .mp3）")

    captions = parse_srt(srt_override) if (srt_override and srt_override.is_file()) else []

    OUT_VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    out_mp4 = OUT_VIDEO_DIR / f"{index:02d}_{name}.mp4"

    sr = 24000
    samples = decode_audio_mono(audio_path, sr=sr)
    duration = len(samples) / sr
    total_frames = max(1, int(math.ceil(duration * FPS)))

    accent = hex_to_rgb(cfg.get("accent", "#E07A5F"))
    bars = compute_bar_envelope(samples, sr, total_frames, num_bars=36)
    base = build_static_canvas(index, name, cfg, accent, draw_static_quote=not bool(captions))
    vinyl = create_vinyl_sprite(560, accent)
    f_caption = load_font(36, bold=False) if captions else None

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
        f"{WIDTH}x{HEIGHT}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-i",
        str(audio_path),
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

    vinyl_cx, vinyl_cy = WIDTH // 2, 690
    wave_y_center = 1315
    bar_count = bars.shape[1]
    bar_w = 10
    bar_gap = 12
    total_wave_w = bar_count * bar_w + (bar_count - 1) * bar_gap
    wave_x0 = (WIDTH - total_wave_w) // 2

    try:
        for f in range(total_frames):
            frame = base.copy()
            # Smooth 33.3 RPM style slow rotation (~40 deg/sec)
            angle = -(f / FPS) * 40.0
            rot = vinyl.rotate(angle, resample=Image.Resampling.BILINEAR)
            frame.paste(rot, (vinyl_cx - rot.width // 2, vinyl_cy - rot.height // 2), rot)

            draw = ImageDraw.Draw(frame)
            # Audio-reactive waveform bars
            row = bars[f]
            for b in range(bar_count):
                h = int(12 + row[b] * 116)
                x0 = wave_x0 + b * (bar_w + bar_gap)
                y0 = wave_y_center - h // 2
                y1 = wave_y_center + h // 2
                color = accent if row[b] > 0.48 else TEXT_PRIMARY
                draw.rounded_rectangle((x0, y0, x0 + bar_w, y1), radius=5, fill=color)

            # Live synced SRT caption (if provided)
            if captions and f_caption is not None:
                t_now = f / FPS
                active_text = ""
                for s0, s1, txt in captions:
                    if s0 <= t_now <= s1 + 0.15:
                        active_text = txt
                        break
                if active_text:
                    cap_lines = wrap_cjk_text(draw, active_text, f_caption, max_width=880)[:4]
                    cap_y = 1430
                    for idx_line, line in enumerate(cap_lines):
                        lw = draw.textlength(line, font=f_caption)
                        draw.text(((WIDTH - lw) / 2, cap_y + idx_line * 56), line, font=f_caption, fill=TEXT_PRIMARY)

            # Minimal playback progress bar
            prog = f / max(1, total_frames - 1)
            bar_x0, bar_x1, bar_y = 84, WIDTH - 84, 1732
            draw.line((bar_x0, bar_y, bar_x1, bar_y), fill=(48, 48, 54), width=4)
            draw.line((bar_x0, bar_y, int(bar_x0 + (bar_x1 - bar_x0) * prog), bar_y), fill=accent, width=4)

            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"ffmpeg 編碼失敗 (exit={ret})")

    meta = write_metadata(index, name, cfg, out_mp4, duration)
    print(f"[render] #{index:02d} {name} -> {out_mp4} ({duration:.1f}s)")
    return meta


def write_summary_md(metas: list[dict]) -> None:
    lines = [
        "# YouTube Shorts 上架清單",
        "",
        "以下為自動產生的影片與對應標題／說明，可直接手動複製貼上，或使用 `youtube/upload_youtube.py` 批次上傳。",
        "",
    ]
    for m in metas:
        lines.extend(
            [
                f"## #{m['index']:02d} {m['character']} ({m['duration_sec']}s)",
                f"- **影片檔**：`{m['video_path']}`",
                f"- **標題**：`{m['title']}`",
                f"- **標籤**：`{', '.join(m['tags'])}`",
                "",
                "```text",
                m["description"],
                "```",
                "",
            ]
        )
    (META_DIR / "ALL_SHORTS.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Render YouTube Shorts videos for voice-studio characters")
    parser.add_argument("character", nargs="?", help="角色名稱（與 --all 擇一）")
    parser.add_argument("--all", action="store_true", help="批次輸出 voices.json 內所有角色")
    parser.add_argument("--audio", type=Path, help="指定自訂音檔路徑（僅單一角色模式有效）")
    parser.add_argument("--srt", type=Path, help="指定同步字幕 .srt 路徑（顯示動態跟讀字幕）")
    args = parser.parse_args()

    voices: dict[str, dict] = json.loads(VOICES_FILE.read_text(encoding="utf-8"))
    names = list(voices.keys())

    if args.all:
        metas = []
        for idx, name in enumerate(names, start=1):
            metas.append(render_character(idx, name, voices[name]))
        write_summary_md(metas)
        print(f"[done] 已輸出 {len(metas)} 支 Shorts，上架文案見 {META_DIR / 'ALL_SHORTS.md'}")
        return

    if not args.character:
        parser.print_help()
        sys.exit(1)

    if args.character not in voices:
        sys.exit(f"找不到角色「{args.character}」，可用角色：{'、'.join(names)}")

    idx = names.index(args.character) + 1
    render_character(idx, args.character, voices[args.character], audio_override=args.audio, srt_override=args.srt)


if __name__ == "__main__":
    main()
