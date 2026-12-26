#!/usr/bin/env python3
"""通信簿を作る。 python3 run.py [--no-judge] [--open]"""
import os
import subprocess
import sys

from paths import HERE, OUT

judge = "--no-judge" not in sys.argv
steps = [["collect.py"], ["extra.py"]] + ([["judge.py"], ["judge.py", "agents"]] if judge else []) + [["report.py"] + ([] if judge else ["--no-judge"]), ["card.py"]]
for step in steps:
    print("==", " ".join(step), flush=True)
    if subprocess.run([sys.executable, os.path.join(HERE, step[0]), *step[1:]]).returncode:
        sys.exit(f"{step[0]} で止まりました")
print("\n結果:", OUT)
if "--open" in sys.argv:
    subprocess.run(["open" if sys.platform == "darwin" else "xdg-open", os.path.join(OUT, "report.html")])
