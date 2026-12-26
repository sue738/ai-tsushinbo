"""指示書・スキル・フックを数える。自分のもの、記録に出てくるプロジェクトのもの、有効なプラグインのものを見る。
指示書は行数と更新日だけ、フックは数だけを使う。"""
import glob
import hashlib
import json
import os
import time

from criteria import SHORT_LINES
from paths import CLAUDE, CODEX, DAYS, SOURCE


def load(path):
    try:
        with open(path) as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def projects(cwds):
    """作業したフォルダから、git の一番上まで（無ければホームの手前まで）をたどる。"""
    home = os.path.realpath(os.path.expanduser("~"))
    out = set()
    for cwd in cwds:
        d = os.path.realpath(cwd)
        while d != home and d != os.path.dirname(d):
            if os.path.isdir(d):
                out.add(d)
            if os.path.exists(os.path.join(d, ".git")):
                break
            d = os.path.dirname(d)
    return sorted(out)


def plugins():
    if SOURCE == "codex":
        return glob.glob(os.path.join(CODEX, "plugins", "cache", "*", "*", "*"))
    on = load(os.path.join(CLAUDE, "settings.json")).get("enabledPlugins") or {}
    installed = load(os.path.join(CLAUDE, "plugins", "installed_plugins.json")).get("plugins") or {}
    return [e["installPath"] for name, found in installed.items() if on.get(name) for e in found if e.get("installPath")]


def skill_names(bases):
    names = set()
    for base in bases:
        names |= {os.path.basename(os.path.dirname(f)) for f in glob.glob(os.path.join(glob.escape(base), "skills", "*", "SKILL.md"))}
        names |= {os.path.basename(f)[:-3] for f in glob.glob(os.path.join(glob.escape(base), "commands", "**", "*.md"), recursive=True)}
    return names


def hook_set(paths):
    found = set()
    for path in paths:
        try:
            for event, groups in (load(path).get("hooks") or {}).items():
                for group in groups:
                    for hook in group.get("hooks", []):
                        found.add((event, group.get("matcher", ""), json.dumps(hook, sort_keys=True)))
        except (AttributeError, TypeError):
            pass
    return found


def read_notes(paths):
    """指示書の (行数, 更新日時)。中身が同じもの（作業用の複製など）は1本に数える。"""
    seen = {}
    for path in paths:
        if not os.path.isfile(path):
            continue
        with open(path, "rb") as f:
            body = f.read()
        if body.strip():
            key = hashlib.sha256(body).hexdigest()
            lines = body.count(b"\n") + (not body.endswith(b"\n"))
            seen[key] = (lines, max(os.path.getmtime(path), seen.get(key, (0, 0))[1]))
    return list(seen.values())


def count(cwds):
    home = os.path.expanduser("~")
    roots, extras = projects(cwds), plugins()
    hooks = [os.path.join(x, "hooks", "hooks.json") for x in extras]
    if SOURCE == "codex":
        bases = [CODEX, os.path.join(home, ".agents")] + [os.path.join(r, d) for r in roots for d in (".codex", ".agents")]
        hooks += [os.path.join(CODEX, "hooks.json")] + [os.path.join(r, ".codex", "hooks.json") for r in roots]
        notes = [os.path.join(CODEX, "AGENTS.md"), os.path.join(home, "AGENTS.md")] + [os.path.join(r, "AGENTS.md") for r in roots]
    else:
        bases = [CLAUDE] + [os.path.join(r, ".claude") for r in roots]
        hooks += [os.path.join(CLAUDE, "settings.json")]
        hooks += [os.path.join(r, ".claude", f) for r in roots for f in ("settings.json", "settings.local.json")]
        notes = [os.path.join(CLAUDE, "CLAUDE.md"), os.path.join(home, "CLAUDE.md"), os.path.join(home, "AGENTS.md")]
        notes += [os.path.join(r, f) for r in roots for f in ("CLAUDE.md", "AGENTS.md", os.path.join(".claude", "CLAUDE.md"))]
    found = read_notes(notes)
    return {"known": skill_names(bases + extras), "hooks": len(hook_set(hooks)), "notes_count": len(found),
            "notes_short": len(found) > 0 and sum(n <= SHORT_LINES for n, _ in found) * 2 >= len(found),
            "notes_max": max((n for n, _ in found), default=0),
            "notes_fresh": any(m > time.time() - DAYS * 86400 for _, m in found)}
