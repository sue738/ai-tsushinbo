#!/usr/bin/env python3
"""turns.json と labels.json から report.html を作る。 使い方: python3 collect.py && python3 judge.py && python3 report.py"""
import json
import os
import sys
import statistics

from paths import HERE, OUT, SOURCE, TOOL

HEAVY = 150_000  # これ以上を読み込んでいる会話を「重い」と呼ぶ
# 点の付け方: むだの割合が 0% なら100点、下の値以上なら0点（線は仮置き。自分の推移を比べるためのもの）
CAP = {"model": .30, "context": .20, "redo": .25}
FULL_DELEGATE = .50  # 作業（出力の量）のこの割合を軽いモデルの裏方がやっていたら100点
GRADES = ((85, "S"), (70, "A"), (50, "B"), (0, "C"))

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


def score(key, waste):
    s = round(max(0, min(1, 1 - waste / CAP[key])) * 100)
    return s, next(g for line, g in GRADES if s >= line)


turns = [t for t in data["turns"] if not t["auto"]]
seen, first = set(), []
for t in turns:
    if t["sid"] not in seen:
        seen.add(t["sid"])
        first.append(t["ctx"])
if not turns:
    sys.exit("期間内の依頼がありません。")
base = statistics.median(first)
mine = sum(t["cost"] + t["sub"] for t in turns) or 1e-9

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

W = sum(p["w"] for p in pts)
spend = sum(p["w"] * p["cost"] for p in pts)
saved_main = sum(p["w"] * p["mean_saving"] for p in pts) / (sum(p["w"] * p["main"] for p in pts) or 1) * sum(t["cost"] for t in turns)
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
agent_total = sum(a["cost"] for a in data["agents"])
saved_agents = sum(a["w"] * a["mean_saving"] for a in ag) / (sum(a["w"] * a["cost"] for a in ag) or 1) * agent_total
saved = saved_main + saved_agents
work, W_ = data["work"], data["words"]
light_backstage = sum(v for k, v in work.items() if not k.startswith("main|") and used_tier(k.split("|")[1]) < 2) / (sum(work.values()) or 1)
heavy_backstage = sum(v for k, v in work.items() if not k.startswith("main|") and used_tier(k.split("|")[1]) == 2) / (sum(work.values()) or 1)
carried = sum(p["w"] * p["carried"] for p in pts) / (spend or 1) * mine
wasted_context = sum(c["v"] for c in cold) + carried
redo = sum(p["w"] * p["redo"] for p in pts) / (W or 1)
lighter = sum(p["w"] * p["half"] for p in pts if p["used"] == 2) / (sum(p["w"] for p in pts if p["used"] == 2) or 1)

axes = []
for key, title, waste, fact, todo in (
    ("model", "モデル選び", saved / mine,
     f"{W_['top']}の依頼の{lighter:.0%}は、{W_['mid']}級で足りた。裏のエージェントの分（約${saved_agents:,.0f}）も入れて、約${saved:,.0f}安くできた可能性。",
     f"範囲が決まった作業は {W_['mid']} に任せる。"),
    ("context", "会話の仕切り直し", wasted_context / mine,
     f"重い会話を1時間以上あけて{len(cold)}回再開。読み込み直しなどで約${wasted_context:,.0f}の余分。",
     "席を離れる前に引き継ぎメモを頼み、戻ったら新しい会話で始める。"),
    ("redo", "一発で通る", redo,
     f"依頼の{redo:.0%}が、前の返答への言い直し。",
     "最初に「どうなったら完成か」と、確かめ方を書く。"),
):
    if key != "context" and not pts:
        continue  # 判定役を呼ばないときは、判定が要る軸は対象外
    s, g = score(key, waste)
    axes.append({"title": title, "score": s, "grade": g, "fact": fact, "todo": todo,
                 "rule": f"むだの割合 {waste:.0%}（0%で100点、{CAP[key]:.0%}で0点）"})
s = round(min(1, light_backstage / FULL_DELEGATE) * 100)
axes.insert(0, {"title": "任せ方", "score": s, "grade": next(g for line, g in GRADES if s >= line),
                "fact": f"全部の作業の{light_backstage:.0%}を、裏で動く{W_['light']}がやった。{W_['top']}の裏方は{heavy_backstage:.0%}。",
                "rule": f"軽い裏方の割合 {light_backstage:.0%}（0%で0点、{FULL_DELEGATE:.0%}で100点）",
                "todo": f"調べ物、巡回、大量の読み込みは、{W_['light']}の裏方に出す。"})
