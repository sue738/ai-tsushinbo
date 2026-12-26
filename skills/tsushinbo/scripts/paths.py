"""読む場所と書く場所。結果は自分のホームの下にだけ書く。"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CLAUDE = os.path.expanduser(os.environ.get("CLAUDE_CONFIG_DIR", "~/.claude"))
ROOT = os.path.join(CLAUDE, "projects")
OUT = os.path.expanduser(os.environ.get("TSUSHINBO_OUT", "~/.cc-tsushinbo"))
DAYS = int(os.environ.get("TSUSHINBO_DAYS", "30"))
os.makedirs(OUT, mode=0o700, exist_ok=True)
