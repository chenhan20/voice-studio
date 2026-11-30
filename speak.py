import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path
import edge_tts

BASE_DIR = Path(__file__).parent
VOICES_FILE = BASE_DIR / "voices.json"
OUT_DIR = BASE_DIR / "output"


async def run_edge_tts(cfg: dict, text: str, stem: str) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    mp3_path = OUT_DIR / f"{stem}.mp3"
    srt_path = OUT_DIR / f"{stem}.srt"

    communicate = edge_tts.Communicate(
        text=text,
        voice=cfg["voice"],
        rate=cfg.get("rate", "+0%"),
        pitch=cfg.get("pitch", "+0Hz"),
    )
    submaker = edge_tts.SubMaker()
    audio_buf = bytearray()

    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_buf.extend(chunk["data"])
        elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
            submaker.feed(chunk)

    mp3_path.write_bytes(audio_buf)
    srt_path.write_text(submaker.get_srt(), encoding="utf-8")
    print(f"[edge-tts] 音檔：{mp3_path}")
    print(f"[edge-tts] 字幕：{srt_path}")


def run_mlx_model(cfg: dict, text: str, stem: str) -> None:
    import numpy as np
    import soundfile as sf
    from mlx_audio.tts.utils import load_model

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    wav_path = OUT_DIR / f"{stem}.wav"
    engine = cfg["engine"]

    if engine == "mlx-qwen3-design":
        model_id = cfg.get("model", "mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit")
        model = load_model(model_id)
        results = list(
            model.generate_voice_design(
                text=text,
                language=cfg.get("language", "Chinese"),
                instruct=cfg.get("instruct", ""),
            )
        )
    elif engine == "mlx-qwen3":
        model_id = cfg.get("model", "mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-8bit")
        model = load_model(model_id)
        results = list(
            model.generate_custom_voice(
                text=text,
                speaker=cfg.get("speaker", "uncle_fu"),
                language=cfg.get("language", "Chinese"),
                instruct=cfg.get("instruct", ""),
            )
        )
    elif engine == "mlx-breeze":
        model_id = cfg.get("model", "mlx-community/Breeze-TTS-2-mlx-4bit")
        model = load_model(model_id)
        kwargs = {"text": text}
        if cfg.get("instruct"):
            kwargs["instruct"] = cfg["instruct"]
        if cfg.get("voice"):
            kwargs["voice"] = cfg["voice"]
        results = list(model.generate(**kwargs))
    elif engine == "mlx-voxcpm2":
        model_id = cfg.get("model", "mlx-community/VoxCPM2-4bit")
        model = load_model(model_id)
        kwargs = {"text": text}
        if cfg.get("instruct"):
            kwargs["instruct"] = cfg["instruct"]
        results = list(model.generate(**kwargs))
    else:
        raise SystemExit(f"不支援的 MLX 引擎：{engine}")

    chunks = [np.asarray(r.audio, dtype=np.float32).squeeze() for r in results]
    audio = np.concatenate(chunks) if len(chunks) > 1 else chunks[0]
    sr = getattr(results[0], "sample_rate", getattr(model, "sample_rate", 24000))
    sf.write(wav_path, audio, sr)
    print(f"[{engine}] 音檔：{wav_path}")


def main() -> None:
    voices = json.loads(VOICES_FILE.read_text(encoding="utf-8"))
    if len(sys.argv) < 3:
        print("用法：.venv/bin/python speak.py <角色名> <文案或txt檔路徑> [輸出檔名]")
        print("可用角色：")
        for name, cfg in voices.items():
            print(f"  - {name} [{cfg['engine']}]: {cfg.get('description', '')}")
        raise SystemExit(1)

    preset_name = sys.argv[1]
    if preset_name not in voices:
        available = "、".join(voices.keys())
        raise SystemExit(f"找不到角色「{preset_name}」，目前可用：{available}")

    cfg = voices[preset_name]
    raw_input = sys.argv[2]
    stem = sys.argv[3] if len(sys.argv) >= 4 else f"{preset_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    maybe_file = Path(raw_input)
    text = maybe_file.read_text(encoding="utf-8").strip() if maybe_file.is_file() else raw_input

    if cfg["engine"] == "edge-tts":
        asyncio.run(run_edge_tts(cfg, text, stem))
    elif cfg["engine"] in ("mlx-qwen3", "mlx-qwen3-design", "mlx-breeze", "mlx-voxcpm2"):
        run_mlx_model(cfg, text, stem)
    else:
        raise SystemExit(f"不支援的引擎：{cfg['engine']}")


if __name__ == "__main__":
    main()
