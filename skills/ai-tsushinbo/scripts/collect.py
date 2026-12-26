#!/usr/bin/env python3
"""直近30日の会話ログを依頼1件ずつに区切り、turns.json に書き出す。"""
import collections
import datetime as dt
import glob
import json
import os
import time
from multiprocessing import Pool

from extra import KEY, mask
from paths import DAYS, OUT, ROOT

SINCE = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=DAYS)).strftime("%Y-%m-%dT%H:%M")
# $/100万トークン: 入力, 出力, キャッシュ読み, 書き(5分), 書き(1時間)
PRICE = {"fable-5-2": (8, 40, .2, 10, 16), "fable-5-1": (10, 50, .25, 12.5, 20), "fable-5": (10, 50, 1, 12.5, 20),
         "opus-5-6": (4, 20, .2, 5, 8), "opus-5-5": (4, 20, .2, 5, 8), "opus": (5, 25, .5, 6.25, 10),
         "sonnet-5-6": (2, 10, .1, 2.5, 4), "sonnet-5-5": (2, 10, .1, 2.5, 4), "sonnet": (2, 10, .2, 2.5, 4),
         "haiku-5-5": (.1, .5, .01, .125, .2), "haiku": (1, 5, .1, 1.25, 2)}
SKIP = ("<", "Caveat", "This session", "Base directory", "Stop hook", "Another Claude", "[Request interrupted")


def price(model):
    for k, v in PRICE.items():
        if k in (model or ""):
            return v
    return None


