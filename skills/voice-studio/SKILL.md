---
name: voice-studio
description: Free, local-first Chinese AI voiceover studio supporting edge-tts (fast MP3 + SRT) and Apple Silicon MLX Qwen3-TTS VoiceDesign (expressive original voices), multi-character dialogue scripts, and 9:16 YouTube vinyl Shorts rendering. Use when generating Chinese voiceovers, short-video narrations, multi-speaker skits/podcasts, or audio-reactive Shorts videos.
---

# voice-studio Agent Skill

Use this skill whenever the user wants to generate Chinese TTS voiceovers, multi-character dialogue audio, custom VoiceDesign personas, or minimalist vinyl YouTube Shorts videos.

## Quick Reference

Run all commands from the repository root using the project virtual environment (`.venv/bin/python`).

### 1. List Available Voice Characters
```bash
.venv/bin/python speak.py
```
Inspect `voices.json` to see all characters, their `engine` (`edge-tts` or `mlx-qwen3-design`), `tag`, `instruct`, and `description`.

### 2. Single-Character Voiceover
```bash
.venv/bin/python speak.py <角色名> "<文案內容或txt路徑>" [選填輸出檔名]
```
- `edge-tts` characters (`正經哥`, `谷歌小姐`, `陽光小哥`, `知性姊姊`, `新聞主播`) finish in ~1–2s and output `output/<name>.mp3` + `output/<name>.srt`.
- `mlx-qwen3-design` characters (`浮誇快嘴哥`, `犀利戰術哥`, `江湖說書伯`, `毒舌御姐`, `熱血球評`) run locally on Apple Silicon MLX and output `output/<name>.wav`.

### 3. Multi-Character Dialogue / Skit Mode
Write a dialogue script file (`.txt`) using `[角色名] 台詞` format:
```text
[正經哥] 今晚這份簡報只要再改三版就能完美。
[毒舌御姐] 醒醒吧，老闆明天只會問你字體怎麼不夠大氣。
[熱血球評] 毒舌御姐後撤步三分暴擊——壓哨絕殺！
```
Then synthesize the full conversation (supports mixing `edge-tts` + `mlx-qwen3-design` with automatic volume matching and `.srt` subtitles):
```bash
.venv/bin/python dialogue.py scripts/demo_theatre.txt my_skit --gap 0.35
```
Outputs `output/my_skit.wav` and `output/my_skit.srt`.

### 4. Mix Voiceover with User's Own BGM (`mix_bgm.py`)
```bash
.venv/bin/python mix_bgm.py output/my_skit.wav path/to/bgm.mp3 output/final_with_bgm.mp3 --bgm-db -18
```
Automatically loops BGM if shorter than speech, applies smooth fade-in/fade-out, and uses sidechain auto-ducking so dialogue stays crystal clear.

### 5. Render 9:16 Vinyl YouTube Shorts
```bash
# Single character
.venv/bin/python youtube/render_short.py 熱血球評

# Render custom audio (e.g. a newly generated voiceover)
.venv/bin/python youtube/render_short.py 熱血球評 --audio output/custom.wav

# Batch render all characters in voices.json
.venv/bin/python youtube/render_short.py --all
```

### 5. Adding a New Character
Add an entry to `voices.json` with `engine`, `tag`, `accent`, `author`, `sample_text`, `description` (plus `voice`/`rate`/`pitch` for `edge-tts`, or `model`/`language`/`instruct` for `mlx-qwen3-design`). Save an audition sample under `samples/<角色名>.wav` (or `.mp3`).
