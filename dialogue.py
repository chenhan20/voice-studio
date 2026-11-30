"""Multi-character Chinese dialogue / skit generator for voice-studio.

Mixes edge-tts and local MLX Qwen3-TTS VoiceDesign characters seamlessly in a single
audio track with automatic loudness matching and synchronized SRT subtitles.

Script format (.txt):
  # Comments and blank lines are ignored
  [正經哥] 根據統計，今晚這份簡報只要再改三個版本就會完美。
  [毒舌御姐] 醒醒吧，老闆明天只會問你字體怎麼不夠大氣。
  陽光小哥：各位觀眾，現場氣氛突然凝結了！

Usage:
  .venv/bin/python dialogue.py scripts/demo_theatre.txt [output_stem] [--gap 0.35]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import numpy as np
import soundfile as sf

BASE_DIR = Path(__file__).resolve().parent
VOICES_FILE = BASE_DIR / "voices.json"
OUT_DIR = BASE_DIR / "output"
TARGET_SR = 24000

LINE_PATTERN = re.compile(r"^(?:\[([^\]]+)\]|([^：:\[\]]+)[：:])\s*(.+)$")


def parse_script(script_path: Path) -> list[tuple[str, str]]:
    turns: list[tuple[str, str]] = []
    for raw in script_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = LINE_PATTERN.match(line)
        if not m:
            raise ValueError(f"無法解析劇本行（請用 `[角色名] 台詞` 或 `角色名：台詞` 格式）：{line}")
        speaker = (m.group(1) or m.group(2)).strip()
        text = m.group(3).strip()
        if text:
            turns.append((speaker, text))
    if not turns:
        raise ValueError(f"劇本檔沒有任何對話內容：{script_path}")
    return turns


def decode_to_mono_24k(audio_bytes: bytes, suffix: str = ".mp3") -> np.ndarray:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=True) as tmp:
        tmp.write(audio_bytes)
        tmp.flush()
        cmd = [
            ffmpeg,
            "-v",
            "error",
            "-i",
            tmp.name,
            "-f",
            "f32le",
            "-ac",
            "1",
            "-ar",
            str(TARGET_SR),
            "-",
        ]
        proc = subprocess.run(cmd, capture_output=True, check=True)
    return np.frombuffer(proc.stdout, dtype=np.float32).copy()


async def synth_edge_line(cfg: dict, text: str) -> np.ndarray:
    communicate = edge_tts.Communicate(
        text=text,
        voice=cfg["voice"],
        rate=cfg.get("rate", "+0%"),
        pitch=cfg.get("pitch", "+0Hz"),
    )
    buf = bytearray()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            buf.extend(chunk["data"])
    return decode_to_mono_24k(bytes(buf), suffix=".mp3")


def normalize_rms(audio: np.ndarray, target_rms: float = 0.12) -> np.ndarray:
    if audio.size == 0:
        return audio
    # Trim leading/trailing near-silence for crisp dialogue pacing
    peak = float(np.max(np.abs(audio)))
    if peak > 1e-5:
        active = np.where(np.abs(audio) > peak * 0.015)[0]
        if active.size > 0:
            pad = int(0.06 * TARGET_SR)
            start = max(0, int(active[0]) - pad)
            end = min(len(audio), int(active[-1]) + pad)
            audio = audio[start:end]
    rms = float(np.sqrt(np.mean(audio**2)))
    if rms > 1e-5:
        audio = audio * (target_rms / rms)
    return np.clip(audio, -0.96, 0.96).astype(np.float32)


def fmt_srt_time(seconds: float) -> str:
    ms_total = int(round(seconds * 1000))
    hrs, rem = divmod(ms_total, 3600_000)
    mins, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def build_srt(segments: list[tuple[float, float, str, str]]) -> str:
    blocks = []
    for idx, (start, end, speaker, text) in enumerate(segments, start=1):
        blocks.append(f"{idx}\n{fmt_srt_time(start)} --> {fmt_srt_time(end)}\n[{speaker}] {text}\n")
    return "\n".join(blocks)


def synthesize_dialogue(script_path: Path, stem: str, gap_sec: float = 0.35) -> tuple[Path, Path]:
    voices: dict[str, dict] = json.loads(VOICES_FILE.read_text(encoding="utf-8"))
    turns = parse_script(script_path)

    for speaker, _ in turns:
        if speaker not in voices:
            avail = "、".join(voices.keys())
            raise SystemExit(f"找不到角色「{speaker}」，目前可用：{avail}")

    mlx_models: dict[str, object] = {}
    gap_samples = np.zeros(int(gap_sec * TARGET_SR), dtype=np.float32)

    audio_parts: list[np.ndarray] = []
    srt_segments: list[tuple[float, float, str, str]] = []
    cursor_sec = 0.0

    for i, (speaker, text) in enumerate(turns, start=1):
        cfg = voices[speaker]
        engine = cfg["engine"]
        print(f"[{i}/{len(turns)}] {speaker} ({engine}): {text}")

        if engine == "edge-tts":
            wav = asyncio.run(synth_edge_line(cfg, text))
        elif engine in ("mlx-qwen3", "mlx-qwen3-design", "mlx-breeze", "mlx-voxcpm2"):
            default_models = {
                "mlx-qwen3": "mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-8bit",
                "mlx-qwen3-design": "mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit",
                "mlx-breeze": "mlx-community/Breeze-TTS-2-mlx-4bit",
                "mlx-voxcpm2": "mlx-community/VoxCPM2-4bit",
            }
            model_id = cfg.get("model", default_models[engine])
            if model_id not in mlx_models:
                from mlx_audio.tts.utils import load_model

                print(f"[mlx] 載入模型：{model_id}")
                mlx_models[model_id] = load_model(model_id)
            model = mlx_models[model_id]
            if engine == "mlx-qwen3-design":
                results = list(
                    model.generate_voice_design(
                        text=text,
                        language=cfg.get("language", "Chinese"),
                        instruct=cfg.get("instruct", ""),
                    )
                )
            elif engine == "mlx-qwen3":
                results = list(
                    model.generate_custom_voice(
                        text=text,
                        speaker=cfg.get("speaker", "uncle_fu"),
                        language=cfg.get("language", "Chinese"),
                        instruct=cfg.get("instruct", ""),
                    )
                )
            elif engine == "mlx-breeze":
                gen_kwargs: dict = {"text": text}
                if cfg.get("instruct"):
                    gen_kwargs["instruct"] = cfg["instruct"]
                if cfg.get("ref_audio") and cfg.get("ref_text"):
                    ref_p = BASE_DIR / cfg["ref_audio"]
                    if ref_p.is_file():
                        gen_kwargs["ref_audio"] = str(ref_p)
                        gen_kwargs["ref_text"] = cfg["ref_text"]
                if cfg.get("cfg_scale") is not None:
                    gen_kwargs["cfg_scale"] = float(cfg["cfg_scale"])
                if cfg.get("temperature") is not None:
                    gen_kwargs["temperature"] = float(cfg["temperature"])
                results = list(model.generate(**gen_kwargs))
            else:
                gen_kwargs = {"text": text}
                if cfg.get("ref_audio") and cfg.get("ref_text"):
                    ref_p = BASE_DIR / cfg["ref_audio"]
                    if ref_p.is_file():
                        gen_kwargs["prompt_audio"] = str(ref_p)
                        gen_kwargs["prompt_text"] = cfg["ref_text"]
                elif cfg.get("instruct"):
                    gen_kwargs["instruct"] = cfg["instruct"]
                results = list(model.generate(**gen_kwargs))
            chunks = [np.asarray(r.audio, dtype=np.float32).squeeze() for r in results]
            raw_wav = np.concatenate(chunks) if len(chunks) > 1 else chunks[0]
            sr = int(getattr(results[0], "sample_rate", getattr(model, "sample_rate", TARGET_SR)))
            if sr != TARGET_SR:
                # Resample via linear interpolation if needed
                x_old = np.linspace(0, 1, len(raw_wav))
                x_new = np.linspace(0, 1, int(len(raw_wav) * TARGET_SR / sr))
                wav = np.interp(x_new, x_old, raw_wav).astype(np.float32)
            else:
                wav = raw_wav
        else:
            raise SystemExit(f"不支援的引擎：{engine}")

        wav = normalize_rms(wav)
        dur = len(wav) / TARGET_SR
        srt_segments.append((cursor_sec, cursor_sec + dur, speaker, text))
        audio_parts.append(wav)
        cursor_sec += dur

        if i < len(turns) and gap_samples.size > 0:
            audio_parts.append(gap_samples)
            cursor_sec += gap_sec

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    wav_path = OUT_DIR / f"{stem}.wav"
    srt_path = OUT_DIR / f"{stem}.srt"

    full_audio = np.concatenate(audio_parts)
    sf.write(wav_path, full_audio, TARGET_SR)
    srt_path.write_text(build_srt(srt_segments), encoding="utf-8")

    print(f"[dialogue] 音檔：{wav_path} ({len(full_audio) / TARGET_SR:.1f}s)")
    print(f"[dialogue] 字幕：{srt_path}")
    return wav_path, srt_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Multi-character Chinese dialogue generator")
    parser.add_argument("script", type=Path, help="劇本 .txt 檔案路徑（格式：[角色名] 台詞）")
    parser.add_argument("stem", nargs="?", help="選填輸出檔名（不含副檔名）")
    parser.add_argument("--gap", type=float, default=0.35, help="每句對話之間的停頓秒數（預設 0.35）")
    args = parser.parse_args()

    if not args.script.is_file():
        sys.exit(f"找不到劇本檔：{args.script}")

    stem = args.stem or f"{args.script.stem}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    synthesize_dialogue(args.script, stem, gap_sec=args.gap)


if __name__ == "__main__":
    main()
