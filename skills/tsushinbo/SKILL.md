---
name: tsushinbo
description: Claude Code の使い方を手元の会話記録から採点し、通信簿と共有用の画像を作る。「cc通信簿」「通信簿」「Claude Code の使い方を採点して」「AIの使い方を評価して」と言われたら使う。
---

# cc通信簿を作る

1. 実行の前に、判定役を呼ぶかどうかを本人に聞く。
   - 呼ぶ: 依頼の冒頭（300字まで）と返答の締め（300字まで）を `claude -p` で Anthropic に送り、本人の利用枠を使う。5項目で採点する。
   - 呼ばない: 追加の送信も費用もない。3項目で採点する。
2. このスキルのフォルダにある `scripts/run.py` を実行する。呼ばない場合は `--no-judge` を付ける。

       python3 "<このスキルのフォルダ>/scripts/run.py" [--no-judge]

3. `~/.cc-tsushinbo/score.json` を読み、点と強み・伸びしろを短く伝える。
4. `~/.cc-tsushinbo/card-a.png` と `card-b.png` を開いて見せる。
5. `report.html` と `turns.json` には本人の依頼文が入る。共有しないように伝える。
