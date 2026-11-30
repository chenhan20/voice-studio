"""Mix a voice-studio voiceover with your own BGM (background music) track.

Features:
  - Accepts any voiceover (.wav/.mp3) + any BGM file (.mp3/.wav/.m4a/.flac)
  - Automatically loops BGM if shorter than voiceover, with optional intro/outro tail
  - Smooth BGM fade-in / fade-out and adjustable BGM volume (--bgm-db)
  - Optional automatic sidechain ducking (--duck) so music dips whenever the voice speaks

Usage:
  .venv/bin/python mix_bgm.py output/正經哥.mp3 my_bgm.mp3 output/final_with_bgm.mp3
  .venv/bin/python mix_bgm.py output/demo_theatre.wav my_bgm.mp3 --bgm-db -16 --duck
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np


def get_duration_sec(audio_path: Path) -> float:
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
        "8000",
        "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, check=True)
    samples = np.frombuffer(proc.stdout, dtype=np.float32)
    return len(samples) / 8000.0


def mix_voice_and_bgm(
    voice_path: Path,
    bgm_path: Path,
    out_path: Path,
    bgm_db: float = -18.0,
    fade_in: float = 0.6,
    fade_out: float = 1.5,
    tail: float = 1.0,
    duck: bool = True,
) -> Path:
    if not voice_path.is_file():
        raise FileNotFoundError(f"找不到人聲檔：{voice_path}")
    if not bgm_path.is_file():
        raise FileNotFoundError(f"找不到配樂檔：{bgm_path}")

    voice_dur = get_duration_sec(voice_path)
    total_dur = max(voice_dur + tail, 0.5)
    fade_out_start = max(0.0, total_dur - fade_out)

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if duck:
        # Sidechain compression: automatically dips BGM while the narrator speaks
        filter_complex = (
            f"[0:a]aformat=sample_rates=44100:channel_layouts=stereo,apad=pad_dur={tail:.2f},asplit=2[v_mix][v_sc];"
            f"[1:a]aformat=sample_rates=44100:channel_layouts=stereo,volume={bgm_db}dB,"
            f"atrim=0:{total_dur:.2f},afade=t=in:st=0:d={fade_in:.2f},"
            f"afade=t=out:st={fade_out_start:.2f}:d={fade_out:.2f}[bgm_prep];"
            f"[bgm_prep][v_sc]sidechaincompress=threshold=0.03:ratio=4:attack=30:release=350[bgm_ducked];"
            f"[v_mix][bgm_ducked]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[out]"
        )
    else:
        filter_complex = (
            f"[0:a]aformat=sample_rates=44100:channel_layouts=stereo,apad=pad_dur={tail:.2f}[v_mix];"
            f"[1:a]aformat=sample_rates=44100:channel_layouts=stereo,volume={bgm_db}dB,"
            f"atrim=0:{total_dur:.2f},afade=t=in:st=0:d={fade_in:.2f},"
            f"afade=t=out:st={fade_out_start:.2f}:d={fade_out:.2f}[bgm_prep];"
            f"[v_mix][bgm_prep]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[out]"
        )

    cmd = [
        ffmpeg,
        "-y",
        "-v",
        "error",
        "-i",
        str(voice_path),
        "-stream_loop",
        "-1",
        "-i",
        str(bgm_path),
        "-filter_complex",
        filter_complex,
        "-map",
        "[out]",
        "-t",
        f"{total_dur:.2f}",
    ]
    if out_path.suffix.lower() == ".wav":
        cmd.extend(["-c:a", "pcm_s16le"])
    else:
        cmd.extend(["-c:a", "libmp3lame", "-b:a", "192k"])
    cmd.append(str(out_path))

    subprocess.run(cmd, check=True)
    print(f"[mix-bgm] 混音完成：{out_path} ({total_dur:.1f}s, bgm={bgm_db}dB, duck={duck})")
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Mix voice-studio voiceover with your own BGM track")
    parser.add_argument("voice", type=Path, help="配音音檔路徑（.mp3 / .wav）")
    parser.add_argument("bgm", type=Path, help="背景音樂路徑（.mp3 / .wav / .m4a）")
    parser.add_argument("output", nargs="?", type=Path, help="輸出檔案路徑（預設 output/<人聲檔名>_bgm.mp3）")
    parser.add_argument("--bgm-db", type=float, default=-18.0, help="配樂音量增益（dB，預設 -18）")
    parser.add_argument("--fade-in", type=float, default=0.6, help="配樂淡入秒數（預設 0.6）")
    parser.add_argument("--fade-out", type=float, default=1.5, help="配樂淡出秒數（預設 1.5）")
    parser.add_argument("--tail", type=float, default=1.0, help="講完後多留幾秒音樂尾奏（預設 1.0）")
    parser.add_argument("--no-duck", action="store_true", help="關閉人聲自動壓低背景音樂（sidechain ducking）")
    args = parser.parse_args()

    out_path = args.output or (args.voice.parent / f"{args.voice.stem}_bgm.mp3")
    try:
        mix_voice_and_bgm(
            voice_path=args.voice,
            bgm_path=args.bgm,
            out_path=out_path,
            bgm_db=args.bgm_db,
            fade_in=args.fade_in,
            fade_out=args.fade_out,
            tail=args.tail,
            duck=not args.no_duck,
        )
    except Exception as exc:
        sys.exit(f"混音失敗：{exc}")


if __name__ == "__main__":
    main()
