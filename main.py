"""하루치 주식 쇼츠 생성 + 업로드.

사용법:
  python main.py               # 실제 데이터로 생성 후 업로드
  python main.py --no-upload   # 생성만 (output/ 폴더 확인용)
  python main.py --mock        # 인터넷 없이 가짜 데이터·무음으로 렌더링 테스트
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
import config  # noqa: E402
from data import build_topics, kr_market_open_today  # noqa: E402
from render import render_video  # noqa: E402
from script import make_script  # noqa: E402
from tts import synth  # noqa: E402


def description(topic, sc):
    news = "\n".join(f"· {h}" for h in topic["news"][:3])
    return (f"{sc.get('summary', '')}\n\n"
            + (f"참고한 최근 뉴스 제목:\n{news}\n\n" if news else "")
            + "데이터: Yahoo Finance(종가 기준)\n"
            + "이 영상의 대본과 음성은 AI 도구로 작성·합성되었습니다.\n\n"
            + config.DISCLAIMER + "\n\n#Shorts #주식 #" + topic["title"].replace(" ", ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--no-upload", action="store_true")
    ap.add_argument("--force", action="store_true", help="휴장일이어도 실행")
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args()

    if not a.force and not kr_market_open_today(a.mock):
        print("오늘은 국내 증시 휴장일로 판단되어 건너뜁니다.")
        return

    topics = build_topics(a.mock)[: a.limit or config.VIDEOS_PER_DAY]
    print(f"주제 {len(topics)}개:", ", ".join(t["title"] for t in topics))

    yt = None
    if not a.no_upload and not a.mock:
        from upload import youtube_client
        yt = youtube_client()

    results = []
    for i, topic in enumerate(topics):
        work = os.path.join(config.OUT_DIR, f"{i:02d}_{topic['id']}")
        os.makedirs(work, exist_ok=True)
        print(f"[{i + 1}/{len(topics)}] {topic['title']}")
        try:
            sc = make_script(topic, use_ai=not a.mock)
            parts = []
            for j, line in enumerate(sc["lines"]):
                wav = os.path.join(work, f"a{j:02d}.mp3")
                parts.append((wav, synth(line, wav, mock=a.mock)))
            mp4 = os.path.join(config.OUT_DIR, f"{i:02d}_{topic['id']}.mp4")
            secs = render_video(topic, sc, parts, work, mp4)
            title = sc["title"].strip()
            if "#shorts" not in title.lower():
                title = (title + " #shorts")[:100]
            rec = {"topic": topic["title"], "file": mp4, "seconds": round(secs, 1), "title": title,
                   "fallback_script": bool(sc.get("fallback")), "lines": sc["lines"]}
            if yt:
                from upload import upload
                rec["video_id"] = upload(yt, mp4, title, description(topic, sc),
                                         list(dict.fromkeys(sc.get("tags", []) + ["주식", "shorts"])), i)
                print("  업로드 완료:", rec["video_id"])
            results.append(rec)
        except Exception as e:   # 한 편이 실패해도 나머지는 계속
            print("  실패:", repr(e))
            results.append({"topic": topic["title"], "error": repr(e)})

    with open(os.path.join(config.OUT_DIR, "report.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    ok = sum(1 for r in results if "error" not in r)
    print(f"완료: {ok}/{len(results)}")
    if ok == 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
