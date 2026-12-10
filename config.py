"""채널 설정: 여기만 고치면 종목, 개수, 목소리 등을 바꿀 수 있습니다."""
import os

CHANNEL_NAME = "오늘의 주식 1분"          # 영상 상단에 표시되는 채널 이름
VIDEOS_PER_DAY = 10                       # 하루에 만들 영상 수

# 지수/환율 브리핑 (영상 1개씩)
INDEX_BRIEFS = [
    {"id": "kr_market", "title": "국내 증시 마감",   "tickers": {"^KS11": "코스피", "^KQ11": "코스닥"}},
    {"id": "us_market", "title": "간밤 미국 증시",   "tickers": {"^GSPC": "S&P 500", "^IXIC": "나스닥", "^DJI": "다우존스"}},
    {"id": "fx",        "title": "원·달러 환율",     "tickers": {"KRW=X": "원/달러 환율"}},
]

# 개별 종목 후보: 매일 등락률이 큰 순서로 골라 나머지 영상을 채웁니다.
WATCHLIST = {
    # 국내
    "005930.KS": "삼성전자", "000660.KS": "SK하이닉스", "373220.KS": "LG에너지솔루션",
    "207940.KS": "삼성바이오로직스", "005380.KS": "현대차", "000270.KS": "기아",
    "035420.KS": "NAVER", "035720.KS": "카카오", "068270.KS": "셀트리온",
    "105560.KS": "KB금융", "055550.KS": "신한지주", "012330.KS": "현대모비스",
    "051910.KS": "LG화학", "006400.KS": "삼성SDI", "028260.KS": "삼성물산",
    "247540.KQ": "에코프로비엠", "086520.KQ": "에코프로",
    # 미국
    "AAPL": "애플", "MSFT": "마이크로소프트", "NVDA": "엔비디아", "GOOGL": "알파벳",
    "AMZN": "아마존", "META": "메타", "TSLA": "테슬라", "AVGO": "브로드컴",
    "AMD": "AMD", "NFLX": "넷플릭스", "PLTR": "팔란티어",
}

# 무료 API / 도구 설정
def env(name, default):
    """GitHub Actions는 등록 안 한 변수도 빈 문자열로 넘기므로, 빈 값이면 기본값 사용."""
    v = (os.getenv(name) or "").strip()
    return v if v else default


GEMINI_MODEL = env("GEMINI_MODEL", "gemini-flash-latest")  # AI Studio에 보이는 무료 모델 ID로 바꿔도 됨
GEMINI_SLEEP_SEC = 15                      # 무료 등급 분당 요청 제한 대비 대기
TTS_VOICE = env("TTS_VOICE", "ko-KR-InJoonNeural")   # 여성: ko-KR-SunHiNeural
TTS_RATE = "+12%"                          # 쇼츠용으로 약간 빠르게

# 업로드 설정
PRIVACY_STATUS = env("PRIVACY_STATUS", "private").lower()   # 심사 전 API 프로젝트는 어차피 비공개로 고정됨
if PRIVACY_STATUS not in ("private", "unlisted", "public"):
    PRIVACY_STATUS = "private"
try:
    STAGGER_HOURS = float(env("STAGGER_HOURS", "0"))       # >0 이면 공개 예약 시간을 이 간격으로 분산(심사 통과 후 사용)
except ValueError:
    STAGGER_HOURS = 0.0
CATEGORY_ID = "25"                         # 뉴스/정치 (교육은 "27")

DISCLAIMER = "본 영상은 정보 제공 목적이며 투자 권유가 아닙니다. 투자 판단과 책임은 본인에게 있습니다."

W, H = 1080, 1920
OUT_DIR = env("OUT_DIR", "output")
