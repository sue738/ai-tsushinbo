---
name: ai-tsushinbo
description: Claude Code や Codex の使い方を手元の記録から採点し、AI通信簿の画像を作る。「AI通信簿」「通信簿を作って」「AIの使い方を採点して」と言われたら使う。
---

# AI通信簿を作る

1. 実行の前に、判定役を呼ぶかどうかを本人に聞く。
   - 呼ぶ: 依頼の冒頭（300字まで）と返答の締め（300字まで）を判定役の AI に送り、本人の利用枠を使う。5項目で採点する。
   - 呼ばない: 追加の送信も費用もない。3項目で採点する。
2. このスキルのフォルダにある `scripts/run.py` を実行する。いま自分が動いている道具を `--source` で指定する。呼ばない場合は `--no-judge` を付ける。

       python3 "<このスキルのフォルダ>/scripts/run.py" --source claude|codex [--no-judge]

   Codex では、判定役の呼び出し（通信）、`~/.ai-tsushinbo` への書き込み、Chrome での画像化にサンドボックスの外の実行が要る。本人の承認をもらって実行する。
3. `~/.ai-tsushinbo/<claude か codex>/score.json` を読み、点と、よくできている所、次に伸ばす所を短く伝える。けなす言い方はしない。
4. 同じフォルダの `card.png` を開いて見せる。
5. `report.html` と `turns.json` には本人の依頼文が入る。共有しないように伝える。
