"""장면 이미지(Pillow + matplotlib)와 ffmpeg로 1080x1920 쇼츠 영상 렌더링."""
import datetime as dt
import glob
import os
import subprocess
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image, ImageDraw, ImageFont

import config

W, H = config.W, config.H
BG = (13, 17, 28)
PANEL = (22, 28, 43)
UP, DOWN, FLAT = (255, 82, 82), (77, 148, 255), (200, 200, 200)   # 한국식: 상승 빨강, 하락 파랑
WHITE, GREY = (240, 242, 247), (150, 158, 175)
CHART_BOX = (60, 560, W - 60, 1180)        # 차트 패널 (x0, y0, x1, y1)


def _font_path(bold=True):
    pats = ["/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc" if bold else "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf" if bold else "/usr/share/fonts/truetype/nanum/NanumGothic.ttf"]
    pats += glob.glob("/usr/share/fonts/**/*CJK*.tt*", recursive=True) + glob.glob("/usr/share/fonts/**/Nanum*.ttf", recursive=True)
    for p in pats:
        if os.path.exists(p):
            return p
    raise RuntimeError("한글 폰트가 없습니다. fonts-noto-cjk 또는 fonts-nanum 을 설치하세요.")


FB, FR = _font_path(True), _font_path(False)
font_manager.fontManager.addfont(FB)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FB).get_name()


def F(size, bold=True):
    return ImageFont.truetype(FB if bold else FR, size, index=0)


def color_of(pct):
    return UP if pct > 0.005 else DOWN if pct < -0.005 else FLAT


def fmt_price(v, cur):
    return f"{v:,.0f}{cur}" if cur == "원" or abs(v) >= 1000 else f"{v:,.2f}{(' ' + cur) if cur else ''}"


def chart_png(topic, path):
    x0, y0, x1, y1 = CHART_BOX
    fig = plt.figure(figsize=((x1 - x0) / 100, (y1 - y0) / 100), dpi=100, facecolor=[c / 255 for c in PANEL])
    ax = fig.add_axes([0.1, 0.1, 0.86, 0.8], facecolor=[c / 255 for c in PANEL])
    multi = len(topic["series"]) > 1
    palette = ["#ff5252", "#4d94ff", "#ffc94d"]
    for i, (name, s) in enumerate(topic["series"].items()):
        y = (s / s.iloc[0] - 1) * 100 if multi else s
        c = palette[i % 3] if multi else ("#ff5252" if s.iloc[-1] >= s.iloc[0] else "#4d94ff")
        ax.plot(s.index, y, color=c, lw=4, label=name)
        if not multi:
            ax.fill_between(s.index, y, y.min(), color=c, alpha=0.12)
        ax.scatter([s.index[-1]], [y.iloc[-1]], color=c, s=120, zorder=5)
    if multi:
        ax.axhline(0, color="#555c6e", lw=1)
        ax.legend(loc="upper left", fontsize=20, frameon=False, labelcolor="white")
        ax.set_title("6개월 수익률 비교 (%)", color="#969eaf", fontsize=22, loc="left")
    else:
        ax.set_title("최근 6개월 종가", color="#969eaf", fontsize=22, loc="left")
    ax.tick_params(colors="#969eaf", labelsize=18)
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%m월"))
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.grid(axis="y", color="#2a3247", lw=1)
    fig.savefig(path, facecolor=fig.get_facecolor())
    plt.close(fig)


