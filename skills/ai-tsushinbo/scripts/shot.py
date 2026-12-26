"""通信簿の紙の色と書体、Chrome で画像にする処理。"""
import os
import re
import shutil
import subprocess

PAPER, INK, SUB, RULE, HEAD, RED = "#fffdf6", "#23262b", "#6d6f73", "#4a5a50", "#e9f0e6", "#d5372b"
FONT = '"YuKyokasho Yoko","YuKyokasho","Klee","UD Digi Kyokasho N-R","Klee One",serif'
CHROME = next((p for p in (os.environ.get("CHROME"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                           shutil.which("google-chrome"), shutil.which("chromium")) if p and os.path.exists(p)), None)


def chrome(*args):
    return subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", *args], capture_output=True, timeout=60)


def shoot(src, png, width, height=None):
    """src の HTML を png にする。height が無ければ、ページの高さを測って合わせる。できたら True。"""
    if os.path.exists(png):
        os.remove(png)  # 前の回の画像を、今回のものと取り違えないようにする
    if height is None:
        found = re.search(rb'data-h="(\d+)"', chrome(f"--window-size={width},800", "--dump-dom", "file://" + src).stdout)
        if not found:
            return False
        height = int(found.group(1))
    r = chrome(f"--window-size={width},{height}", "--force-device-scale-factor=2", f"--screenshot={png}", "file://" + src)
    return not r.returncode and os.path.exists(png)