def cost(model, u):
    p = price(model)
    if not p:
        return 0.0
    w1h = (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens", 0)
    w5 = (u.get("cache_creation_input_tokens", 0) or 0) - w1h
    inp = u.get("input_tokens", 0) or 0
    read = u.get("cache_read_input_tokens", 0) or 0
    mul = 5 if "haiku-5-5" in model and inp + read + w1h + w5 > 100_000 else 1
    return mul * (inp * p[0] + (u.get("output_tokens", 0) or 0) * p[1] + read * p[2] + w5 * p[3] + w1h * p[4]) / 1e6


def stamp(ts):
    return dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()


def read(path):
    """1ファイルから、依頼の区切りと応答を取り出す。"""
    ev = []
    try:
        with open(path, errors="ignore") as f:
            for line in f:
                if '"type":"assistant"' not in line and '"type":"user"' not in line:
                    continue
                try:
                    o = json.loads(line)
                except ValueError:
                    continue
                ts = o.get("timestamp") or ""
                m = o.get("message") or {}
                c = m.get("content")
                if o.get("type") == "assistant" and m.get("usage"):
                    blocks = c if isinstance(c, list) else []
                    ev.append(("a", ts, {
                        "id": m.get("id"), "model": m.get("model"), "u": m["usage"],
                        "tools": [(b.get("id"), b["name"], (b.get("input") or {}).get("file_path")) for b in blocks if b.get("type") == "tool_use"],
                        "text": mask("".join(b.get("text", "") for b in blocks if b.get("type") == "text"))[-400:],
                        "auto": o.get("entrypoint") == "sdk-cli"}))
                elif o.get("type") == "user" and not (o.get("isMeta") or o.get("isCompactSummary") or (o.get("isSidechain") and "/subagents/" not in path)):
                    t = c if isinstance(c, str) else "".join(b.get("text", "") for b in c or [] if isinstance(b, dict) and b.get("type") == "text")
                    t = t.strip()
                    if t and not t.startswith(SKIP):
                        ev.append(("u", ts, {"text": mask(t)[:600], "uuid": o.get("uuid"), "key": bool(KEY.search(t))}))
    except OSError:
        pass
    return path, ev


def main():
    files = [p for p in glob.glob(ROOT + "/**/*.jsonl", recursive=True) if os.path.getmtime(p) > time.time() - DAYS * 86400]
    with Pool(8) as pool:
        parsed = pool.map(read, files, chunksize=4)
    # 応答は id ごとに1回だけ数える（再開した会話は同じ応答が複数のファイルにある）
    msgs, seen_u = {}, set()
    mains, subs = collections.defaultdict(list), collections.defaultdict(list)
    for path, ev in sorted(parsed):
        rel = os.path.relpath(path, ROOT).split(os.sep)
        is_sub = "subagents" in rel
        sid = rel[1] if is_sub else rel[1][:-6]
        for kind, ts, d in ev:
            if kind == "a":
                k = d["id"]
                if k in msgs:
                    old = msgs[k]
                    if old["path"] == path:
                        old["u"] = d["u"]
                        old["tools"] += [t for t in d["tools"] if t not in old["tools"]]
                        old["text"] = d["text"] or old["text"]
                    continue
                d.update(ts=ts, path=path)
                msgs[k] = d
                (subs if is_sub else mains)[sid].append(("a", ts, d))
            elif not is_sub and d["uuid"] not in seen_u:
                seen_u.add(d["uuid"])
                mains[sid].append(("u", ts, d))
    turns, total = [], collections.Counter()
    for d in msgs.values():
        if d["ts"] >= SINCE:
            total[d["model"]] += cost(d["model"], d["u"])
    for sid, ev in mains.items():
        ev.sort(key=lambda e: e[1])
        cur, prev_prompt, last_ts, mine = None, "", None, []
        for kind, ts, d in ev:
            if kind == "u":
                cur = {"sid": sid, "ts": ts, "prompt": d["text"], "prev": prev_prompt[:160], "calls": 0, "cost": 0.0,
                       "models": collections.Counter(), "tools": collections.Counter(), "files": set(), "answer": "",
                       "ctx": 0, "first_write": 0, "gap": None, "auto": False, "sub": 0.0, "key": d["key"],
                       "p": {"in": 0, "out": 0, "read": 0, "write": 0, "w1h": 0}}
                if last_ts:
                    cur["gap"] = (stamp(ts) - stamp(last_ts)) / 60
                prev_prompt = d["text"]
                mine.append(cur)
                continue
            last_ts = ts
            if cur is None:
                continue
            u = d["u"]
            inp, rd = u.get("input_tokens", 0) or 0, u.get("cache_read_input_tokens", 0) or 0
            wr = u.get("cache_creation_input_tokens", 0) or 0
            if not cur["calls"]:
                cur["ctx"], cur["first_write"], cur["auto"] = inp + rd + wr, wr, d["auto"]
            cur["calls"] += 1
            cur["cost"] += cost(d["model"], u)
            for k, v in (("in", inp), ("out", u.get("output_tokens", 0) or 0), ("read", rd), ("write", wr),
                         ("w1h", (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens", 0))):
                cur["p"][k] += v
            if d["model"] != "<synthetic>":
                cur["models"][d["model"]] += 1
            for _, name, fp in d["tools"]:
                cur["tools"][name] += 1
                if name in ("Edit", "Write", "NotebookEdit") and fp:
                    cur["files"].add(fp)
            if d["text"]:
                cur["answer"] = d["text"]
        # 子エージェントの費用は、同じ会話の直前の依頼につける
        for _, ts, d in subs.get(sid, []):
            prior = [t for t in mine if t["ts"] <= ts]
            if prior:
                prior[-1]["sub"] += cost(d["model"], d["u"])
        turns += [t for t in mine if t["calls"] and t["ts"] >= SINCE]
    # 裏のエージェント1体を1件にする。出力の量は、誰が（本体・裏・自動実行）どのモデルで出したかを全部数える
    agents, per = [], collections.defaultdict(list)
    for d in msgs.values():
        per[d["path"]].append(d)
    work = collections.Counter()
    for path, ev in parsed:
        rows = sorted((d for d in per.get(path, []) if d["ts"] >= SINCE and d["model"] != "<synthetic>"), key=lambda d: d["ts"])
        if not rows:
            continue
        where = "agent" if "/subagents/" in path else "auto" if rows[0]["auto"] else "main"
        for d in rows:
            work[where + "|" + d["model"]] += d["u"].get("output_tokens", 0) or 0
        if where != "agent":
            continue
        tok = {"in": 0, "out": 0, "read": 0, "write": 0, "w1h": 0}
        tools = collections.Counter()
        for d in rows:
            u = d["u"]
            for k, v in (("in", u.get("input_tokens")), ("out", u.get("output_tokens")), ("read", u.get("cache_read_input_tokens")),
                         ("write", u.get("cache_creation_input_tokens")), ("w1h", (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens"))):
                tok[k] += v or 0
            tools.update(name for _, name, _ in d["tools"])
        agents.append({"prompt": next((d["text"] for k, _, d in ev if k == "u"), ""), "prev": "",
                       "model": collections.Counter(d["model"] for d in rows).most_common(1)[0][0],
                       "cost": sum(cost(d["model"], d["u"]) for d in rows), "p": tok, "tools": dict(tools.most_common(6)),
                       "files": 0, "answer": next((d["text"] for d in reversed(rows) if d["text"]), "")[-300:]})
    for i, a in enumerate(agents):
        a["i"] = i
    turns.sort(key=lambda t: t["ts"])
    for i, t in enumerate(turns):
        t["i"] = i
        t["model"] = (t.pop("models").most_common(1) or [("<synthetic>", 0)])[0][0]
        t["files"] = len(t["files"])
        t["tools"] = dict(t["tools"].most_common(6))
        t["answer"] = t["answer"][-300:]
    with open(os.path.join(OUT, "turns.json"), "w") as f:
        json.dump({"since": SINCE[:10], "turns": turns, "total": total, "price": PRICE, "agents": agents, "work": work,
                   "tiers": {"light": ["haiku"], "mid": ["sonnet"]}, "mid": "sonnet-5-6", "rewrite": 4,
                   "words": {"top": "OpusとFable", "mid": "Sonnet", "light": "SonnetかHaiku"}}, f, ensure_ascii=False)
    human = [t for t in turns if not t["auto"]]
    print("ファイル", len(files), "応答", len(msgs), "依頼", len(human), "自動実行の依頼", len(turns) - len(human))
    print("費用$ 全部", round(sum(total.values())), "依頼の本体", round(sum(t["cost"] for t in human)), "子", round(sum(t["sub"] for t in human)))
    print({k: round(v) for k, v in total.most_common()})


if __name__ == "__main__":
    main()
