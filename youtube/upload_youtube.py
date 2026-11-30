"""Upload rendered YouTube Shorts from output/youtube/ via YouTube Data API v3.

Secrets location (kept outside the git repo for safety):
  Default: ~/.config/voice-studio-youtube/  (override with env VOICE_STUDIO_YT_DIR)
  Files:   client_secret.json (chmod 600), token.json (chmod 600), uploaded.json

Usage:
  .venv/bin/python youtube/upload_youtube.py --dry-run --all
  .venv/bin/python youtube/upload_youtube.py 正經哥 --privacy unlisted
  .venv/bin/python youtube/upload_youtube.py --all --limit 5 --privacy public
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
META_DIR = ROOT_DIR / "youtube" / "metadata"
DEFAULT_SECRETS_DIR = Path(
    os.environ.get("VOICE_STUDIO_YT_DIR", str(Path.home() / ".config" / "voice-studio-youtube"))
).expanduser()
FALLBACK_SECRETS_DIR = ROOT_DIR / "youtube" / "secrets"

SCOPES = [
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.upload",
]


def resolve_secrets_dir() -> Path:
    if (DEFAULT_SECRETS_DIR / "client_secret.json").is_file():
        return DEFAULT_SECRETS_DIR
    if (FALLBACK_SECRETS_DIR / "client_secret.json").is_file():
        return FALLBACK_SECRETS_DIR
    return DEFAULT_SECRETS_DIR


def get_authenticated_service(secrets_dir: Path):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    client_secret_file = secrets_dir / "client_secret.json"
    token_file = secrets_dir / "token.json"

    if not client_secret_file.is_file():
        raise SystemExit(
            f"找不到 OAuth 憑證：{client_secret_file}\n"
            "請將 Desktop App OAuth JSON 存到該路徑（chmod 600），或透過 VOICE_STUDIO_YT_DIR 指定資料夾。"
        )

    creds = None
    if token_file.is_file():
        creds = Credentials.from_authorized_user_file(str(token_file), SCOPES)
        if creds and not creds.has_scopes(SCOPES):
            creds = None
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(client_secret_file), SCOPES)
            creds = flow.run_local_server(port=0)
        secrets_dir.mkdir(parents=True, exist_ok=True)
        os.chmod(secrets_dir, 0o700)
        token_file.write_text(creds.to_json(), encoding="utf-8")
        os.chmod(token_file, 0o600)

    return build("youtube", "v3", credentials=creds)


def verify_channel(youtube, expected_channel: str | None) -> tuple[str, str]:
    resp = youtube.channels().list(part="snippet", mine=True).execute()
    items = resp.get("items", [])
    if not items:
        raise SystemExit("授權的帳號下找不到任何 YouTube 頻道，請確認授權時有選對頻道。")
    ch_id = items[0]["id"]
    ch_title = items[0]["snippet"]["title"]
    print(f"[channel] 已連線頻道：{ch_title} ({ch_id})")
    if expected_channel and ch_id != expected_channel:
        raise SystemExit(
            f"頻道 ID 不符！目前授權的是 {ch_title} ({ch_id})，但預期為 {expected_channel}。\n"
            "為避免上傳到錯的頻道，已中止。請刪除 token.json 後重新授權並選擇正確的品牌頻道。"
        )
    return ch_id, ch_title


def load_uploaded_ledger(secrets_dir: Path) -> dict[str, dict]:
    ledger_path = secrets_dir / "uploaded.json"
    if ledger_path.is_file():
        return json.loads(ledger_path.read_text(encoding="utf-8"))
    return {}


def save_uploaded_ledger(secrets_dir: Path, ledger: dict[str, dict]) -> None:
    ledger_path = secrets_dir / "uploaded.json"
    secrets_dir.mkdir(parents=True, exist_ok=True)
    ledger_path.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")


def load_meta_files(character: str | None, all_chars: bool) -> list[dict]:
    files = sorted(META_DIR.glob("*.json"))
    if not files:
        raise SystemExit("找不到任何 metadata，請先執行：.venv/bin/python youtube/render_short.py --all")
    metas = [json.loads(f.read_text(encoding="utf-8")) for f in files]
    if all_chars:
        return metas
    matched = [m for m in metas if m.get("character") == character]
    if not matched:
        avail = "、".join(m.get("character", "") for m in metas)
        raise SystemExit(f"找不到角色「{character}」的影片 metadata，可用：{avail}")
    return matched


def upload_one(youtube, meta: dict, privacy: str) -> str:
    from googleapiclient.http import MediaFileUpload

    video_path = ROOT_DIR / meta["video_path"]
    if not video_path.is_file():
        raise FileNotFoundError(f"找不到影片檔：{video_path}")

    body = {
        "snippet": {
            "title": meta["title"][:100],
            "description": meta["description"],
            "tags": meta.get("tags", []),
            "categoryId": meta.get("category_id", "22"),
            "defaultLanguage": "zh-Hant",
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
        },
    }
    media = MediaFileUpload(str(video_path), chunksize=-1, resumable=True, mimetype="video/mp4")
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = request.execute()
    video_id = response["id"]
    print(f"[uploaded] {meta['character']} -> https://youtube.com/shorts/{video_id} ({privacy})")
    return video_id


def update_existing(youtube, video_id: str, meta: dict, privacy: str) -> str:
    body = {
        "id": video_id,
        "snippet": {
            "title": meta["title"][:100],
            "description": meta["description"],
            "tags": meta.get("tags", []),
            "categoryId": meta.get("category_id", "22"),
            "defaultLanguage": "zh-Hant",
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
        },
    }
    resp = youtube.videos().update(part="snippet,status", body=body).execute()
    print(f"[updated] {meta['character']} ({video_id}) -> {resp['snippet']['title']} ({privacy})")
    return video_id


def main() -> None:
    parser = argparse.ArgumentParser(description="Upload or update voice-studio Shorts on YouTube")
    parser.add_argument("character", nargs="?", help="角色名稱（與 --all 擇一）")
    parser.add_argument("--all", action="store_true", help="批次上傳全部尚未上傳的 Shorts")
    parser.add_argument(
        "--privacy",
        choices=("unlisted", "private", "public"),
        default="unlisted",
        help="預設為 unlisted（不公開），確認沒問題再改公開",
    )
    parser.add_argument("--limit", type=int, default=0, help="最多上傳幾支（0 表示不限，預設免費配額每日最多 6 支）")
    parser.add_argument("--expected-channel", help="安全檢查：指定預期的 YouTube 頻道 ID，避免誤傳到其他頻道")
    parser.add_argument("--update-video", help="更新已上傳影片的標題、說明、標籤與公開狀態（需搭配單一角色名稱）")
    parser.add_argument("--force", action="store_true", help="忽略已上傳紀錄，強制重新上傳")
    parser.add_argument("--dry-run", action="store_true", help="只印出將上傳的清單，不實際呼叫 API")
    args = parser.parse_args()

    if not args.all and not args.character:
        parser.print_help()
        sys.exit(1)

    secrets_dir = resolve_secrets_dir()
    ledger = load_uploaded_ledger(secrets_dir)
    metas = load_meta_files(args.character, args.all)

    if args.update_video:
        if len(metas) != 1:
            raise SystemExit("--update-video 只能搭配單一角色使用")
        m = metas[0]
        if args.dry_run:
            print(f"[dry-run update] {args.update_video} <- {m['title']} ({args.privacy})")
            return
        youtube = get_authenticated_service(secrets_dir)
        ch_id, _ = verify_channel(youtube, args.expected_channel)
        update_existing(youtube, args.update_video, m, privacy=args.privacy)
        ledger[m["character"]] = {
            "video_id": args.update_video,
            "url": f"https://youtube.com/shorts/{args.update_video}",
            "channel_id": ch_id,
            "privacy": args.privacy,
        }
        save_uploaded_ledger(secrets_dir, ledger)
        return

    if not args.force:
        metas = [m for m in metas if m["character"] not in ledger]
    if args.limit > 0:
        metas = metas[: args.limit]

    if not metas:
        print("[done] 所有指定的角色都已經上傳過了（若要重傳請加 --force）。")
        return

    if args.dry_run:
        for m in metas:
            print(f"[dry-run] #{m['index']:02d} {m['character']} | {m['video_path']} | {m['title']} ({args.privacy})")
        return

    youtube = get_authenticated_service(secrets_dir)
    ch_id, _ = verify_channel(youtube, args.expected_channel)

    for m in metas:
        video_id = upload_one(youtube, m, privacy=args.privacy)
        ledger[m["character"]] = {
            "video_id": video_id,
            "url": f"https://youtube.com/shorts/{video_id}",
            "channel_id": ch_id,
            "privacy": args.privacy,
        }
        save_uploaded_ledger(secrets_dir, ledger)


if __name__ == "__main__":
    main()
