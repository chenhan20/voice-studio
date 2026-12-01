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
- `陽光小哥`：`edge-tts` (`zh-CN-YunxiNeural`, rate `+8%`, pitch `+2Hz`) — 開朗輕快年輕男聲，輸出 `.mp3` + `.srt`
- `知性姊姊`：`edge-tts` (`zh-TW-HsiaoYuNeural`, rate `-4%`, pitch `-2Hz`) — 溫柔沉靜台灣女聲，輸出 `.mp3` + `.srt`
- `新聞主播`：`edge-tts` (`zh-CN-YunyangNeural`, rate `+6%`) — 專業俐落資訊播報男聲，輸出 `.mp3` + `.srt`
- `浮誇快嘴哥`：`mlx-qwen3-design` — 本機原創高能量快嘴男聲，輸出 `.wav`
- `犀利戰術哥`：`mlx-qwen3-design` — 本機原創專業戰術分析男聲，輸出 `.wav`
- `江湖說書伯`：`mlx-qwen3-design` — 本機原創低沉滄桑說書大叔，輸出 `.wav`
- `毒舌御姐`：`mlx-qwen3-design` — 本機原創冷豔反諷毒舌女聲，輸出 `.wav`
- `熱血球評`：`mlx-qwen3-design` — 本機原創高亢激動現場球評，輸出 `.wav`
- `微風學姊`：`mlx-breeze` (`Breeze-TTS-2`) — 聯發科開源純正台灣華語女聲，輸出 `.wav`
- `自然小姐`：`mlx-breeze` (`Breeze-TTS-2`) — 聯發科開源溫柔知性台灣女聲，輸出 `.wav`
- `台味幹話哥`：`mlx-breeze` (`Breeze-TTS-2`) — 聯發科開源純正台灣男聲、綜藝幹話吐槽感，輸出 `.wav`
- `撒嬌甜心妹`：`mlx-breeze` (`Breeze-TTS-2`) — 聯發科開源純正台灣甜美撒嬌女聲，輸出 `.wav`
- `美鳳阿姨`：`mlx-breeze` (`Breeze-TTS-2`) — 52 歲台灣熱炒店／菜市場老闆娘女聲，輸出 `.wav`
- `加班阿宅`：`mlx-breeze` (`Breeze-TTS-2`) — 30 歲厭世台灣工程師男聲，輸出 `.wav`
- `都市傳說哥`：`mlx-breeze` (`Breeze-TTS-2`) — 35 歲神秘懸疑台灣說書男聲，輸出 `.wav`
- `深夜DJ`：`mlx-breeze` (`Breeze-TTS-2`) — 33 歲溫柔氣音台灣療癒男聲，輸出 `.wav`

產出檔案預設存在 `/Users/stevechuangmbp2024/Desktop/github/voice-studio/output/`。

## 多角色對話與 Shorts 成片
- 多角色對話腳本（`[角色名] 台詞`）：`.venv/bin/python dialogue.py <script.txt> [輸出檔名] --gap 0.35`
- 產生 9:16 黑膠 YouTube Shorts：`.venv/bin/python youtube/render_short.py <角色名|--all>`
- 標準 Agent Skill 說明見 `skills/voice-studio/SKILL.md`。
