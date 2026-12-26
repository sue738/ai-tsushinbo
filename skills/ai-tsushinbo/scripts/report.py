#!/usr/bin/env python3
"""turns.json と labels.json から report.html を作る。 使い方: python3 collect.py && python3 judge.py && python3 report.py"""
import json
import math
import os
import sys
import statistics

from criteria import *  # noqa: F403  基準の数字はすべて criteria.py
from paths import HERE, OUT, SOURCE, TOOL

HEAVY = 150_000  # これ以上を読み込んでいる会話を「重い」と呼ぶ
def load(name):
    path = os.path.join(OUT, name)
    return json.load(open(path)) if os.path.exists(path) else {"picked": [], "labels": {}}


JUDGED = "--no-judge" not in sys.argv
data = json.load(open(os.path.join(OUT, "turns.json")))
lab = load("labels.json") if JUDGED else {"picked": [], "labels": {}}
lab_a = load("labels_agents.json") if JUDGED else {"picked": [], "labels": {}}
PRICE = data["price"]
TIER = {"light": 0, "mid": 1, "top": 2}


def price(model):
    return next((v for k, v in PRICE.items() if k in model), None)


def used_tier(model):
    return 0 if any(k in model for k in data["tiers"]["light"]) else 1 if any(k in model for k in data["tiers"]["mid"]) else 2


def as_mid(t):
    """同じ依頼を中型のモデルでやった場合の費用。"""
    if "alt" in t:
        return t["alt"]
    p, q = t["p"], PRICE[data["mid"]]
    return (p["in"] * q[0] + p["out"] * q[1] + p["read"] * q[2] + (p["write"] - p["w1h"]) * q[3] + p["w1h"] * q[4]) / 1e6


def name(model):
    if model.startswith("gpt-"):
        return model
    fam, *ver = model.replace("claude-", "").split("-")
    return f"{fam.title()} {'.'.join(ver[:2])}"


turns = [t for t in data["turns"] if not t["auto"]]
seen, first = set(), []
for t in turns:
    if t["sid"] not in seen:
        seen.add(t["sid"])
        first.append(t["ctx"])
if not turns:
    sys.exit("期間内の依頼がありません。")
base = statistics.median(first)

# 冷めた重い会話の再開: 新しい会話でも払う分（基準の読み込み）は引く
cold, cold_keys = [], set()
for t in turns:
    p = price(t["model"])
    if p and (t["gap"] or 0) > 60 and t["ctx"] >= HEAVY:
        cold_keys.add((t["sid"], t["ts"]))
        over = max(0, min(t["first_write"], t["ctx"] - base)) * p[data["rewrite"]] / 1e6
        cold.append({"q": t["prompt"][:110], "m": name(t["model"]), "why": f"{t['gap'] / 60:.0f}時間ぶり・{t['ctx'] / 10000:.0f}万トークン", "v": over})

fresh = {(t["sid"], t["ts"]): t for t in turns}
pts = []
for t in lab["picked"]:
    r = [rows.get(str(t["i"])) for rows in lab["labels"].values()]
    if len(r) < 2 or not all(r):
        continue
    model = fresh.get((t["sid"], t["ts"]), t)["model"]
    used, total, p = used_tier(model), t["cost"] + t["sub"], price(model)
    over = [used == 2 and TIER.get(x["t"], 2) < 2 for x in r]
    saving = max(0.0, t["cost"] - as_mid(t))
    # 別の話を重い会話に足した分（冷めた再開と重ならないものだけ）
    carried = 0.0
    if p and t["ctx"] >= HEAVY and (t["sid"], t["ts"]) not in cold_keys:
        extra = t["ctx"] - base
        carried = (extra * t["calls"] * p[2] + min(t["first_write"], extra) * (p[data["rewrite"]] - p[2])) / 1e6 * sum(x["n"] for x in r) / 2
    pts.append({"q": t["prompt"][:110], "m": name(model), "used": used, "cost": round(total, 3), "main": t["cost"], "ctx": t["ctx"], "w": t["weight"],
                "over": all(over), "half": sum(over) / 2, "saving": saving if all(over) else 0, "mean_saving": saving * sum(over) / 2,
                "redo": sum(x["r"] for x in r) / 2, "new": t["gap"] is None or any(x.get("n") for x in r),
                "q": sum(x["q"] for x in r) / 2 if all("q" in x for x in r) else None, "both_redo": all(x["r"] for x in r), "carried": carried, "why": r[0]["w"]})

