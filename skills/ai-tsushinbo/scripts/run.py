#!/usr/bin/env python3
"""通信簿を作る。 python3 run.py [--source claude|codex] [--no-judge] [--open]"""
import os
import subprocess
import sys

if "--source" in sys.argv:
    value = (sys.argv[sys.argv.index("--source") + 1:] or [""])[0]
    if value not in ("claude", "codex"):
        sys.exit("--source は claude か codex です")
    os.environ["TSUSHINBO_SOURCE"] = value

from paths import HERE, OUT, SOURCE, TOOL  # noqa: E402

judge = "--no-judge" not in sys.argv
steps = [["codex.py"]] if SOURCE == "codex" else [["collect.py"], ["extra.py"]]
steps += [["judge.py"], ["judge.py", "agents"]] if judge else []
steps += [["report.py"] + ([] if judge else ["--no-judge"]), ["card.py"]]
print(f"{TOOL} の記録を読みます", flush=True)
for step in steps:
    print("==", " ".join(step), flush=True)
    if subprocess.run([sys.executable, os.path.join(HERE, step[0]), *step[1:]]).returncode:
        sys.exit(f"{step[0]} で止まりました")
print("\n結果:", OUT)
if "--open" in sys.argv:
    subprocess.run(["open" if sys.platform == "darwin" else "xdg-open", os.path.join(OUT, "card.png")])
