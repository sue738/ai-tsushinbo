# cc-tsushinbo（Claude Code 通信簿）

Claude Code の直近30日の会話記録を手元で読み、使い方を採点して、共有用の正方形の画像を作ります。
Score your Claude Code habits from local transcripts and get a shareable card (UI is Japanese).

## 使い方

Claude Code から:

    /plugin marketplace add <owner>/cc-tsushinbo
    /plugin install cc-tsushinbo@cc-tsushinbo

そのあと「通信簿を作って」と言います。

コマンドラインから:

    git clone https://github.com/<owner>/cc-tsushinbo
    python3 cc-tsushinbo/skills/tsushinbo/scripts/run.py --no-judge --open

必要なもの: Python 3.9 以上、Claude Code の会話記録、画像にするなら Google Chrome。追加のライブラリは不要です。
動作を確かめたのは macOS だけです。

## 採点する項目

| 項目 | 見ているもの | 判定役 |
|---|---|---|
| 任せ方 | 出力のうち、裏で動く軽いモデルがやった割合（50%で満点） | 不要 |
| 会話の仕切り直し | 重い会話を1時間以上あけて再開したことなどの余分な費用 | 不要 |
| 確かめる力 | コードを直したあと、テストや画面で確かめた割合（90%で満点） | 不要 |
| モデル選び | 軽いモデルで足りた依頼の分の余分な費用 | 必要 |
| 一発で通る | 前の返答への言い直しの割合 | 必要 |

満点の線は仮のものです。他の人との比較ではなく、自分の前回と比べるために使ってください。
「確かめる力」の線は [pilot](https://github.com/ShorConsultingInc/pilot) の値を参考にしています。

## 何を読み、何を送るか

- 読む: `~/.claude/projects` の会話記録（`CLAUDE_CONFIG_DIR` があればその下）
- 書く: `~/.cc-tsushinbo`（`TSUSHINBO_OUT` で変更可）
- 送る: `--no-judge` を付けると何も送りません。付けないと、抜き出した依頼の冒頭と返答の締め（各300字まで）などを、あなたの `claude -p` で Anthropic に送ります。依頼が多い人で最大360件ほどで、利用枠を使います（API料金換算で数ドル）。

`report.html` `turns.json` `labels*.json` には依頼文が入ります。共有しないでください。
画像（`card-a.png` `card-b.png`）には依頼文、プロジェクト名、金額は入りません。利用の量や時間帯の数字は入ります。

## 限界

- 「軽いモデルで足りた」は依頼の見た目からの推定で、実際にやらせて確かめてはいません。
- 「任せ方」は任せた量だけを見ていて、任せた結果の良し悪しは見ていません。
- 料金はプログラム内の表で計算します。新しいモデルは `collect.py` の `PRICE` に足してください。