# 裏のエージェントも同じ基準で採点し、重すぎるモデルの分を足す
ag = []
for a in lab_a["picked"]:
    r = [rows.get(str(a["i"])) for rows in lab_a["labels"].values()]
    if len(r) < 2 or not all(r):
        continue
    over = [used_tier(a["model"]) == 2 and TIER.get(x["t"], 2) < 2 for x in r]
    saving = max(0.0, a["cost"] - as_mid(a))
    ag.append({"q": "（裏のエージェント）" + a["prompt"][:100], "m": name(a["model"]), "why": r[0]["w"], "w": a["weight"], "cost": a["cost"],
               "saving": saving if all(over) else 0, "mean_saving": saving * sum(over) / 2})
work, W_ = data["work"], data["words"]

ex = json.load(open(os.path.join(OUT, "extra.json")))
def grade_of(score):
    return next(g for line, g in GRADES if score >= line)


def axis(title, score, fact, todo, **more):
    return dict(title=title, score=score, grade=grade_of(score), fact=fact, rule=RULES[title][1], todo=todo, **more)


def upto(value, full):
    return 100 * min(1, value / full)


def logto(value, full):
    return 100 * min(1, math.log1p(value) / math.log1p(full))


def mean(values):
    return sum(values) / len(values)


# モデル選び: 仕事の重さに合っていたか。使ったモデルの段と、判定役が必要とした段を比べる
before, last = {}, {}
for t in data["turns"]:
    before[(t["sid"], t["ts"])] = last.get(t["sid"])
    last[t["sid"]] = t["model"]
rows = list(lab["labels"].values())


def judged(i):
    found = [r.get(str(i)) for r in rows]
    return found if len(found) == 2 and all(found) else None


def missed(x, model, previous):
    need = TIER.get(x["t"], 2)
    too_strong = used_tier(model) == 2 and need < 2
    too_weak = bool(x["r"]) and need == 2 and previous is not None and used_tier(previous) < 2
    return too_strong or too_weak


main_miss = []
for t in lab["picked"]:
    r = judged(t["i"])
    if r:
        model = fresh.get((t["sid"], t["ts"]), t)["model"]
        main_miss.append((t["weight"], mean([missed(x, model, before.get((t["sid"], t["ts"]))) for x in r])))
agent_miss = []
for a in lab_a["picked"]:
    r = [x.get(str(a["i"])) for x in lab_a["labels"].values()]
    if len(r) == 2 and all(r):
        agent_miss.append((a["weight"], mean([used_tier(a["model"]) == 2 and TIER.get(x["t"], 2) < 2 for x in r])))


def matched(pairs):
    return 1 - sum(w * m for w, m in pairs) / sum(w for w, _ in pairs)


usage = round((upto(ex["active_days"], FULL_DAYS) + logto(len(turns), FULL_ASKS)) / 2)
final = [axis("使いこみ", usage, f"{ex['active_days']}日使い、{len(turns):,}件を依頼した。", "いろいろな仕事で使ってみる。")]
stats = {}
if len(main_miss) >= MIN_MODEL:
    sides = [("依頼", main_miss)] + ([("裏のAIへの指示", agent_miss)] if agent_miss else [])
    found = [[label, len(x), matched(x)] for label, x in sides]
    match = mean([m for _, _, m in found])
    stats.update(match=match, sides=found)
    final.append(axis("モデル選び", round(100 * match),
                      "合っていた割合は、" + "、".join(f"{label}{n}件で{m:.0%}" for label, n, m in found) + "。", "範囲が決まった作業は軽いAIに任せる。"))

used = ex["skills_used"]
parts = {"指示書": NOTE_BASE + NOTE_SHORT * ex["notes_short"] + NOTE_FRESH * ex["notes_fresh"] if ex["notes_count"] else 0,
         "スキル": logto(used, FULL_SKILLS),
         "フック": logto(ex["hooks"], FULL_HOOKS),
         "外の道具": logto(ex["servers"], FULL_SERVERS)}
