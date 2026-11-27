# voice-studio Agent Instructions

本專案位於 `/Users/stevechuangmbp2024/Desktop/github/voice-studio`，提供免付費中文短影音配音（`edge-tts` 與 Apple Silicon 本機 `mlx-audio`）。

## 執行配音指令
當使用者要求用某個角色配音時，直接執行：

```bash
cd /Users/stevechuangmbp2024/Desktop/github/voice-studio
.venv/bin/python speak.py <角色名> "<文案內容或txt檔案路徑>" [選填輸出檔名]
```

## 可用角色（詳見 `voices.json`）
- `正經哥`：`edge-tts` (`zh-CN-YunjianNeural`, rate `+0%`) — 沉穩有力、正經解說，輸出 `.mp3` + `.srt`
- `谷歌小姐`：`edge-tts` (`zh-TW-HsiaoChenNeural`, rate `+12%`) — 台灣女聲快節奏吐槽，輸出 `.mp3` + `.srt`
- `浮誇快嘴哥`：`mlx-qwen3-design` — 本機原創高能量快嘴男聲，輸出 `.wav`
- `犀利戰術哥`：`mlx-qwen3-design` — 本機原創專業戰術分析男聲，輸出 `.wav`

產出檔案預設存在 `/Users/stevechuangmbp2024/Desktop/github/voice-studio/output/`。
