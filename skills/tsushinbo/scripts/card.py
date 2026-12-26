#!/usr/bin/env python3
"""score.json から共有用の正方形の画像を2案作る。依頼文・プロジェクト名・会社名・金額は載せない。"""
import json
import os
import shutil
import subprocess

from paths import OUT

CHROME = next((p for p in (os.environ.get("CHROME"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                           shutil.which("google-chrome"), shutil.which("chromium")) if p and os.path.exists(p)), None)
d = json.load(open(os.path.join(OUT, "score.json")))
ex, axes = d["extra"], d["axes"]
by = {a["title"]: a for a in axes}

# タイプ名: 強いところを呼び名に、これから伸びるところは持ち味として前半にする。けなす言葉は使わない
weak = min(axes, key=lambda a: a["score"])["title"]
strong = max(axes, key=lambda a: a["score"])["title"]
NOUN = "現場監督" if by["任せ方"]["grade"] == by.get("確かめる力", {}).get("grade") == "S" else {
    "任せ方": "指揮官", "確かめる力": "名探偵", "モデル選び": "目利き", "会話の仕切り直し": "整理王", "一発で通る": "狙撃手"}[strong]
ADJ = {"任せ方": "職人肌の", "モデル選び": "いつも本気の", "会話の仕切り直し": "とことん語る", "一発で通る": "こだわり派の", "確かめる力": "ノリのいい"}[weak]
TYPE = ADJ + NOUN
LINE = f"得意は「{strong}」。次に伸ばすなら「{weak}」。"
if NOUN == "現場監督" and weak == "会話の仕切り直し":
    LINE = "よく任せて、ちゃんと確かめる。話し込むのも持ち味。"
if all(a["grade"] == "S" for a in axes):
    TYPE, LINE = "伝説の現場監督", "全部の項目が最高評価。"
daily = ([0] * 30 + [v for _, v in ex["daily"]])[-30:]
peak = max(daily) or 1
stats = [(str(ex["max_parallel"]), "体", "同時に動いたAI（最大）"),
         (str(ex["longest_run"]), "回", "1回の依頼で動いた最大"),
         (f"{ex['night_share'] * 100:.0f}", "%", "夜10時〜朝5時の依頼")]
FOOT = f"Claude Code の記録を手元で採点　{d['since'].replace('-', '.')} から"
FONT = '"Hiragino Sans","Hiragino Kaku Gothic ProN",sans-serif'


def bars(x, y, w, h, color):
    step = w / len(daily)
    return "".join(f'<rect x="{x + i * step:.1f}" y="{y + h - max(4, h * v / peak):.1f}" width="{step - 6:.1f}" height="{max(4, h * v / peak):.1f}" rx="4" fill="{color}"/>'
                   for i, v in enumerate(daily))


def text(x, y, s, size, fill, weight=400, anchor="start", extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>'


def card():
    bg, ink, sub, track, acc = "#0f1115", "#f5f5f2", "#9aa0aa", "#262a33", "#ffb224"
    o = [f'<rect width="1080" height="1080" fill="{bg}"/>',
         text(72, 104, "cc通信簿", 56, ink, 800),
         text(72, 390, d["grade"], 300, acc, 800),
         text(330, 300, str(d["total"]), 190, ink, 800, extra='letter-spacing="-6"'),
         text(622, 300, "/ 100点", 44, sub, 600),
         text(330, 375, f"タイプ「{TYPE}」", min(52, 700 // (len(TYPE) + 5)), ink, 700),
         text(72, 452, LINE, 32, sub)]
    gap = 60 if len(axes) > 3 else 92
    y = 520 if len(axes) > 3 else 536
    for a in axes:
        o.append(text(72, y + 14, a["title"], 32, ink, 600))
        o.append(f'<rect x="368" y="{y - 6}" width="480" height="22" rx="11" fill="{track}"/>')
        o.append(f'<rect x="368" y="{y - 6}" width="{4.8 * a["score"]}" height="22" rx="11" fill="{acc}"/>')
        o.append(text(940, y + 16, str(a["score"]), 36, ink, 700, "end"))
        o.append(text(1008, y + 16, a["grade"], 36, acc, 800, "end"))
        y += gap
    for i, (n, unit, label) in enumerate(stats):
        x = 72 + i * 322
        o.append(text(x, 884, f'{n}<tspan font-size="34" dx="6">{unit}</tspan>', 76, ink, 800))
        o.append(text(x, 924, label, 24, sub))
    o.append(bars(72, 950, 942, 60, "#4a505c"))
    o.append(text(72, 1048, FOOT, 22, sub))
    return "".join(o), bg


svg, bg = card()
html = f'<!doctype html><meta charset="utf-8"><style>html,body{{margin:0;background:{bg}}}svg{{display:block;font-family:{FONT}}}</style><svg width="1080" height="1080" viewBox="0 0 1080 1080">{svg}</svg>'
src = os.path.join(OUT, "card.html")
open(src, "w").write(html)
png = os.path.join(OUT, "card.png")
if not CHROME:
    print(src, "（Chrome が無いので画像にはしていません）")
else:
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1080,1080", "--force-device-scale-factor=2",
                    f"--screenshot={png}", "file://" + src], check=True, capture_output=True, timeout=60)
    print(png, TYPE)
