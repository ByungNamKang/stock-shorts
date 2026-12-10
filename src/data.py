"""시세(yfinance)와 뉴스 헤드라인(Google 뉴스 RSS) 수집 — 모두 무료, API 키 불필요."""
import datetime as dt
import urllib.parse

import feedparser
import numpy as np
import pandas as pd

import config

KST = dt.timezone(dt.timedelta(hours=9))


def _stats(close: pd.Series) -> dict:
    close = close.dropna()
    last, prev = float(close.iloc[-1]), float(close.iloc[-2])

    def pct_ago(n):
        return (last / float(close.iloc[-1 - n]) - 1) * 100 if len(close) > n else None

    return {
        "date": close.index[-1].strftime("%Y-%m-%d"),
        "last": last,
        "change": last - prev,
        "pct": (last / prev - 1) * 100,
        "pct_5d": pct_ago(5),
        "pct_1m": pct_ago(21),
        "high_6m": float(close.max()),
        "low_6m": float(close.min()),
        "from_high_pct": (last / float(close.max()) - 1) * 100,
    }


def headlines(query: str, n: int = 5) -> list[str]:
    url = "https://news.google.com/rss/search?q=" + urllib.parse.quote(query) + "&hl=ko&gl=KR&ceid=KR:ko"
    try:
        feed = feedparser.parse(url)
        # 제목만 사용(본문은 가져오지 않음). 대본은 AI가 새로 씀.
        return [e.title for e in feed.entries[:n]]
    except Exception:
        return []


def fetch_closes(tickers: list[str]) -> pd.DataFrame:
    import yfinance as yf
    df = yf.download(tickers, period="6mo", interval="1d", auto_adjust=True,
                     progress=False, group_by="column", threads=True)
    close = df["Close"] if isinstance(df.columns, pd.MultiIndex) else df[["Close"]].rename(columns={"Close": tickers[0]})
    return close


def build_topics(mock: bool = False) -> list[dict]:
    idx_tickers = [t for b in config.INDEX_BRIEFS for t in b["tickers"]]
    all_tickers = idx_tickers + list(config.WATCHLIST)
    closes = mock_closes(all_tickers) if mock else fetch_closes(all_tickers)

    topics = []
    for b in config.INDEX_BRIEFS:
        series = {name: closes[t].dropna() for t, name in b["tickers"].items() if t in closes and closes[t].notna().sum() > 25}
        if not series:
            continue
        topics.append({
            "kind": "index", "id": b["id"], "title": b["title"],
            "series": series, "stats": {k: _stats(v) for k, v in series.items()},
            "news": [] if mock else headlines(b["title"] + " 마감"),
        })

    # 개별 종목: 당일 등락률 절댓값이 큰 순서
    movers = []
    for t, name in config.WATCHLIST.items():
        if t not in closes or closes[t].notna().sum() < 25:
            continue
        s = _stats(closes[t])
        movers.append((abs(s["pct"]), t, name, s))
    movers.sort(reverse=True)

    n_stock = max(0, config.VIDEOS_PER_DAY - len(topics))
    for _, t, name, s in movers[:n_stock]:
        topics.append({
            "kind": "stock", "id": t.replace(".", "_"), "title": name, "ticker": t,
            "currency": "원" if t.endswith((".KS", ".KQ")) else "달러",
            "series": {name: closes[t].dropna()}, "stats": {name: s},
            "news": [] if mock else headlines(f"{name} 주가"),
        })
    return topics[: config.VIDEOS_PER_DAY]


def kr_market_open_today(mock: bool = False) -> bool:
    """오늘(한국시간) 코스피 데이터가 있으면 거래일로 판단."""
    if mock:
        return True
    today = dt.datetime.now(KST).strftime("%Y-%m-%d")
    c = fetch_closes(["^KS11"])
    return c.dropna().index[-1].strftime("%Y-%m-%d") == today


def mock_closes(tickers):
    rng = np.random.default_rng(7)
    idx = pd.bdate_range(end=dt.date.today(), periods=126)
    data = {}
    for i, t in enumerate(tickers):
        base = 100 + i * 37
        data[t] = base * np.exp(np.cumsum(rng.normal(0.0005, 0.018, len(idx))))
    return pd.DataFrame(data, index=idx)
