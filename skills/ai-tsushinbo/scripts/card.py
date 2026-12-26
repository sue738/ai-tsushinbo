#!/usr/bin/env python3
"""score.json から、通信簿の形の共有画像 card.png を作る。"""
import json
import os
import shutil
import subprocess
import sys

import posts
from paths import DAYS, OUT

CHROME = next((p for p in (os.environ.get("CHROME"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                           shutil.which("google-chrome"), shutil.which("chromium")) if p and os.path.exists(p)), None)
d = json.load(open(os.path.join(OUT, "score.json")))
ex = d["extra"]
axes = d["axes"]

PAPER, INK, SUB, RULE, HEAD, RED = "#fffdf6", "#23262b", "#6d6f73", "#4a5a50", "#e9f0e6", "#d5372b"
FONT = '"YuKyokasho Yoko","YuKyokasho","Klee","UD Digi Kyokasho N-R","Klee One",serif'
ABOUT = {"使いこみ": "たくさん、こつこつ使う", "モデル選び": "仕事に合うAIを選ぶ", "しくみづくり": "スキルや指示書を作って活かす",
         "頼み方": "何を、どこまでかをはっきり伝える", "任せ方": "まとまった仕事を任せる"}
PRAISE = {"モデル選び": "AIの選び方", "しくみづくり": "仕組みの作り方", "頼み方": "頼み方", "任せ方": "任せ方"}
NEXT = {"モデル選び": "次は、軽い仕事を軽いAIに頼んでみましょう。", "しくみづくり": "次は、よくやる作業をスキルにしてみましょう。",
        "スキル": "次は、使っていないスキルを整理してみましょう。", "頼み方": "次は、どうなったら完成かも伝えてみましょう。",
        "任せ方": "次は、もう少しまとめて任せてみましょう。"}
STAMP = {"S": ["たいへん", "よく", "できました"], "A": ["よく", "できました"], "B": ["がんばり", "ました"], "C": ["これから", "たのしみ"]}

# 強いところを呼び名に、これから伸びるところは持ち味として前半にする。けなす言葉は使わない
by = {a["title"]: a for a in axes}
scored = [a for a in axes if a["score"] is not None]  # 材料がない項目は「－」で行だけ残す
skills = [a for a in scored if a["title"] != "使いこみ"]  # タイプ名と所見は、使い方の項目で決める
order = sorted(skills, key=lambda a: -a["score"])
strong, weak = order[0]["title"], order[-1]["title"]
NOUN = "現場監督" if by["しくみづくり"]["grade"] == by["任せ方"]["grade"] == "S" else {
    "しくみづくり": "発明家", "任せ方": "指揮官", "モデル選び": "目利き", "頼み方": "伝え上手"}[strong]
ADJ = {"しくみづくり": "シンプル派の", "モデル選び": "いつも本気の", "頼み方": "ひらめき型の", "任せ方": "職人肌の"}[weak]
TYPE = ADJ + NOUN
FEW = 30  # 依頼がこれより少ないと点は参考
good = [a["title"] for a in order[:2] if a["score"] >= 70]
comment = [f"{'と'.join(PRAISE[g] for g in good)}がとても上手です。" if good else f"{PRAISE[strong]}に取り組めています。", NEXT.get(by[weak].get("low"), NEXT[weak])]
if d["total"] < round(sum(a["score"] for a in scored) / len(scored)):  # 使いこみが少なくて総合点を抑えたとき
    comment[1] = "もっと使うと、点が伸びていきます。"
if all(a["grade"] == "S" for a in scored):
    TYPE, comment = "伝説の現場監督", ["どの項目もたいへんよくできています。", "この調子で続けましょう。"]
stamp = STAMP[d["grade"]]
if d["asks"] < FEW:  # 少ない記録では満点も出やすいので、参考と書く
    TYPE, stamp = "これからが楽しみな新入生", ["記録は", "これから"]
    comment = [f"まだ依頼が{d['asks']}件なので、点は参考です。", "使っていくと、あなたのタイプが見えてきます。"]


def text(x, y, s, size, fill=INK, weight=500, anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{s}</text>'


def box(x, y, w, h, fill="none", sw=2, stroke=RULE):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def line(x1, y1, x2, y2, sw=1.5):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{RULE}" stroke-width="{sw}"/>'


def maru(x, y, r=21):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{RED}" stroke-width="5"/>'


y0, month, day = d["since"].split("-")
o = [f'<rect width="1080" height="1080" fill="{PAPER}"/>', box(26, 26, 1028, 1028, sw=5), box(40, 40, 1000, 1000, sw=1.5),
     text(72, 138, "AI通信簿", 84, weight=700),
     text(462, 100, f"{d['tool']} の使い方", 30), text(462, 144, f"{y0}年{int(month)}月{int(day)}日からの記録", 26, SUB)]

# はんこ
o.append(f'<g transform="rotate(-9 930 118)"><circle cx="930" cy="118" r="70" fill="none" stroke="{RED}" stroke-width="5"/>'
         f'<circle cx="930" cy="118" r="61" fill="none" stroke="{RED}" stroke-width="1.5"/>')
words = stamp
for i, w in enumerate(words):
    o.append(text(930, 118 + 9 + (i - (len(words) - 1) / 2) * 28, w, 23, RED, 700, "middle"))
o.append("</g>")

# 学習の記録
top, hh = 202, 52
rh = 396 // len(axes)  # 項目の数が変わっても表の高さは同じ
mid = (rh - 74) // 2
cols = [72, 500, 636, 760, 884, 1008]
n = len(axes)
bottom = top + hh + rh * n
o.append(box(72, top, 936, hh, HEAD, 0))
for x, label in zip([286, 568, 698, 822, 946], ["がんばったこと", "点", "よくできる", "できる", "もう少し"]):
    o.append(text(x, top + 35, label, 24, weight=700, anchor="middle"))
for i, a in enumerate(axes):
    y = top + hh + rh * i
    o.append(text(96, y + mid + 36, a["title"], 30, weight=700))
    o.append(text(96, y + mid + 61, ABOUT[a["title"]], 19, SUB))
    o.append(text(568, y + mid + 48, "－" if a["score"] is None else str(a["score"]), 36, weight=700, anchor="middle"))
    if a["score"] is not None:
        col = 2 if a["score"] >= 70 else 3 if a["score"] >= 50 else 4
        o.append(maru((cols[col] + cols[col + 1]) / 2, y + rh / 2))
    o.append(line(72, y, 1008, y))
o += [line(x, top, x, bottom) for x in cols[1:-1]]

# 総合
o += [box(72, bottom, 936, 84, HEAD, 0), line(72, bottom, 1008, bottom, 3), line(500, bottom, 500, bottom + 84),
      text(286, bottom + 54, "総合", 32, weight=700, anchor="middle"),
      text(640, bottom + 60, f'{d["total"]}<tspan font-size="24" dx="6">点</tspan>', 52, weight=700, anchor="middle"),
      text(870, bottom + 62, d["grade"], 60, RED, 700, "middle"),
      box(72, top, 936, bottom + 84 - top, sw=3)]

# 所見
sy = bottom + 100
o += [box(72, sy, 936, 154, sw=3), box(72, sy, 96, 154, HEAD), text(120, sy + 68, "所", 32, weight=700, anchor="middle"),
      text(120, sy + 110, "見", 32, weight=700, anchor="middle"),
      text(196, sy + 50, f'タイプ<tspan font-size="38" font-weight="700" dx="16">{TYPE}</tspan>', 24),
      text(196, sy + 96, comment[0], 28), text(196, sy + 136, comment[1], 28)]

# 活動の記録
ry = sy + 170
o.append(box(72, ry, 936, 96, sw=3))
def role(found):
    """いちばん多い係。2番目が僅差（8割以上）なら兼任にする。"""
    if not found:
        return "これから"
    names = [n for n, v in found[:2] if v >= found[0][1] * .8]
    return "・".join(names)


records = [("出席日数", ex["active_days"], "日"), ("できた友だち", ex["agents"], "人"),
           ("係", role(ex["jobs"]), "")]
w = 936 / len(records)
o.append(box(72, ry, 936, 36, HEAD))
for i, (label, value, unit) in enumerate(records):
    cx = 72 + w * i + w / 2
    o.append(text(cx, ry + 26, label, 21, weight=700, anchor="middle"))
    badge = "皆勤賞" if i == 0 and value >= DAYS else "100人達成" if i == 1 and value >= 100 else ""  # 期間の毎日使った / 友だち100人
    shown = f"{value:,}" if isinstance(value, int) else value
    o.append(text(cx - (72 if badge else 0), ry + 80, f'{shown}<tspan font-size="22" dx="4">{unit}</tspan>', 38 if unit else 34, weight=700, anchor="middle"))
    if badge:
        bx = cx + 80
        o.append(f'<g transform="rotate(-6 {bx} {ry + 66})"><rect x="{bx - 58}" y="{ry + 46}" width="116" height="40" rx="8" fill="none" stroke="{RED}" stroke-width="4"/>'
                 + text(bx, ry + 74, badge, 21, RED, 700, "middle") + "</g>")
    if i:
        o.append(line(72 + w * i, ry, 72 + w * i, ry + 96))

# 画像にできない環境でも、投稿文は先に書き出す
print(posts.write(d, TYPE, role(ex["jobs"]), None if d["asks"] < FEW else weak))

html = (f'<!doctype html><meta charset="utf-8"><style>html,body{{margin:0;background:{PAPER}}}svg{{display:block;font-family:{FONT}}}</style>'
        f'<svg width="1080" height="1080" viewBox="0 0 1080 1080">{"".join(o)}</svg>')
src, png = os.path.join(OUT, "card.html"), os.path.join(OUT, "card.png")
open(src, "w").write(html)
if not CHROME:
    print(src, "（Chrome が無いので画像にはしていません）", TYPE)
else:
    if os.path.exists(png):
        os.remove(png)  # 前の回の画像を、今回のものと取り違えないようにする
    r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1080,1080", "--force-device-scale-factor=2",
                        f"--screenshot={png}", "file://" + src], capture_output=True, timeout=60)
    if r.returncode or not os.path.exists(png):
        sys.exit(f"""画像にできませんでした（サンドボックスの中では Chrome が動きません）。
サンドボックスの外で、次を実行してください:
  python3 "{os.path.abspath(__file__)}"
通信簿はブラウザでも見られます: {src}
代わりの画像は作らないでください。""")
    print(png, TYPE)
