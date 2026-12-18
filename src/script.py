"""Gemini 무료 API로 쇼츠 대본 작성. 실패하면 데이터 기반 기본 대본으로 대체."""
import json
import os
import re
import time

import requests

import config


def _fmt(v, cur=""):
    if v is None:
        return "-"
    if cur == "원" or abs(v) >= 1000:
        return f"{v:,.0f}{cur}"
    return f"{v:,.2f}{cur}"


def facts_text(topic: dict) -> str:
    lines = []
    for name, s in topic["stats"].items():
        cur = topic.get("currency", "")
        lines.append(
            f"- {name} ({s['date']} 종가 기준): {_fmt(s['last'], cur)}, 전일 대비 {s['change']:+,.2f} ({s['pct']:+.2f}%), "
            f"5거래일 {s['pct_5d']:+.2f}%, 약 1개월 {s['pct_1m']:+.2f}%, "
            f"6개월 최고 {_fmt(s['high_6m'], cur)} / 최저 {_fmt(s['low_6m'], cur)}, 6개월 고점 대비 {s['from_high_pct']:+.2f}%"
        )
    return "\n".join(lines)


PROMPT = """너는 한국어 주식 쇼츠 채널의 대본 작가다. 아래 '사실 데이터'와 '최근 뉴스 제목'만 근거로 40초 분량의 세로 쇼츠 대본을 써라.

규칙:
1. 숫자는 사실 데이터에 있는 것만 쓴다. 새 숫자를 지어내지 않는다. 숫자는 읽기 쉽게 반올림해도 된다.
2. 뉴스 제목의 문장을 그대로 옮기지 말고 네 말로 요약한다. 등락 원인이 뉴스로 분명하지 않으면 "뚜렷한 원인은 확인되지 않았다"처럼 솔직하게 말한다.
3. 매수·매도 추천, 목표가, 미래 주가 예측은 하지 않는다.
4. 첫 문장은 시청자를 붙잡는 짧은 훅. 전체 6~8문장, 문장당 35자 이내, 구어체 존댓말.
5. 매번 같은 틀로 쓰지 말고, 이 종목/지수만의 포인트(최근 추세, 고점 대비 위치 등)를 하나 골라 해설한다.
6. 마지막 문장은 짧은 마무리 질문이나 한 줄 정리.

출력은 JSON 하나만:
{{"title": "유튜브 제목(40자 이내, 이모지 1개 이하)", "lines": ["문장1", ...], "tags": ["태그", ...], "summary": "설명란용 2문장 요약"}}

주제: {title}
사실 데이터:
{facts}
최근 뉴스 제목:
{news}
"""


def gemini_script(topic: dict) -> dict | None:
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        return None
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{config.GEMINI_MODEL}:generateContent"
    body = {
        "contents": [{"parts": [{"text": PROMPT.format(
            title=topic["title"], facts=facts_text(topic),
            news="\n".join(f"- {h}" for h in topic["news"]) or "- (없음)")}]}],
        "generationConfig": {"temperature": 0.9, "responseMimeType": "application/json"},
    }
    for attempt in range(3):
        try:
            r = requests.post(url, params={"key": key}, json=body, timeout=60)
            if r.status_code == 429:
                time.sleep(30 * (attempt + 1))
                continue
            r.raise_for_status()
            text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            data = json.loads(re.search(r"\{.*\}", text, re.S).group(0))
            lines = [l.strip() for l in data["lines"] if l.strip()]
            if 4 <= len(lines) <= 10:
                data["lines"] = lines
                return data
        except Exception as e:
            print("  Gemini 오류:", e)
            time.sleep(5)
    return None


def fallback_script(topic: dict) -> dict:
    name, s = next(iter(topic["stats"].items()))
    cur = topic.get("currency", "")
    up = s["pct"] >= 0
    trend = "상승" if (s["pct_1m"] or 0) >= 0 else "하락"
    lines = [
        f"{name}, 오늘 {abs(s['pct']):.1f}% {'올랐습니다' if up else '내렸습니다'}.",
        f"종가는 {_fmt(s['last'], cur)}입니다.",
        f"최근 5거래일로 보면 {s['pct_5d']:+.1f}% 움직였고요.",
        f"한 달 기준으로는 {trend} 흐름입니다.",
        f"6개월 고점과 비교하면 {s['from_high_pct']:+.1f}% 위치예요.",
        "뚜렷한 원인은 관련 뉴스를 함께 확인해 보세요.",
        "여러분은 이 흐름, 어떻게 보시나요?",
    ]
    return {"title": f"{name} 오늘 {s['pct']:+.1f}%, 지금 위치는?", "lines": lines,
            "tags": [name, "주식", "증시"], "summary": f"{name}의 {s['date']} 종가와 최근 흐름을 정리했습니다."}


def make_script(topic: dict, use_ai: bool = True) -> dict:
    data = gemini_script(topic) if use_ai else None
    if data:
        time.sleep(config.GEMINI_SLEEP_SEC)
    else:
        data = fallback_script(topic)
        data["fallback"] = True
    return data
