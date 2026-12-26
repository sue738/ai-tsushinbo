#!/usr/bin/env python3
"""会話の文面を使わず、操作の記録だけから追加の指標と小ネタを数えて extra.json に書く。"""
import collections
import datetime as dt
import glob
import json
import os
import re
import time
from multiprocessing import Pool

from paths import CLAUDE, DAYS, OUT, ROOT

NOW = dt.datetime.now(dt.timezone.utc)
SINCE = (NOW - dt.timedelta(days=DAYS)).strftime("%Y-%m-%dT%H:%M")
CODE = re.compile(r"\.(py|js|mjs|ts|tsx|jsx|go|rb|sh|html|css|swift|rs|java|kt|c|cpp|php|dart|lua|luau|sql|tf)$")
CHECK = re.compile(r"\b(pytest|vitest|jest|rspec|tsc|eslint|ruff|py_compile|unittest)\b|\b(go|cargo) (test|vet|build|check|run)\b|\b(npm|pnpm|yarn|bun) (run |run-script )?(test|build|lint|typecheck|check)\b|\bbun test\b|node --test|bash -n |\bmake (test|check)\b|verify\.sh|(python3?|node|bash|ruby) [^ |;&]*test[^ |;&]*\.|--headless|--screenshot")
RUNNER = r"(?:\b(?:python3?|node|bash|sh|ruby|bun|deno)\b[^|;&\n]*|\./[^ ]*)"
EDITS = {"Edit", "Write", "NotebookEdit"}
# 鍵の形をした文字列。依頼に貼られた件数だけを数え、中身はどこにも出さない
KEY = re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}|sk-(?:proj-)?[A-Za-z0-9_-]{32,}|gh[pousr]_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}"
                 r"|AIza[0-9A-Za-z_-]{35}|xox[abprs]-[A-Za-z0-9-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----")
# 係: 依頼ごとに、どんな仕事をしたかで数える。コマンドの実行は誰でもするので数えない
OWN = re.compile(r"/\.(?:claude|codex|agents)/(?:skills|hooks|agents|commands|projects/[^/]+/memory)/|CLAUDE\.md|AGENTS\.md|/SKILL\.md")
LOOK = re.compile(r"\.(html|css|svg|pptx?|tsx|jsx|swift)$")


def jobs(name, paths):
    low, out = name.lower(), set()
    if re.search(r"(slack|gmail|calendar)[\w-]*(__|\.)[\w-]*(send|schedule|draft|reply|forward|create_event|update_event)", low):
        out.add("放送係")
    if re.search(r"(notion|docs|slides)[\w-]*(__|\.)[\w-]*(create|update|batch)", low) or name == "Artifact":
        out.add("掲示係")
    if re.search(r"websearch|webfetch|web__run|^extension$|(notion|drive|slack)[\w-]*(__|\.)[\w-]*(search|fetch|read)|bq_query", low):
        out.add("図書係")
    if re.search(r"claude-in-chrome|playwright|computer-use|cua", low):
        out.add("おつかい係")
    if name in ("Agent", "Task", "Workflow", "spawn"):
        out.add("学級委員")
    if name in ("Edit", "Write"):
        for path in paths:
            out.add("生き物係" if OWN.search(path) else "図工係" if LOOK.search(path) else "工作係" if CODE.search(path) else "掲示係")
    return out


def mask(text):
    """鍵は伏せ字にしてから保存し、判定役にも渡さない。切り詰める前に呼ぶ。"""
    return KEY.sub("[鍵]", text)


SLASH = re.compile(r"<command-name>/([\w:.-]+)</command-name>")
LOOKS = re.compile(r"screenshot|snapshot|mcp__claude-in-chrome__computer|browser_take|screen_capture")