# 確かめる力: コードを直した依頼のうち、最後の修正より後に動かして確かめた割合。線は海外ツール pilot の値（90%で満点、20%で0点）
ex = json.load(open(os.path.join(OUT, "extra.json")))
rate = ex["checked_turns"] / ex["edited_turns"] if ex["edited_turns"] else None
s = 0 if rate is None else round(max(0, min(1, (rate - .2) / .7)) * 100)
if rate is not None:
    axes.append({"title": "確かめる力", "score": s, "grade": next(g for line, g in GRADES if s >= line),
             "fact": f"コードを直した{ex['edited_turns']}回のうち{ex['checked_turns']}回、直した後に動かして確かめた。",
             "rule": f"確かめた割合 {rate:.0%}（20%で0点、90%で100点）",
             "todo": "直したら、テストか画面で確かめてから完了にする。"})
# 5つの項目: どれだけ使う・何を選ぶ・何をそろえる・どう伝える・どこまで任せる。満点の線はどれも仮置き
def grade_of(score):
    return next(g for line, g in GRADES if score >= line)


def axis(title, score, fact, rule, todo, **more):
    return dict(title=title, score=score, grade=grade_of(score), fact=fact, rule=rule, todo=todo, **more)


def upto(value, full):
    return 100 * min(1, value / full)


part = {a["title"]: a for a in axes}
FIVE = ("使いこみ", "モデル選び", "しくみづくり", "頼み方", "任せ方")
FULL_DAYS, FULL_ASKS, HEADROOM = 20, 300, 30
usage = round((upto(ex["active_days"], FULL_DAYS) + upto(len(turns), FULL_ASKS)) / 2)
final = [axis("使いこみ", usage, f"{ex['active_days']}日使い、{len(turns):,}件を依頼した。",
              f"使った日 {FULL_DAYS}日と依頼 {FULL_ASKS}件で100点（半分ずつ）。総合点は、この点+{HEADROOM}点まで。", "いろいろな仕事で使ってみる。")]
if "モデル選び" in part:
    final.append(part["モデル選び"])

used, installed = ex["skills_used"], ex["skills_installed"]
parts = {"スキル": (upto(used, 5) + upto(used / installed, .8)) / 2 if installed else 0,
         "フック": upto(ex["hooks"], 3),
         "指示書": 40 + 30 * (ex["notes_lines"] <= 200) + 30 * ex["notes_fresh"] if ex["notes_lines"] else 0,
         "外の道具": upto(ex["servers"], 3)}
low = min(parts, key=parts.get)
final.append(axis("しくみづくり", round(sum(parts.values()) / len(parts)),
                  f"自分のスキル{installed}個のうち{used}個を使った。フック{ex['hooks']}個、指示書{ex['notes_lines']}行、外の道具{ex['servers']}種類。",
                  "・".join(f"{k} {v:.0f}点" for k, v in parts.items()) + " の平均。",
                  {"スキル": "使っていないスキルを整理する。", "フック": "守らせたい決まりは、フックにする。",
                   "指示書": "指示書を200行までに整えて、手を入れる。", "外の道具": "よく使うサービスをつないでみる。"}[low], low=low))

fresh_asks = [p for p in pts if p["new"] and p["q"] is not None]
if fresh_asks:
    clear = sum(p["w"] for p in fresh_asks if p["q"] >= 2) / sum(p["w"] for p in fresh_asks)
    final.append(axis("頼み方", round(upto(clear, .8)),
                      f"会話の最初や話が変わったときの依頼のうち{clear:.0%}に、「何を」「どうなったら完成」「理由や条件」が2つ以上あった。",
                      f"2つ以上そろった割合 {clear:.0%}（80%で100点）。判定役が依頼文を読んで数える。", "何を、どうなったら完成かを書く。"))

long_share = sum(t["calls"] >= 10 for t in turns) / len(turns)
back = sum(v for k, v in work.items() if k.startswith("agent|")) / (sum(work.values()) or 1)
final.append(axis("任せ方", round((upto(long_share, .3) + upto(back, .4)) / 2),
                  f"依頼の{long_share:.0%}でAIが10回以上続けて作業し、全部の作業の{back:.0%}を裏のAIがやった。",
                  f"長い作業の割合（30%で100点）と裏のAIの割合（40%で100点）の平均。", "調べ物と直しを、まとめて任せる。"))
axes = final
keys = sum(bool(t.get("key")) for t in turns)
stats = {"long": long_share, "back": back, **({"clear": clear} if fresh_asks else {})}  # 投稿文で使う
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
    json.dump({"tool": TOOL, "stats": stats, "keys": keys, "asks": len(turns), "total": total, "grade": grade, "since": data["since"], "extra": ex,
               "axes": [{k: a[k] for k in ("title", "score", "grade", "low") if k in a} for a in
                        [next((a for a in axes if a["title"] == t), {"title": t, "score": None, "grade": "-"}) for t in FIVE]]}, f, ensure_ascii=False)
print("総合", grade, total, [(a["title"], a["grade"], a["score"], a["rule"]) for a in axes])
