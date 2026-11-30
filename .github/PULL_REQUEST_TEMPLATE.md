## 新增角色資訊

- **角色名稱**：
- **使用引擎**：`edge-tts` / `mlx-qwen3-design`
- **風格標籤 (`tag`)**：
- **試聽台詞 (`sample_text`)**：
- **適用場景說明**：

## 投稿前檢查清單

- [ ] 已在 `voices.json` 新增角色設定（含 `tag`、`accent`、`author`、`sample_text`、`description`）
- [ ] 已將試聽音檔放入 `samples/<角色名>.wav` 或 `.mp3`
- [ ] 本機已用 `speak.py` 測試生成正常，且語音內容不含侵權、仇恨或未授權真人克隆聲紋
- [ ] 未誤提交 `output/` 影片檔或任何 API 金鑰（`client_secret.json` / `token.json`）
