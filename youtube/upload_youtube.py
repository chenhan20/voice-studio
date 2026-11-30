"""Upload rendered YouTube Shorts from output/youtube/ via YouTube Data API v3.

Setup:
  1. In Google Cloud Console, enable "YouTube Data API v3" and create an OAuth 2.0 Desktop App credential.
  2. Download the JSON file and save it as: youtube/secrets/client_secret.json
  3. Run:
     .venv/bin/python youtube/upload_youtube.py --dry-run --all
     .venv/bin/python youtube/upload_youtube.py 熱血球評 --privacy unlisted
     .venv/bin/python youtube/upload_youtube.py --all --privacy public
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
META_DIR = ROOT_DIR / "youtube" / "metadata"
SECRETS_DIR = ROOT_DIR / "youtube" / "secrets"
CLIENT_SECRET_FILE = SECRETS_DIR / "client_secret.json"
TOKEN_FILE = SECRETS_DIR / "token.json"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def get_authenticated_service():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    if not CLIENT_SECRET_FILE.is_file():
        raise SystemExit(
            f"找不到 OAuth 憑證：{CLIENT_SECRET_FILE}\n"
            "請先依 youtube/README.md 說明，在 Google Cloud Console 下載 Desktop App OAuth JSON 並放到此路徑。"
        )

    creds = None
    if TOKEN_FILE.is_file():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET_FILE), SCOPES)
            creds = flow.run_local_server(port=0)
        SECRETS_DIR.mkdir(parents=True, exist_ok=True)
        TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")

    return build("youtube", "v3", credentials=creds)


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


def main() -> None:
    parser = argparse.ArgumentParser(description="Upload voice-studio Shorts to YouTube")
    parser.add_argument("character", nargs="?", help="角色名稱（與 --all 擇一）")
    parser.add_argument("--all", action="store_true", help="批次上傳全部已輸出的 Shorts")
    parser.add_argument(
        "--privacy",
        choices=("unlisted", "private", "public"),
        default="unlisted",
        help="預設為 unlisted（不公開），確認沒問題再改公開",
    )
    parser.add_argument("--dry-run", action="store_true", help="只印出將上傳的清單，不實際呼叫 API")
    args = parser.parse_args()

    if not args.all and not args.character:
        parser.print_help()
        sys.exit(1)

    metas = load_meta_files(args.character, args.all)

    if args.dry_run:
        for m in metas:
            print(f"[dry-run] #{m['index']:02d} {m['character']} | {m['video_path']} | {m['title']} ({args.privacy})")
        return

    youtube = get_authenticated_service()
    for m in metas:
        upload_one(youtube, m, privacy=args.privacy)


if __name__ == "__main__":
    main()
