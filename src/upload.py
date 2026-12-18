"""YouTube Data API v3 업로드 (무료, 기본 할당량: 하루 업로드 호출 100회)."""
import datetime as dt
import os

import config


def youtube_client():
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    creds = Credentials(
        token=None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"],
        client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"],
        token_uri="https://oauth2.googleapis.com/token",
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def upload(yt, path, title, description, tags, index=0):
    from googleapiclient.http import MediaFileUpload
    status = {"privacyStatus": config.PRIVACY_STATUS, "selfDeclaredMadeForKids": False}
    if config.STAGGER_HOURS > 0:
        # 예약 공개: 비공개로 올린 뒤 publishAt 시각에 공개 (심사 통과한 프로젝트에서만 의미 있음)
        when = dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=30, hours=config.STAGGER_HOURS * index)
        status = {"privacyStatus": "private", "publishAt": when.strftime("%Y-%m-%dT%H:%M:%SZ"),
                  "selfDeclaredMadeForKids": False}
    body = {
        "snippet": {"title": title[:100], "description": description[:4900],
                    "tags": tags[:15], "categoryId": config.CATEGORY_ID, "defaultLanguage": "ko"},
        "status": status,
    }
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(path, mimetype="video/mp4", resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    return resp["id"]
