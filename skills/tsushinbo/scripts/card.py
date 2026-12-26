#!/usr/bin/env python3
"""score.json から共有用の正方形の画像を2案作る。依頼文・プロジェクト名・会社名・金額は載せない。"""
import json
import math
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
daily = [v for _, v in ex["daily"]][-30:] or [0]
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


def card_a():
    bg, ink, sub, track, acc = "#0f1115", "#f5f5f2", "#9aa0aa", "#262a33", "#ffb224"
    o = [f'<rect width="1080" height="1080" fill="{bg}"/>',
         text(72, 104, "cc通信簿", 56, ink, 800),
         text(72, 390, d["grade"], 300, acc, 800),
         text(330, 300, str(d["total"]), 190, ink, 800, extra='letter-spacing="-6"'),
         text(622, 300, "/ 100点", 44, sub, 600),
         text(330, 375, f"タイプ「{TYPE}」", min(52, 700 // (len(TYPE) + 5)), ink, 700),
         text(72, 452, LINE, 32, sub)]
    y = 520
    for a in axes:
        o.append(text(72, y + 14, a["title"], 32, ink, 600))
        o.append(f'<rect x="368" y="{y - 6}" width="500" height="22" rx="11" fill="{track}"/>')
        o.append(f'<rect x="368" y="{y - 6}" width="{5 * a["score"]}" height="22" rx="11" fill="{acc}"/>')
        o.append(text(940, y + 16, str(a["score"]), 36, ink, 700, "end"))
        o.append(text(1008, y + 16, a["grade"], 36, acc, 800, "end"))
        y += 60
    for i, (n, unit, label) in enumerate(stats):
        x = 72 + i * 322
        o.append(text(x, 884, f'{n}<tspan font-size="34" dx="6">{unit}</tspan>', 76, ink, 800))
        o.append(text(x, 924, label, 24, sub))
    o.append(bars(72, 950, 942, 60, "#4a505c"))
    o.append(text(72, 1048, FOOT, 22, sub))
    return "".join(o), bg


def card_b():
    bg, ink, sub, line, acc = "#f7f5f0", "#17181a", "#6b6e75", "#d9d5cb", "#1f5eff"
    cx, cy, r = 540, 562, 196
    n_axes = len(axes)
    pt = lambda i, k: (cx + r * k * math.sin(2 * math.pi * i / n_axes), cy - r * k * math.cos(2 * math.pi * i / n_axes))
    poly = lambda ks: " ".join(f"{x:.1f},{y:.1f}" for x, y in (pt(i, k) for i, k in enumerate(ks)))
    o = [f'<rect width="1080" height="1080" fill="{bg}"/>',
         text(540, 90, f'<tspan font-size="44" font-weight="800" fill="{ink}">cc通信簿</tspan><tspan dx="20">私のAIの使い方タイプは</tspan>', 32, sub, 600, "middle"),
         text(540, 188, TYPE, 96, ink, 800, "middle"),
         text(540, 244, LINE, 30, sub, 400, "middle")]
    for k in (.25, .5, .75, 1):
        o.append(f'<polygon points="{poly([k] * n_axes)}" fill="none" stroke="{line}" stroke-width="2"/>')
    o += [f'<line x1="{cx}" y1="{cy}" x2="{pt(i, 1)[0]:.1f}" y2="{pt(i, 1)[1]:.1f}" stroke="{line}" stroke-width="2"/>' for i in range(n_axes)]
    ks = [a["score"] / 100 for a in axes]
    o.append(f'<polygon points="{poly(ks)}" fill="{acc}" fill-opacity=".18" stroke="{acc}" stroke-width="5" stroke-linejoin="round"/>')
    o += [f'<circle cx="{pt(i, k)[0]:.1f}" cy="{pt(i, k)[1]:.1f}" r="9" fill="{acc}" stroke="{bg}" stroke-width="3"/>' for i, k in enumerate(ks)]
    def place(i):  # 頂点の向きで、文字を置く側を決める
        sx, cyv = math.sin(2 * math.pi * i / n_axes), math.cos(2 * math.pi * i / n_axes)
        if abs(sx) < .1:
            return (0, -52, "middle") if cyv > 0 else (0, 40, "middle")
        side = "start" if sx > 0 else "end"
        return ((26 if sx > 0 else -26), -6, side) if cyv > 0 else ((14 if sx > 0 else -14), 34, side)
    for i, a in enumerate(axes):
        (x, y), (dx, dy, anchor) = pt(i, 1), place(i)
        o.append(text(x + dx, y + dy, a["title"], 27, sub, 600, anchor))
        o.append(text(x + dx, y + dy + 40, f'{a["score"]}', 40, ink, 800, anchor))
    o.append(f'<rect x="60" y="808" width="340" height="200" rx="28" fill="{ink}"/>')
    o.append(text(96, 954, d["grade"], 130, bg, 800))
    o.append(text(294, 918, str(d["total"]), 72, bg, 800, "middle"))
    o.append(text(294, 956, "/ 100点", 24, "#b9bcc4", 600, "middle"))
    for i, (n, unit, label) in enumerate(stats):
        y = 848 + i * 64
        o.append(text(600, y + 16, f'{n}<tspan font-size="28" dx="4">{unit}</tspan>', 54, ink, 800, "end"))
        o.append(text(624, y + 10, label, 28, sub, 600))
    o.append(text(540, 1052, FOOT, 21, sub, 400, "middle"))
    return "".join(o), bg


for key, make in (("a", card_a), ("b", card_b)):
    svg, bg = make()
    html = f'<!doctype html><meta charset="utf-8"><style>html,body{{margin:0;background:{bg}}}svg{{display:block;font-family:{FONT}}}</style><svg width="1080" height="1080" viewBox="0 0 1080 1080">{svg}</svg>'
    src = os.path.join(OUT, f"card-{key}.html")
    open(src, "w").write(html)
    png = os.path.join(OUT, f"card-{key}.png")
    if not CHROME:
        print(src, "（Chrome が無いので画像にはしていません）")
        continue
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1080,1080", "--force-device-scale-factor=2",
                    f"--screenshot={png}", "file://" + src], check=True, capture_output=True, timeout=60)
    print(png, TYPE)
