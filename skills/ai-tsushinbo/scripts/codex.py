#!/usr/bin/env python3
"""Codex の記録を読み、Claude Code 版と同じ形の turns.json と extra.json を書く。Codex CLI 0.17x の記録の形に合わせている。"""
import collections
import datetime as dt
import glob
import json
import os
import re
import sys
import time

from extra import CHECK, CODE, KEY, RUNNER, harness, jobs, mask, summarize
from paths import CODEX, DAYS, OUT

SINCE = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=DAYS)).strftime("%Y-%m-%dT%H:%M")
# $/100万トークン: 入力, 出力, キャッシュ読み, 書き(30分), 書き(12時間)。https://developers.openai.com/api/docs/pricing の標準料金
PRICE = {"gpt-6.2-astra": (8, 40, .4, 10, 20), "gpt-6.2-sol": (2, 10, .1, 2.5, 5), "gpt-6.1-sol": (2, 10, .1, 2.5, 5),
         "gpt-6.1-terra": (1, 5, .05, 1.25, 2.5), "gpt-6-sol": (2, 10, .2, 2.5, 5), "gpt-6-astra": (10, 50, 1, 12.5, 25),
         "gpt-6-luna": (.1, .5, .01, .125, .25), "gpt-5.6-sol": (5, 30, .5, 6.25, 12.5), "gpt-5.6-terra": (2, 12, .2, 2.5, 5),
         "gpt-5.6-luna": (.2, 1.2, .02, .25, .5)}
MID = "gpt-6.2-sol"
LONG = 272_000  # 1回の入力がこれを超えると、入力は2倍、出力は1.5倍


def tokens(u):
    """入力の合計にはキャッシュの読みと書きが含まれるので、分ける。"""
    read, write = u.get("cached_input_tokens", 0), u.get("cache_write_input_tokens", 0)
    return {"in": max(0, u.get("input_tokens", 0) - read - write), "out": u.get("output_tokens", 0), "read": read, "write": write, "w1h": 0}


def cost(model, u):
    p = PRICE.get(model)
    if not p:
        return 0.0
    t = tokens(u)
    long = u.get("input_tokens", 0) > LONG
    return ((t["in"] * p[0] + t["read"] * p[2] + t["write"] * p[3]) * (2 if long else 1) + t["out"] * p[1] * (1.5 if long else 1)) / 1e6


def text_of(content):
    return "".join(c.get("text", "") for c in content or [] if isinstance(c, dict)).strip()


def read(path):
    s = {"sid": "", "child": False, "parent": None, "auto": False, "events": [], "brief": ""}
    model, counted = "", []  # counted: 使用量の行が無い古い記録の代わり
    with open(path, errors="replace") as f:
        for line in f:
            try:
                o = json.loads(line)
            except ValueError:
                continue
            p, ts, kind = o.get("payload") or {}, o.get("timestamp") or "", o.get("type")
            if kind == "session_meta" and not s["sid"]:
                src = p.get("source")
                s["sid"], s["auto"] = p.get("id") or path, src == "exec"
                if isinstance(src, dict):
                    spawn = (src.get("subagent") or {}) if isinstance(src.get("subagent"), dict) else {}
                    if "thread_spawn" not in spawn:
                        return None  # 自動の承認確認などは数えない
                    s["child"], s["parent"] = True, spawn["thread_spawn"].get("parent_thread_id")
            elif kind == "turn_context":
                model = p.get("model") or model
            elif kind == "token_usage_record":
                s["events"].append(("a", ts, p.get("response_id"), model, p.get("usage") or {}))
            elif kind == "event_msg" and p.get("type") == "token_count" and p.get("info"):
                info = p["info"]
                key = (s["sid"], (info.get("total_token_usage") or {}).get("total_tokens"))  # 同じ値の行は繰り返し
                counted.append(("a", ts, key, model, info.get("last_token_usage") or {}))
            elif kind == "response_item" and p.get("type") == "message" and p.get("role") == "user" and not s["brief"]:
                t = text_of(p.get("content"))
                if t and not t.startswith(("<", "# AGENTS")):
                    s["brief"] = mask(t)[:600]
            elif kind == "event_msg" and p.get("type") == "item_completed":
                i = p.get("item") or {}
                t, key = i.get("type"), i.get("id")
                if t == "UserMessage":
                    said = text_of(i.get("content"))
                    if said and not said.startswith(("<", "# AGENTS")):
                        s["events"].append(("u", ts, key, mask(said)[:600], bool(KEY.search(said))))
                elif t == "AgentMessage":
                    s["events"].append(("say", ts, key, mask(text_of(i.get("content")))[-400:]))
                elif t == "CommandExecution":
                    cmd = i.get("command") or [""]
                    s["events"].append(("t", ts, key, "Bash", [], str(cmd[-1])[:2000]))
                elif t == "FileChange":
                    s["events"].append(("t", ts, key, "Edit", list(i.get("changes") or {}), ""))
                elif t == "McpToolCall":
                    s["events"].append(("t", ts, key, f"{i.get('server')}.{i.get('tool')}", [], json.dumps(i.get("arguments"))[:2000]))
                elif t in ("Extension", "ImageView"):
                    s["events"].append(("t", ts, key, t, [], ""))
                elif t == "SubAgentActivity" and i.get("kind") == "started":
                    s["events"].append(("spawn", ts, key))
                    s["events"].append(("t", ts, f"{key}/spawn", "spawn", [], ""))
    if not any(e[0] == "a" for e in s["events"]):
        s["events"] += counted
    # 中身が0の使用量（枠の確認だけの行）は数えない
    s["events"] = [e for e in s["events"] if e[0] != "a" or e[4].get("input_tokens") or e[4].get("output_tokens")]
    return s


