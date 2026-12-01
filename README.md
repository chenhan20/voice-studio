# 🎙️ voice-studio｜聲音黑膠館

[![License: MIT](https://img.shields.io/badge/License-MIT-E07A5F.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB.svg)](pyproject.toml)
[![Apple Silicon MLX](https://img.shields.io/badge/Apple%20Silicon-MLX%20Qwen3--TTS-141416.svg)](https://github.com/QwenLM/Qwen3-TTS)
[![YouTube Channel](https://img.shields.io/badge/YouTube-聲音黑膠館-FF0000.svg)](https://www.youtube.com/channel/UCWwyQTa1B8HYHYGS2McjrOA)
[![Live Demo](https://img.shields.io/badge/Live%20Web-線上黑膠試聽館-6BBF8E.svg)](https://chenhan20.github.io/voice-studio/)

> **Open-source Chinese AI voice character library & YouTube vinyl Shorts pipeline.**  
> 專為華語／台灣短影音創作者與 AI Agent 打造的**免費開源中文配音角色庫**：結合免安裝雲端快出（`edge-tts`）與 Apple Silicon 本機原創聲線（`mlx-audio` / `Qwen3-TTS VoiceDesign`），支援**多角色對話劇本**、**一鍵生成 9:16 黑膠動態 Shorts**，並開放社群發 PR 投稿自己的角色聲線！

- 🎧 **線上黑膠試聽館（GitHub Pages）**：https://chenhan20.github.io/voice-studio/
- 📺 **官方 YouTube 試聽頻道**：https://www.youtube.com/channel/UCWwyQTa1B8HYHYGS2McjrOA

---

## ✨ 核心特色

- **開箱即用的 10 款中文角色配方 (`voices.json`)**：涵蓋台灣女聲、說書大叔、毒舌御姐、熱血球評、新聞主播等，不用自己從零盲測 Prompt。
- **雙引擎無縫切換**：
  - `edge-tts`：雲端秒出 `.mp3` + `.srt` 對齊字幕，零顯卡門檻、適合日更。
  - `mlx-qwen3-design`：Mac Apple Silicon 本機離線執行 `Qwen3-TTS-1.7B-VoiceDesign`，自然語言直控年齡、音色與戲劇起伏。
- **多角色對話劇本模式 (`dialogue.py`)**：用 `[角色名] 台詞` 寫劇本，支援 `edge-tts` 與 `Qwen3-TTS` 混搭對戲，自動統一音量、串接停頓並輸出對齊 `.srt` 字幕！
- **人聲＋自備配樂自動混音 (`mix_bgm.py`)**：選好角色配完音後，直接疊上你自己的 BGM 配樂（自動循環、淡入淡出、人聲觸發 Sidechain Auto-Ducking 自動壓低音樂音量）。
- **YouTube 黑膠 Shorts 自動成片＋上架 (`youtube/`)**：自動將任何角色音檔合成 1080×1920 旋轉黑膠＋即時音波 Shorts (`.mp4`)，支援 YouTube Data API v3 批次上傳。
- **AI Agent 原生支援 (`skills/voice-studio/SKILL.md`)**：可直接給 Claude Code、Antigravity、Codex、Cursor 作為 Skill 呼叫。

---

## 🎧 內建角色一覽與 YouTube 試聽

> **口音標示說明**：每個角色皆清楚標註口音傾向（`台灣華語`／`大陸普通話`），方便你依目標觀眾挑選，先去 YouTube 或線上黑膠館聽完滿意再下載套用！

| # | 角色名 | 口音 | 標籤 | 引擎 | 風格特色 | YouTube Shorts 試聽 |
| :---: | :--- | :--- | :--- | :--- | :--- | :---: |
| 01 | **正經哥** | 大陸普通話 | `#武俠科普` | `edge-tts` | 沉穩有力、適合科普／武俠／深度解說 | [▶ 試聽](https://youtube.com/shorts/N67mJvQV_uU) |
| 02 | **谷歌小姐** | 台灣華語 | `#搞笑吐槽` | `edge-tts` | 台灣女聲、語速輕快，適合搞笑吐槽 | [▶ 試聽](https://youtube.com/shorts/PHjix0T-BqQ) |
| 03 | **浮誇快嘴哥** | 華語（偏大陸帶綜藝語感） | `#綜藝快嘴` | `mlx-qwen3-design` | 高能量快嘴、大起伏綜藝吐槽感 | [▶ 試聽](https://youtube.com/shorts/_1fAs_wbY6k) |
| 04 | **犀利戰術哥** | 華語（偏大陸普通話） | `#戰術分析` | `mlx-qwen3-design` | 明快犀利、咬字俐落的專業戰術分析師 | [▶ 試聽](https://youtube.com/shorts/P0-9LWzhWI8) |
| 05 | **陽光小哥** | 大陸普通話 | `#青春精華` | `edge-tts` | 開朗輕快年輕男聲，適合球賽／遊戲精華 | [▶ 試聽](https://youtube.com/shorts/pkCxMua4hXc) |
| 06 | **知性姊姊** | 台灣華語 | `#深夜療癒` | `edge-tts` | 溫柔沉靜台灣女聲，適合深夜電台與科普 | [▶ 試聽](https://youtube.com/shorts/WAqdMODi_q8) |
| 07 | **新聞主播** | 大陸普通話 | `#新聞資訊` | `edge-tts` | 專業俐落資訊播報男聲，適合數據與乾貨 | [▶ 試聽](https://youtube.com/shorts/VD3RMvEgseA) |
| 08 | **江湖說書伯** | 華語（偏大陸普通話） | `#懸疑說書` | `mlx-qwen3-design` | 58 歲低沉滄桑說書大叔，適合怪談與武俠 | [▶ 試聽](https://youtube.com/shorts/-Yil_2fKJWM) |
| 09 | **毒舌御姐** | 華語（偏大陸普通話） | `#毒舌御姐` | `mlx-qwen3-design` | 28 歲冷豔反諷女聲，適合職場與迷因吐槽 | [▶ 試聽](https://youtube.com/shorts/xm2pptIz8Tg) |
| 10 | **熱血球評** | 華語（偏大陸普通話） | `#熱血球評` | `mlx-qwen3-design` | 32 歲高亢激動球評，適合絕殺高光剪輯 | [▶ 試聽](https://youtube.com/shorts/WAB18Xj_Sdo) |
| 11 | **微風學姊** | 台灣華語（聯發科 Breeze-TTS-2） | `#台灣口語` | `mlx-breeze` | 聯發科開源純正台灣腔，語助詞超自然 | [▶ 試聽](https://youtube.com/shorts/tmEJTTnENW8) |
| 12 | **自然小姐** | 台灣華語（聯發科 Breeze-TTS-2） | `#自然口語` | `mlx-breeze` | 溫柔知性台灣女聲，語氣自然像朋友聊天 | [▶ 試聽](https://youtube.com/shorts/2JDVlZvlnNA) |
| 13 | **台味幹話哥** | 台灣華語（聯發科 Breeze-TTS-2） | `#台味幹話` | `mlx-breeze` | 純正台灣男聲，開朗帶綜藝幹話吐槽感 | [▶ 試聽](https://youtube.com/shorts/VQKORNuT9Ng) |
| 14 | **撒嬌甜心妹** | 台灣華語（聯發科 Breeze-TTS-2） | `#撒嬌甜妹` | `mlx-breeze` | 純正台灣甜美撒嬌女聲，輕快軟萌反差感 | [▶ 試聽](https://youtube.com/shorts/WG-z0hdco6I) |
| 15 | **美鳳阿姨** | 台灣華語（聯發科 Breeze-TTS-2） | `#熱炒阿姨` | `mlx-breeze` | 52 歲台灣菜市場／熱炒店老闆娘，中氣十足帶笑聲 | [▶ 試聽](https://youtube.com/shorts/syJsp00z5NI) |
| 16 | **加班阿宅** | 台灣華語（聯發科 Breeze-TTS-2） | `#厭世社畜` | `mlx-breeze` | 30 歲厭世台灣工程師，嘆氣與爆氣吐槽反差 | [▶ 試聽](https://youtube.com/shorts/eqhw56Ixp-U) |
| 17 | **都市傳說哥** | 台灣華語（聯發科 Breeze-TTS-2） | `#懸疑怪談` | `mlx-breeze` | 35 歲神秘壓低氣音台灣說書男聲，懸疑張力強 | [▶ 試聽](https://youtube.com/shorts/NBS57DNyV5E) |
| 18 | **深夜DJ** | 台灣華語（聯發科 Breeze-TTS-2） | `#深夜療癒` | `mlx-breeze` | 33 歲溫柔低沉氣音台灣男聲，深夜陪伴哄睡 | [▶ 試聽](https://youtube.com/shorts/mccpguH6azE) |

### 🎬 多角色 AI 對戲小劇場精選（`dialogue.py` + `render_dialogue.py`）
- **4 位台灣腔角色搶主角大亂鬥**：[▶ 觀看 Shorts](https://youtube.com/shorts/N8O3e09VwQI)（劇本：[`scripts/battle_11_14.txt`](scripts/battle_11_14.txt)）
- **CD-Pro2 第二集：音響黑店（AI 致敬重配版）**：[▶ 觀看 Shorts](https://youtube.com/shorts/Qv2mYq2nodQ)（劇本：[`scripts/cdpro2_ep2.txt`](scripts/cdpro2_ep2.txt)）

---

## 🚀 快速開始

### 安裝環境（建議使用 `uv` + Python 3.12）
```bash
git clone https://github.com/chenhan20/voice-studio.git
cd voice-studio
uv venv --python 3.12
uv pip install --python .venv/bin/python -e ".[youtube]"
```

### 1. 單一角色配音 (`speak.py`)
```bash
# 列出全部可用角色
.venv/bin/python speak.py

# 直接輸入文字配音（輸出到 output/）
.venv/bin/python speak.py 正經哥 "今天來拆解這波經典戰術。"
.venv/bin/python speak.py 熱血球評 "最後三秒！壓哨絕殺！"

# 讀取 .txt 文案檔並自訂檔名
.venv/bin/python speak.py 谷歌小姐 script.txt ep01
```

### 2. 多角色對話小劇場 (`dialogue.py`)
寫一個劇本檔（參考 [`scripts/demo_theatre.txt`](scripts/demo_theatre.txt)）：
```text
[正經哥] 根據數據評估，今晚這份簡報再熬夜改三個版本就能完美。
[毒舌御姐] 醒醒吧，老闆明天只會問你字體怎麼不夠大氣。
[熱血球評] 毒舌御姐後撤步拔起暴擊——壓哨絕殺！
```
一鍵合成對話音檔＋對齊字幕（`.wav` + `.srt`）：
```bash
.venv/bin/python dialogue.py scripts/demo_theatre.txt demo_theatre --gap 0.35
```

### 3. 人聲配自己的背景音樂 (`mix_bgm.py`)
把任意配音（`speak.py` 或 `dialogue.py` 產出）直接疊上你自己的 BGM 配樂，自動淡入淡出並在講話時自動壓低音樂音量（Sidechain Ducking）：
```bash
.venv/bin/python mix_bgm.py output/demo_theatre.wav my_bgm.mp3 output/final_with_bgm.mp3 --bgm-db -18
```

### 4. 產生 9:16 黑膠 YouTube Shorts 並上傳 (`youtube/`)
```bash
# 批次產生全部角色的黑膠 Shorts (.mp4) 與上架文案
.venv/bin/python youtube/render_short.py --all

# 預覽或批次上傳到 YouTube（設定方式詳見 youtube/README.md）
.venv/bin/python youtube/upload_youtube.py --dry-run --all
```

### 5. 給 AI Agent 當 Skill 使用
本專案內建標準 Agent Skill 定義於 [`skills/voice-studio/SKILL.md`](skills/voice-studio/SKILL.md)（與 [`CLAUDE.md`](CLAUDE.md)），直接複製 `skills/voice-studio` 到你的 Claude Code / Antigravity / Cursor skills 目錄，就能直接口語指揮 Agent 幫你配音、寫多角色對戲、混配樂、甚至自動產出 Shorts。

---

## 🧩 整合與致謝的開源引擎生態
`voice-studio` 定位為**統一的角色選聲＋試聽＋配樂混音層**，底層直接引進並封裝以下優秀開源引擎：
- [rany2/edge-tts](https://github.com/rany2/edge-tts) — 輕量免金鑰雲端神經網路語音與 SRT 字幕
- [QwenLM/Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS) — 阿里開源自然語言 VoiceDesign 與聲音克隆模型
- [MediaTek Research Breeze-TTS-2](https://huggingface.co/mlx-community/Breeze-TTS-2-mlx-4bit) — 聯發科開源純正台灣華語 TTS 模型
- [OpenBMB VoxCPM2](https://huggingface.co/mlx-community/VoxCPM2-4bit) — 面壁智能高擬真中文口語模型
- [Neywa-Labs/mlx-audio](https://github.com/Neywa-Labs/mlx-audio) — Apple Silicon 原生 MLX 語音推論框架

未來也歡迎透過 PR 擴充支援更多開源 TTS 引擎（如 Kokoro、CosyVoice、F5-TTS 等）！

---

## 🤝 歡迎發 PR 投稿你的角色聲線！

只要在 `voices.json` 新增你的角色設定並附上試聽音檔到 `samples/`，發 PR 合併後：
1. 你的角色與 GitHub ID 會自動出現在 **[線上黑膠試聽館](https://chenhan20.github.io/voice-studio/)**。
2. 我們會用 `render_short.py` 幫你做成專屬黑膠 Shorts 上架到 **[YouTube 聲音黑膠館](https://www.youtube.com/channel/UCWwyQTa1B8HYHYGS2McjrOA)**！

詳細步驟請見 [CONTRIBUTING.md](CONTRIBUTING.md)。
