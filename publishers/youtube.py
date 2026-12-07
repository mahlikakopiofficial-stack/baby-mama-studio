import os
from pathlib import Path


def upload_video(path: str, title: str, description: str) -> dict:
    """Resumable YouTube upload. OAuth secret/token files are local-only."""
    privacy = os.getenv("YOUTUBE_PRIVACY_STATUS", "private").lower()
    if privacy not in {"private", "unlisted", "public"}:
        raise RuntimeError("YOUTUBE_PRIVACY_STATUS must be private, unlisted or public.")
    client_file = Path(os.getenv("YOUTUBE_CLIENT_SECRETS", "secrets/youtube-client.json"))
    token_file = Path(os.getenv("YOUTUBE_TOKEN_PATH", "secrets/youtube-token.json"))
    if not client_file.is_file():
        raise RuntimeError(f"YouTube OAuth client file missing: {client_file}")
    if not Path(path).is_file():
        raise FileNotFoundError(path)
    try:
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
        from google_auth_oauthlib.flow import InstalledAppFlow
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
    except ImportError as exc:
        raise RuntimeError("Install optional upload packages with: pip install -r requirements-publish.txt") from exc

    scopes = ["https://www.googleapis.com/auth/youtube.upload"]
    credentials = None
    if token_file.is_file():
        credentials = Credentials.from_authorized_user_file(str(token_file), scopes)
    if credentials and credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
    if not credentials or not credentials.valid:
        flow = InstalledAppFlow.from_client_secrets_file(str(client_file), scopes)
        credentials = flow.run_local_server(port=0)
        token_file.parent.mkdir(parents=True, exist_ok=True)
        token_file.write_text(credentials.to_json(), encoding="utf-8")

    youtube = build("youtube", "v3", credentials=credentials)
    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "categoryId": os.getenv("YOUTUBE_CATEGORY_ID", "22"),
            "tags": ["Baby Mama", "Baby Papa", "family friendly", "learning"]
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": True
        }
    }
    if os.getenv("YOUTUBE_CONTAINS_SYNTHETIC_MEDIA", "false").lower() in {"1", "true", "yes"}:
        body["status"]["containsSyntheticMedia"] = True
    media = MediaFileUpload(path, chunksize=-1, resumable=True, mimetype="video/mp4")
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        _, response = request.next_chunk()
    return {"video_id": response["id"], "privacy_status": privacy, "made_for_kids": True}