def base_image(topic, chart_path):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    date = next(iter(topic["stats"].values()))["date"]
    d.text((60, 90), config.CHANNEL_NAME, font=F(38), fill=(255, 201, 77))
    d.text((W - 60, 90), date, font=F(34, False), fill=GREY, anchor="ra")
    d.text((60, 170), topic["title"], font=F(96), fill=WHITE)

    y = 310
    cur = topic.get("currency", "")
    for name, s in list(topic["stats"].items())[:3]:
        c = color_of(s["pct"])
        arrow = "▲" if s["pct"] > 0.005 else "▼" if s["pct"] < -0.005 else "-"
        if topic["kind"] == "stock":
            d.text((60, y), fmt_price(s["last"], cur), font=F(72), fill=WHITE)
            d.text((60, y + 100), f"{arrow} {abs(s['change']):,.2f}  ({s['pct']:+.2f}%)", font=F(52), fill=c)
            y += 180
        else:
            d.text((60, y), name, font=F(44, False), fill=GREY)
            d.text((W - 60, y), f"{fmt_price(s['last'], '')}  {arrow} {s['pct']:+.2f}%", font=F(44), fill=c, anchor="ra")
            y += 70
    x0, y0, x1, y1 = CHART_BOX
    im.paste(Image.open(chart_path).convert("RGB").resize((x1 - x0, y1 - y0)), (x0, y0))
    for i, line in enumerate(textwrap.wrap(config.DISCLAIMER, 34)):
        d.text((W // 2, 1790 + i * 38), line, font=F(26, False), fill=(110, 118, 135), anchor="ma")
    return im


def scene(base, text, path, hook=False):
    im = base.copy()
    d = ImageDraw.Draw(im)
    size = 70 if hook else 62
    lines = textwrap.wrap(text, 14 if hook else 15)
    lh = size + 26
    top = 1260
    box_h = len(lines) * lh + 80
    d.rounded_rectangle((50, top, W - 50, top + box_h), radius=36,
                        fill=(255, 201, 77) if hook else (32, 40, 60))
    for i, ln in enumerate(lines):
        d.text((W // 2, top + 40 + i * lh), ln, font=F(size),
               fill=(20, 20, 20) if hook else WHITE, anchor="ma")
    im.save(path, quality=92)


def render_video(topic, script, audio_parts, workdir, out_path):
    os.makedirs(workdir, exist_ok=True)
    chart = os.path.join(workdir, "chart.png")
    chart_png(topic, chart)
    base = base_image(topic, chart)

    concat, total = [], 0.0
    for i, (line, (wav, dur)) in enumerate(zip(script["lines"], audio_parts)):
        p = os.path.join(workdir, f"s{i:02d}.jpg")
        scene(base, line, p, hook=(i == 0))
        dur += 0.25                                   # 문장 사이 짧은 쉼
        concat += [f"file '{os.path.abspath(p)}'", f"duration {dur:.3f}"]
        total += dur
    concat.append(concat[-2])                         # concat demuxer: 마지막 장면 반복
    lst = os.path.join(workdir, "scenes.txt")
    open(lst, "w").write("\n".join(concat))

    alst = os.path.join(workdir, "audio.txt")
    with open(alst, "w") as f:
        for wav, _ in audio_parts:
            f.write(f"file '{os.path.abspath(wav)}'\n")
            f.write(f"file '{os.path.abspath(os.path.join(workdir, 'gap.mp3'))}'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
                    "-t", "0.25", "-c:a", "libmp3lame", os.path.join(workdir, "gap.mp3")], check=True)

    x0, y0, x1, y1 = CHART_BOX
    cw = x1 - x0
    # 움직임: 처음 1.2초 동안 차트가 왼쪽부터 그려지고, 하단 진행 막대가 끝까지 차오름
    vf = (f"[0:v]fps=30,format=yuv420p[bg];"
          f"color=c=0x{PANEL[0]:02x}{PANEL[1]:02x}{PANEL[2]:02x}:s={cw}x{y1 - y0}:r=30[cover];"
          f"[bg][cover]overlay=x='{x0}+{cw}*min(t/1.2\\,1)':y={y0}:shortest=1[v1];"
          f"color=c=0xffc94d:s={W}x10:r=30[bar];"
          f"[v1][bar]overlay=x='-{W}+{W}*t/{total:.3f}':y={H - 10}:shortest=1[v]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error",
                    "-f", "concat", "-safe", "0", "-i", lst,
                    "-f", "concat", "-safe", "0", "-i", alst,
                    "-filter_complex", vf, "-map", "[v]", "-map", "1:a",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "128k", "-t", f"{total:.3f}", "-movflags", "+faststart",
                    out_path], check=True)
    return total
