# 貢獻新角色指南（Contributing）

歡迎投稿你自己設計的中文配音角色！無論是 `edge-tts` 的巧妙語速／音高調校，或是 `mlx-qwen3-design`（Qwen3-TTS VoiceDesign）的原創演技指令，都非常歡迎發 PR 加入 **voice-studio** 角色庫與 YouTube 聲音黑膠館！

## 投稿步驟

### 1. Fork 並 Clone 專案
```bash
git clone https://github.com/<你的帳號>/voice-studio.git
cd voice-studio
```

### 2. 在 `voices.json` 新增你的角色
打開 `voices.json`，依以下格式新增一筆角色設定：

```json
  "你的角色名": {
    "engine": "mlx-qwen3-design",
    "model": "mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit",
    "language": "Chinese",
    "instruct": "描述年齡、音色、語速、情緒起伏與風格特色...",
    "tag": "4字內風格標籤",
    "accent": "#E07A5F",
    "author": "你的GitHub帳號",
    "sample_text": "一段 30~60 字能展現角色特色的試聽台詞。",
    "description": "一句話介紹這個角色適合什麼題材"
  }
```
> 若使用 `edge-tts`，請填寫 `engine: "edge-tts"`, `voice`, `rate`, `pitch`。

### 3. 生成試聽音檔到 `samples/`
```bash
.venv/bin/python speak.py 你的角色名 "你的試聽台詞" 你的角色名
mv output/你的角色名.wav samples/你的角色名.wav   # edge-tts 則為 .mp3（可一併移入 .srt）
```

### 4. （選填）預覽你的黑膠 Shorts 影片
```bash
.venv/bin/python youtube/render_short.py 你的角色名
```
確認 `output/youtube/` 產出的影片畫面與音質正常（請勿將 `.mp4` commit 進 Git）。

### 5. 提交 Pull Request
提交 PR 時請保留 PR 範本中的檢查清單，合併後你的角色就會收錄進官方角色庫並登上 [YouTube 聲音黑膠館](https://www.youtube.com/channel/UCWwyQTa1B8HYHYGS2McjrOA)！