def looked(e, names):
    """直した後の操作が「動かして確かめた」に当たるか。"""
    _, _, _, name, _, cmd = e
    if name == "Bash":
        return bool(CHECK.search(cmd) or any(re.search(RUNNER + re.escape(n), cmd) for n in names))
    return name == "ImageView" or bool(re.search(r"screenshot|snapshot", name + cmd, re.I))


def setup():
    home = os.path.expanduser("~")
    try:
        with open(os.path.join(CODEX, "hooks.json")) as f:
            found = json.load(f).get("hooks", {})
        hooks = sum(len(x.get("hooks", [])) for v in found.values() for x in v)
    except (OSError, ValueError, AttributeError):
        hooks = 0
    return harness([os.path.join(CODEX, "skills"), os.path.join(home, ".agents", "skills")],
                   [os.path.join(CODEX, "AGENTS.md"), os.path.join(home, "AGENTS.md")], hooks)


def main():
    files = glob.glob(CODEX + "/sessions/**/*.jsonl", recursive=True) + glob.glob(CODEX + "/archived_sessions/*.jsonl")
    files = [p for p in files if os.path.getmtime(p) > time.time() - DAYS * 86400]
    sessions, seen = {}, set()
    for s in filter(None, map(read, sorted(files))):
        have = sessions.setdefault(s["sid"], dict(s, events=[]))
        for e in s["events"]:
            key = e[2] if e[0] == "a" else (s["sid"], e[0], e[2])
            if key not in seen and e[1] >= SINCE:
                seen.add(key)
                have["events"].append(e)
    turns, agents, total, work = [], [], collections.Counter(), collections.Counter()
    edited = checked = spawned = longest = asks = out_tokens = 0
    peaks, days, hours, daily, busy, unknown = [], set(), collections.Counter(), collections.Counter(), collections.Counter(), set()
    mains = collections.defaultdict(list)
    skills, servers = set(), set()
    roles = collections.Counter()
    for s in sessions.values():
        for e in s["events"]:
            if e[0] == "t":
                if e[3] == "Bash":
                    skills.update(re.findall(r"skills/([\w.-]+)/SKILL\.md", e[5]))
                elif "." in e[3]:
                    servers.add(e[3].split(".")[0])
    for sid, s in sessions.items():
        s["events"].sort(key=lambda e: e[1])
        use = [e for e in s["events"] if e[0] == "a"]
        spawned += sum(e[0] == "spawn" for e in s["events"])
        for e in use:
            total[e[3]] += cost(e[3], e[4])
            out_tokens += e[4].get("output_tokens", 0)
            work[f"{'agent' if s['child'] else 'auto' if s['auto'] else 'main'}|{e[3]}"] += e[4].get("output_tokens", 0)
            if e[3] not in PRICE:
                unknown.add(e[3])
        if s["child"]:
            busy.update({e[1][:16] for e in s["events"]})
            continue
        cur, prev, last, acts = None, "", None, []

        def close():
            nonlocal edited, checked, longest
            at, names = None, []
            for i, e in enumerate(acts):
                code = [f for f in e[4] if CODE.search(f)] if e[3] == "Edit" else []
                if code:
                    at = i
                    names += [os.path.basename(f) for f in code]
            if at is not None:
                edited += 1
                checked += any(looked(e, names) for e in acts[at + 1:])
            longest = max(longest, len(acts))
            roles.update(set().union(*(jobs(e[3], e[4]) for e in acts)))
            acts.clear()

        for e in s["events"]:
            if e[0] == "u":
                close()
                cur = {"sid": sid, "ts": e[1], "prompt": e[3], "prev": prev[:160], "calls": 0, "cost": 0.0, "alt": 0.0,
                       "models": collections.Counter(), "tools": collections.Counter(), "files": set(), "answer": "",
                       "ctx": 0, "first_write": 0, "gap": None, "auto": s["auto"], "sub": 0.0, "key": e[4],
                       "p": {"in": 0, "out": 0, "read": 0, "write": 0, "w1h": 0}}
                if last:
                    cur["gap"] = (dt.datetime.fromisoformat(e[1].replace("Z", "+00:00")) - dt.datetime.fromisoformat(last.replace("Z", "+00:00"))).total_seconds() / 60
                prev = e[3]
                mains[sid].append(cur)
                if not s["auto"] and use:
                    local = dt.datetime.fromisoformat(e[1].replace("Z", "+00:00")).astimezone()
                    asks += 1
                    days.add(local.date())
                    daily[local.date().isoformat()] += 1
                    hours[local.hour] += 1
            elif e[0] == "a":
                last = e[1]
                if cur is None:
                    continue
                t = tokens(e[4])
                if not cur["calls"]:
                    cur["ctx"], cur["first_write"] = e[4].get("input_tokens", 0), t["in"] + t["write"]
                cur["calls"] += 1
                cur["cost"] += cost(e[3], e[4])
                cur["alt"] += cost(MID, e[4])
                cur["models"][e[3]] += 1
                for k in cur["p"]:
                    cur["p"][k] += t[k]
            elif e[0] == "t" and cur is not None:
                acts.append(e)
                cur["tools"][e[3]] += 1
                cur["files"].update(e[4])
            elif e[0] == "say" and cur is not None:
                cur["answer"] = e[3]
        close()
        if not s["auto"] and use:
            peaks.append(max(e[4].get("input_tokens", 0) for e in use))
        turns += [t for t in mains[sid] if t["calls"]]
    # 裏のAI（子）の費用は、呼んだ会話の直前の依頼につける
    for s in sessions.values():
        use = [e for e in s["events"] if e[0] == "a"]
        if not s["child"] or not use:
            continue
        spent = sum(cost(e[3], e[4]) for e in use)
        prior = [t for t in mains.get(s["parent"], []) if t["ts"] <= use[0][1]]
        if prior:
            prior[-1]["sub"] += spent
        tok = {k: sum(tokens(e[4])[k] for e in use) for k in ("in", "out", "read", "write", "w1h")}
        said = [e[3] for e in s["events"] if e[0] == "say"]
        agents.append({"prompt": s["brief"], "prev": "", "model": collections.Counter(e[3] for e in use).most_common(1)[0][0],
                       "cost": spent, "alt": sum(cost(MID, e[4]) for e in use), "p": tok,
                       "tools": dict(collections.Counter(e[3] for e in s["events"] if e[0] == "t").most_common(6)),
                       "files": 0, "answer": said[-1][-300:] if said else "", "i": len(agents)})
    turns.sort(key=lambda t: t["ts"])
    for i, t in enumerate(turns):
        t["i"] = i
        t["model"] = (t.pop("models").most_common(1) or [("", 0)])[0][0]
        t["files"] = len(t["files"])
        t["tools"] = dict(t["tools"].most_common(6))
        t["answer"] = t["answer"][-300:]
    if not turns:
        sys.exit("期間内の Codex の依頼が見つかりません。")
    with open(os.path.join(OUT, "turns.json"), "w") as f:
        json.dump({"since": SINCE[:10], "turns": turns, "total": total, "price": PRICE, "agents": agents, "work": work,
                   "tiers": {"light": ["luna"], "mid": ["sol", "terra", "reserve"]}, "mid": MID, "rewrite": 0,
                   "words": {"top": "Astra", "mid": "Sol", "light": "SolかLuna"}}, f, ensure_ascii=False)
    print("ファイル", len(files), "依頼", sum(not t["auto"] for t in turns), "自動実行の依頼", sum(t["auto"] for t in turns), "裏のAI", len(agents))
    if unknown:
        print("料金表にないモデル（費用0で計算）:", ", ".join(sorted(m or "不明" for m in unknown)))
    summarize(edited, checked, peaks, spawned, busy, asks, days, hours, daily, longest, out_tokens, skills, len(servers), setup(), roles)


if __name__ == "__main__":
    main()
