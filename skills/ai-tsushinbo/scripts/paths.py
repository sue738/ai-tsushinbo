"""読む記録（Claude Code か Codex）と、書く場所。結果は自分のホームの下にだけ書く。"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
# 指定が無ければ、いま動いている道具を読む。Codex の中のシェルには CODEX_THREAD_ID がある
SOURCE = os.environ.get("TSUSHINBO_SOURCE") or ("codex" if os.environ.get("CODEX_THREAD_ID") or os.environ.get("CODEX_SANDBOX") else "claude")
TOOL = {"claude": "Claude Code", "codex": "Codex"}[SOURCE]
CLAUDE = os.path.expanduser(os.environ.get("CLAUDE_CONFIG_DIR", "~/.claude"))
CODEX = os.path.expanduser(os.environ.get("CODEX_HOME", "~/.codex"))
ROOT = os.path.join(CLAUDE, "projects")
OUT = os.path.expanduser(os.environ.get("TSUSHINBO_OUT", os.path.join("~/.ai-tsushinbo", SOURCE)))
DAYS = int(os.environ.get("TSUSHINBO_DAYS", "30"))
os.makedirs(OUT, mode=0o700, exist_ok=True)
