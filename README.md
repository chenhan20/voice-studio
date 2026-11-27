# voice-studio

個人短影音免費配音工作站，支援：
- **雲端零耗能 (`edge-tts`)**：秒出 `.mp3` + `.srt` 對齊字幕，適合日更與快節奏短影音。
- **Mac 本機離線 (`mlx-audio` / `Qwen3-TTS`)**：Apple Silicon 原生加速，支援演技指令與 3 秒聲音克隆。

## 目錄結構
- `voices.json`：角色資料庫（目前已收錄 **正經哥**、**谷歌小姐**）
- `speak.py`：統一配音入口（支援直接輸入文字或 `.txt` 檔）
- `samples/`：已定案角色的參考試聽檔
- `references/`：放聲音克隆用的 5～10 秒乾淨參考音檔
- `output/`：每次生成的音檔與字幕輸出區

## 快速使用

```bash
# 查看所有可用角色
.venv/bin/python speak.py

# 用指定角色配音（自動輸出 MP3 + SRT 到 output/）
.venv/bin/python speak.py 正經哥 "今天來拆解這波經典戰術。"
.venv/bin/python speak.py 谷歌小姐 "不是吧兄弟，這波操作我真的看傻了！"

# 直接讀取文案檔並指定輸出檔名
.venv/bin/python speak.py 谷歌小姐 script.txt ep01
```
