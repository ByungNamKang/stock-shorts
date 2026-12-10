# 주식 쇼츠 자동 생성·업로드 (무료 구성)

평일 장 마감 후(16:40 KST) GitHub Actions가 자동으로 실행되어 주식 쇼츠 10편을 만들고 유튜브에 올립니다.

| 단계 | 사용 도구 (전부 무료) |
|---|---|
| 시세 | yfinance (Yahoo Finance 종가) |
| 뉴스 맥락 | Google 뉴스 RSS (제목만 참고, 문장은 AI가 새로 씀) |
| 대본 | Gemini API 무료 등급 (실패 시 데이터 기반 기본 대본) |
| 음성 | edge-tts (Microsoft Edge 온라인 TTS, 키 불필요) |
| 영상 | matplotlib + Pillow + ffmpeg (1080x1920, 약 30~45초) |
| 업로드 | YouTube Data API v3 |
| 자동 실행 | GitHub Actions (공개 저장소는 무료 무제한, 비공개는 월 2,000분) |

하루 10편 구성: 국내 증시 마감 · 간밤 미국 증시 · 원/달러 환율 + 관심 종목 중 그날 등락률이 가장 큰 7개 종목. 종목 목록과 채널 이름은 `config.py`에서 바꿉니다.

---

## 1. 저장소 만들기
1. GitHub에서 새 저장소를 만들고 이 폴더의 파일을 전부 올립니다. (`.github/workflows/daily.yml` 포함)

## 2. Gemini API 키 (무료)
1. https://aistudio.google.com 에서 **Get API key** → 키 생성
2. 저장소 **Settings → Secrets and variables → Actions → New repository secret**
   - `GEMINI_API_KEY` = 발급받은 키
3. (선택) 같은 화면의 **Variables** 탭에 `GEMINI_MODEL` 을 추가해 AI Studio에 보이는 무료 Flash 모델 ID를 넣으세요. 비워 두면 `gemini-flash-latest` 를 씁니다.

## 3. YouTube 업로드 권한
1. https://console.cloud.google.com 에서 새 프로젝트 생성
2. **API 및 서비스 → 라이브러리 → YouTube Data API v3 → 사용**
3. **OAuth 동의 화면**: 외부(External) 선택, 앱 이름·이메일 입력, 범위에 `youtube.upload` 추가, 테스트 사용자에 채널 계정 추가
   - ⚠️ 그다음 **게시 상태를 '프로덕션(In production)'으로 변경**하세요. '테스트' 상태로 두면 refresh token이 **7일마다 만료**되어 업로드가 멈춥니다. (본인 계정만 쓰면 Google 앱 검증 없이도 경고 화면만 넘기면 됩니다.)
4. **사용자 인증 정보 → OAuth 클라이언트 ID → 데스크톱 앱** 생성 → JSON 다운로드 → `client_secret.json` 으로 저장
5. 내 PC에서 한 번 실행:
   ```
   pip install google-auth-oauthlib
   python tools/get_refresh_token.py
   ```
6. 출력된 `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` 을 GitHub Secrets에 등록
   (`client_secret.json` 은 저장소에 올리지 마세요. `.gitignore`에 들어 있습니다.)

## 4. 테스트 실행
1. 저장소 **Actions → daily-stock-shorts → Run workflow**
   - `upload` 체크 해제 → 영상만 만들어 **Artifacts**(3일 보관)로 저장. 먼저 영상을 내려받아 확인하세요.
   - 확인이 끝나면 `upload` 체크 후 실행 → 실제 업로드
2. 이후에는 평일마다 자동 실행됩니다. 휴장일(코스피 데이터가 없는 날)은 자동으로 건너뜁니다.

로컬 테스트: `pip install -r requirements.txt` 후
`python main.py --mock --limit 2` (인터넷 없이 렌더링만), `python main.py --no-upload` (실데이터, 업로드 없음)

---

## 꼭 알아야 할 제한
- **공개 업로드에는 API 심사가 필요**: 2020년 7월 이후 만든 API 프로젝트는 심사(audit) 전까지 API로 올린 영상이 **비공개로 고정**됩니다. 심사 전에는 YouTube Studio에서 직접 공개로 바꿔야 합니다. 공개 자동 업로드를 원하면 Google의 *YouTube API Services – Audit and Quota Extension Form* 으로 심사를 신청하세요.
- **예약 공개**: 심사 통과 후 Variables에 `PRIVACY_STATUS=public` 또는 `STAGGER_HOURS=1` (1시간 간격 예약 공개)을 설정하면 10편이 한꺼번에 올라가지 않고 나눠 공개됩니다.
- **수익화**: YouTube는 템플릿으로 찍어 낸 대량·반복 콘텐츠를 수익화 대상에서 제외합니다. 이 코드는 종목마다 다른 데이터·뉴스·해설로 대본을 매번 새로 쓰게 했지만, 수익화를 노린다면 가끔 직접 만든 분석 영상을 섞는 등 채널 고유성을 더하는 편이 안전합니다.
- **투자 정보 책임**: 모든 영상과 설명에 투자 권유가 아니라는 문구가 들어갑니다. AI는 데이터에 있는 숫자만 쓰도록 지시했지만, 가끔 업로드된 영상을 직접 확인하세요.
- **무료 서비스 변동**: yfinance·edge-tts는 비공식 도구라 서비스 쪽 변경으로 갑자기 멈출 수 있습니다. 실패하면 Actions 로그와 `report.json`을 확인하세요.
- **GitHub 예약 실행 중지**: 공개 저장소에 60일 동안 커밋이 없으면 예약 실행이 자동으로 꺼집니다. 가끔 아무 파일이나 수정해 커밋해 주세요.
