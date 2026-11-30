# voice-studio

開源免費的中文短影音配音角色庫＋YouTube 聲音黑膠館成片工具，支援：
- **官方試聽頻道**：[YouTube 聲音黑膠館](https://www.youtube.com/channel/UCWwyQTa1B8HYHYGS2McjrOA)
- **雲端零耗能 (`edge-tts`)**：秒出 `.mp3` + `.srt` 對齊字幕，適合日更與快節奏短影音。
- **Mac 本機離線 (`mlx-audio` / `Qwen3-TTS`)**：Apple Silicon 原生加速，支援用自然語言設計原創虛擬聲線（VoiceDesign）。
- **YouTube Shorts 黑膠試聽片管線 (`youtube/`)**：一鍵把任何角色合成 9:16 極簡黑膠動態音波 Shorts (`.mp4`) 並透過 YouTube API 上架。
- **歡迎社群 PR**：任何人都可以發 PR 投稿自己設計的角色聲線到 `voices.json`！

## 目錄結構
- `voices.json`：角色資料庫（內建 10 款風格聲線，含標籤、黑膠配色與試聽台詞）
- `speak.py`：統一配音入口（支援直接輸入文字或 `.txt` 檔）
- `samples/`：所有角色的參考試聽音檔
- `youtube/`：頻道品牌素材（頭像／橫幅）、極簡黑膠 Shorts 成片腳本 (`render_short.py`) 與 YouTube Data API 上傳腳本 (`upload_youtube.py`)
- `references/`：放聲音克隆用的 5～10 秒乾淨參考音檔
- `output/`：每次生成的音檔、字幕與 Shorts 影片輸出區
- `CONTRIBUTING.md`：如何設計新角色並發 PR 投稿

## 快速使用

```bash
# 查看所有可用角色
.venv/bin/python speak.py

# 用指定角色配音（自動輸出到 output/）
.venv/bin/python speak.py 正經哥 "今天來拆解這波經典戰術。"
.venv/bin/python speak.py 熱血球評 "最後三秒！壓哨絕殺！"

# 直接讀取文案檔並指定輸出檔名
.venv/bin/python speak.py 谷歌小姐 script.txt ep01
```

## 產生 YouTube Shorts 角色試聽片

```bash
# 批次輸出全部角色的 9:16 黑膠 Shorts (.mp4) 與上架文案
.venv/bin/python youtube/render_short.py --all

# 預覽 YouTube API 上傳清單（詳見 youtube/README.md）
.venv/bin/python youtube/upload_youtube.py --dry-run --all
```

## 貢獻新角色（Pull Request）
想把你調校的特色聲線收錄進角色庫並登上 YouTube 聲音黑膠館嗎？請直接閱讀 [CONTRIBUTING.md](CONTRIBUTING.md)！