def read(path):
    out = []
    try:
        with open(path, errors="ignore") as f:
            for line in f:
                if '"type":"assistant"' not in line and '"type":"user"' not in line:
                    continue
                try:
                    o = json.loads(line)
                except ValueError:
                    continue
                ts, m = o.get("timestamp") or "", o.get("message") or {}
                if ts < SINCE:
                    continue
                c = m.get("content")
                if o.get("type") == "assistant":
                    for b in c if isinstance(c, list) else []:
                        if b.get("type") == "tool_use":
                            i = b.get("input") or {}
                            out.append(("t", ts, b.get("id"), b["name"], str(i.get("file_path") or ""), str(i.get("command") or i.get("skill") or "")[:2000]))
                    u = m.get("usage")
                    if u and m.get("model") != "<synthetic>":
                        ctx = sum(u.get(k, 0) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
                        out.append(("a", ts, m.get("id"), ctx, u.get("output_tokens", 0) or 0, o.get("entrypoint") == "sdk-cli"))
                elif not (o.get("isMeta") or o.get("isCompactSummary") or o.get("isSidechain")):
                    t = c if isinstance(c, str) else "".join(b.get("text", "") for b in c or [] if isinstance(b, dict) and b.get("type") == "text")
                    out.extend(("s", ts, f"{o.get('uuid')}/{n}", n) for n in SLASH.findall(t))
                    if t.strip() and not t.strip().startswith(("<", "Caveat", "This session", "Base directory", "Stop hook", "Another Claude", "[Request interrupted")):
                        out.append(("u", ts, o.get("uuid")))
    except OSError:
        pass
    return path, out


def main():
    files = [p for p in glob.glob(ROOT + "/**/*.jsonl", recursive=True) if os.path.getmtime(p) > time.time() - DAYS * 86400]
    with Pool(8) as pool:
        parsed = pool.map(read, files, chunksize=4)
    seen, peak, out_tok = set(), collections.Counter(), {}
    edited = checked = 0
    agents = asks = 0
    days, hours = set(), collections.Counter()
    daily = collections.Counter()
    busy, longest = collections.Counter(), 0
    skills, servers = set(), set()
    roles = collections.Counter()
    for path, ev in sorted(parsed):
        sub = "/subagents/" in path
        turn = []

        def close():
            nonlocal edited, checked, longest
            last, names = None, []
            for i, e in enumerate(turn):
                if e[3] in EDITS and CODE.search(e[4]):
                    last = i
                    names.append(os.path.basename(e[4]))
            if last is not None:
                edited += 1
                for e in turn[last + 1:]:
                    if (e[3] == "Bash" and (CHECK.search(e[5]) or any(re.search(RUNNER + re.escape(n), e[5]) for n in names))) or LOOKS.search(e[3]) or (e[3] == "Read" and e[4].endswith(".png")):
                        checked += 1
                        break
            longest = max(longest, len(turn))
            roles.update(set().union(*(jobs(e[3], [e[4]] if e[4] else []) for e in turn)))
            turn.clear()

        first = last_ts = None
        for e in ev:
            if e[2] in seen:
                continue
            seen.add(e[2])
            first, last_ts = first or e[1], e[1]
            if e[0] == "u" and not sub:
                close()
                asks += 1
                local = dt.datetime.fromisoformat(e[1].replace("Z", "+00:00")).astimezone()
                days.add(local.date())
                daily[local.date().isoformat()] += 1
                hours[local.hour] += 1
            elif e[0] == "s":
                skills.add(e[3])
            elif e[0] == "t":
                if not sub:
                    turn.append(e)
                if e[3] == "Skill" and e[5]:
                    skills.add(e[5])
                if e[3].startswith("mcp__"):
                    servers.add(e[3].split("__")[1])
                if e[3] in ("Agent", "Task"):
                    agents += 1
            elif e[0] == "a":
                if not sub and not e[5]:
                    peak[path] = max(peak[path], e[3])
                out_tok[e[2]] = e[4]
        close()
        if sub:
            for m in {e[1][:16] for e in ev}:
                busy[m] += 1
    summarize(edited, checked, peak.values(), agents, busy, asks, days, hours, daily, longest, sum(out_tok.values()), skills, len(servers), setup(), roles)


def harness(skill_dirs, notes_files, hooks):
    """自分で置いたスキル、指示書、フックの数。指示書は行数と更新日だけを見る。"""
    installed = {os.path.basename(os.path.dirname(f)) for d in skill_dirs for f in glob.glob(os.path.join(d, "*", "SKILL.md"))}
    notes = {os.path.realpath(f) for f in notes_files if os.path.isfile(f) and os.path.getsize(f)}
    lines = 0
    for f in notes:
        with open(f, errors="ignore") as h:
            lines += sum(1 for _ in h)
    return {"installed": installed, "hooks": hooks, "notes_lines": lines,
            "notes_fresh": any(os.path.getmtime(f) > time.time() - DAYS * 86400 for f in notes)}


def setup():
    home = os.path.expanduser("~")
    try:
        with open(os.path.join(CLAUDE, "settings.json")) as f:
            hooks = sum(len(x.get("hooks", [])) for v in json.load(f).get("hooks", {}).values() for x in v)
    except (OSError, ValueError, AttributeError):
        hooks = 0
    return harness([os.path.join(CLAUDE, "skills")], [os.path.join(CLAUDE, "CLAUDE.md"), os.path.join(home, "CLAUDE.md"), os.path.join(home, "AGENTS.md")], hooks)


def summarize(edited, checked, peaks, agents, busy, asks, days, hours, daily, longest, out_tokens, skills, servers, ready, roles):
    """数えたものをまとめて extra.json に書く（Codex 版も同じ形で使う）。"""
    top = max(busy.values(), default=0)
    streak = best = 0
    prev = None
    for d in sorted(days):
        streak = streak + 1 if prev and (d - prev).days == 1 else 1
        best, prev = max(best, streak), d
    ctx = sorted(peaks)
    result = {"edited_turns": edited, "checked_turns": checked, "sessions": len(ctx), "heavy_sessions": sum(c >= 150_000 for c in ctx),
              "median_peak": ctx[len(ctx) // 2] if ctx else 0, "agents": agents, "max_parallel": top, "asks": asks,
              "active_days": len(days), "streak": best, "peak_hour": hours.most_common(1)[0][0] if hours else None,
              "night_share": sum(v for h, v in hours.items() if h >= 22 or h < 5) / max(1, sum(hours.values())),
              "longest_run": longest, "out_tokens": out_tokens, "servers": servers, "jobs": roles.most_common(), "skills_installed": len(ready["installed"]),
              "skills_used": len(ready["installed"] & {n.split(":")[-1] for n in skills}),
              "hooks": ready["hooks"], "notes_lines": ready["notes_lines"], "notes_fresh": ready["notes_fresh"], "daily": sorted(daily.items())}
    with open(os.path.join(OUT, "extra.json"), "w") as f:
        json.dump(result, f)
    print(result)


if __name__ == "__main__":
    main()