low = min(parts, key=parts.get)
final.append(axis("しくみづくり", round(mean(list(parts.values()))),
                  f"使ったスキル{used}種類、フック{ex['hooks']}個、指示書{ex['notes_count']}本（いちばん長いもの{ex['notes_max']}行）、外の道具{ex['servers']}種類。"
                  + "（" + "・".join(f"{k} {v:.0f}点" for k, v in parts.items()) + "）",
                  {"スキル": "よくやる作業をスキルにする。", "フック": "守らせたい決まりは、フックにする。",
                   "指示書": "指示書を200行までに整えて、手を入れる。", "外の道具": "よく使うサービスをつないでみる。"}[low], low=low))

# 頼み方: 会話の最初の依頼だけを見る
clears = [mean([x.get("q", 0) >= 2 for x in r]) for r in map(judged, lab.get("firsts", [])) if r]
if len(clears) >= MIN_FIRST:
    clear = mean(clears)
    stats.update(clear=clear, judged_first=len(clears))
    final.append(axis("頼み方", round(100 * clear),
                      f"会話の最初の依頼{len(clears)}件のうち{clear:.0%}に、2つ以上の要素があった。", "何を、どうなったら完成かを書く。"))

long_share = sum(t["calls"] >= LONG_CALLS for t in turns) / len(turns)
back = sum(v for k, v in work.items() if k.startswith("agent|")) / (sum(work.values()) or 1)
stats.update(long=long_share, back=back)
if len(turns) >= MIN_ASKS:
    final.append(axis("任せ方", round((upto(long_share, FULL_LONG) + upto(back, FULL_BACK)) / 2),
                      f"依頼の{long_share:.0%}でAIが{LONG_CALLS}回以上続けて作業し、全部の作業の{back:.0%}を裏のAIがやった。",
                      "調べ物と直しを、まとめて任せる。"))
axes = sorted(final, key=lambda a: TITLES.index(a["title"]))
keys = sum(bool(t.get("key")) for t in turns)
scored = [a["score"] for a in axes]
total = min(round(sum(scored) / len(scored)), usage + HEADROOM)
grade = next(g for line, g in GRADES if total >= line)
nxt = next(((line, g) for line, g in reversed(GRADES) if line > total), None)

page = {"total": total, "grade": grade, "axes": axes, "best": min(axes, key=lambda a: a["score"])["title"],
        "next": f"あと{nxt[0] - total}点で{nxt[1]}" if nxt else "最高の評価",
        "since": data["since"], "turns": len(turns), "judged": len(pts), "spend": sum(data["total"].values()),
        "heavy": HEAVY, "keys": keys, "points": pts, "agents": ag, "cold": sorted(cold, key=lambda c: -c["v"])[:8],
        "models": sorted(([name(m), v] for m, v in data["total"].items() if v > 0), key=lambda x: -x[1])}
html = open(os.path.join(HERE, "template.html"), encoding="utf-8").read()
html = html.replace("Sonnet級", W_["mid"] + "級")
if SOURCE == "codex":
    html = html.replace("Opus 5.6 と Sonnet 5.6", "gpt-6.2-astra と gpt-6.2-sol")
if keys:
    html = html.replace("<body>", f'<body><p style="padding:12px 16px;border:2px solid #d5372b">鍵らしい文字列を含む依頼が{keys}件ありました。該当する鍵は作り直してください。</p>', 1)
with open(os.path.join(OUT, "report.html"), "w", encoding="utf-8") as f:
    f.write(html.replace("/*DATA*/null", json.dumps(page, ensure_ascii=False).replace("</", "<\\/")))
with open(os.path.join(OUT, "score.json"), "w") as f:
    json.dump({"version": VERSION, "tool": TOOL, "stats": stats, "keys": keys, "asks": len(turns), "total": total, "grade": grade, "since": data["since"], "extra": ex,
               "axes": [{k: a[k] for k in ("title", "score", "grade", "low") if k in a} for a in
                        [next((a for a in axes if a["title"] == t), {"title": t, "score": None, "grade": "-"}) for t in TITLES]]}, f, ensure_ascii=False)
print("総合", grade, total, [(a["title"], a["grade"], a["score"], a["rule"]) for a in axes])
