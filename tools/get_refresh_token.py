"""한 번만 내 PC에서 실행: YouTube 업로드 권한용 refresh token 발급.

1) Google Cloud Console에서 받은 OAuth 클라이언트 JSON을 client_secret.json 으로 이 폴더 옆에 저장
2) pip install google-auth-oauthlib
3) python tools/get_refresh_token.py  → 브라우저에서 채널 계정으로 로그인·허용
4) 출력된 세 값을 GitHub Secrets에 등록
"""
import json
from google_auth_oauthlib.flow import InstalledAppFlow

flow = InstalledAppFlow.from_client_secrets_file(
    "client_secret.json", scopes=["https://www.googleapis.com/auth/youtube.upload"])
creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
info = json.load(open("client_secret.json"))
info = info.get("installed") or info.get("web")
print("\nGitHub Secrets에 아래 세 값을 등록하세요:\n")
print("YT_CLIENT_ID     =", info["client_id"])
print("YT_CLIENT_SECRET =", info["client_secret"])
print("YT_REFRESH_TOKEN =", creds.refresh_token)
