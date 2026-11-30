# YouTube 聲音黑膠館自動化工具

將 `voices.json` 中的每個配音角色，自動轉成 **9:16 極簡黑膠／Podcast 風格 YouTube Shorts (`.mp4`)**，並可透過 YouTube Data API v3 一鍵批次上傳。

## 快速上手

### 1. 安裝 YouTube 擴充套件
```bash
uv pip install --python .venv/bin/python -e ".[youtube]"
# 或
uv pip install --python .venv/bin/python pillow imageio-ffmpeg google-api-python-client google-auth-oauthlib
```

### 2. 產生角色 Shorts 影片與上架文案
```bash
# 一次輸出 voices.json 裡全部角色
.venv/bin/python youtube/render_short.py --all

# 或只輸出單一角色
.venv/bin/python youtube/render_short.py 熱血球評
```
產出位置：
- 影片檔：`output/youtube/01_正經哥.mp4` ...
- 上架標題與說明：`youtube/metadata/ALL_SHORTS.md`（以及各角色的 `.json`）

### 3. 上傳到 YouTube（兩種方式）

#### 方式 A：手動上傳（最快，免設 API）
1. 前往 [建立 YouTube 頻道](https://www.youtube.com/create_channel) 並套用 `youtube/assets/avatar.png`、`youtube/assets/banner.png`（文案見 `youtube/channel_branding.md`）。
2. 把 `output/youtube/*.mp4` 拖進 YouTube Studio，對照 `youtube/metadata/ALL_SHORTS.md` 貼上標題與說明即可。

#### 方式 B：用 API 批次自動上傳
1. 到 [Google Cloud Console](https://console.cloud.google.com/) 建立專案，啟用 **YouTube Data API v3**。
2. 建立 **OAuth 2.0 Client ID（Desktop app）**，下載 JSON 並存到：
   `youtube/secrets/client_secret.json`（已加入 `.gitignore`，不會外洩到 GitHub）。
3. 先用 `--dry-run` 確認清單：
   ```bash
   .venv/bin/python youtube/upload_youtube.py --dry-run --all
   ```
4. 開始上傳（預設 `--privacy unlisted`，確認無誤後可改 `--privacy public`）：
   ```bash
   .venv/bin/python youtube/upload_youtube.py --all --privacy unlisted
   ```
