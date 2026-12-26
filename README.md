# AI通信簿（ai-tsushinbo）

Claude Code か Codex の直近30日の記録を手元で読み、使い方を採点して、通信簿の形の画像を作ります。
Claude Code から起動すれば Claude Code の記録を、Codex から起動すれば Codex の記録を読みます。
Get a report card for how you use Claude Code or Codex, scored from local transcripts (UI is Japanese).

## 使い方

Claude Code から:

    /plugin marketplace add sue738/ai-tsushinbo
    /plugin install ai-tsushinbo@ai-tsushinbo

Codex から:

    codex plugin marketplace add sue738/ai-tsushinbo
    codex plugin add ai-tsushinbo@ai-tsushinbo

そのあと「AI通信簿を作って」と言います。

コマンドラインから:

    git clone https://github.com/sue738/ai-tsushinbo
    python3 ai-tsushinbo/skills/ai-tsushinbo/scripts/run.py --source claude --no-judge --open

必要なもの: Python 3.9 以上、Claude Code か Codex の記録、画像にするなら Google Chrome。追加のライブラリは不要です。
動作を確かめたのは macOS だけです。Codex は CLI 0.17x の記録で確かめました。

## 採点する項目

どれだけ使う・何を選ぶ・何をそろえる・どう頼む・どう確かめる、の5つです。

| 項目 | 見ているもの | 判定役 |
|---|---|---|
| 使いこみ | 使った日（20日で満点）と依頼の数（300件で満点） | 不要 |
| モデル選び | 軽いモデルで足りた依頼の分の余分な費用 | 必要 |
| 道具づかい | 裏で動く軽いモデルの割合（50%で満点）、使ったスキル（5種類で満点）と外の道具（MCP、3種類で満点）、指示書とフックの有無 | 不要 |
| 頼み方 | 前の返答への言い直しの割合と、重い会話を1時間以上あけて再開したことなどの余分な費用 | 言い直しだけ必要 |
| 確かめる力 | コードを直したあと、テストや画面で確かめた割合（90%で満点） | 不要 |

「軽いモデル」は、Claude Code では Sonnet と Haiku、Codex では Sol・Terra・Luna です。
総合点は項目の平均ですが、「使いこみ」の点+30点を超えません。少ししか使っていないうちは高い点が出ないようにするためです。
満点の線は仮のものです。他の人との比較ではなく、自分の前回と比べるために使ってください。
依頼が30件に満たないうちは、通信簿に「点は参考」と出ます。
「確かめる力」の線は [pilot](https://github.com/ShorConsultingInc/pilot) の値を参考にしています。

## 何を読み、何を送るか

- 読む: `~/.claude/projects`（`CLAUDE_CONFIG_DIR`）か、`~/.codex/sessions`（`CODEX_HOME`）
- 書く: `~/.ai-tsushinbo/claude` か `~/.ai-tsushinbo/codex`（`TSUSHINBO_OUT` で変更可）
- 送る: `--no-judge` を付けると何も送りません。付けないと、抜き出した依頼の冒頭と返答の締め（各300字まで）などを、Claude Code なら `claude -p` で Anthropic に、Codex なら `codex exec` で OpenAI に送ります。依頼が多い人で最大360件ほどで、利用枠を使います（API料金換算で数ドル）。

`report.html` `turns.json` `labels*.json` には依頼文が入ります。共有しないでください。
画像（`card.png`）には依頼文、プロジェクト名、金額は入りません。利用の量や時間帯の数字は入ります。

## 限界

- 「軽いモデルで足りた」は依頼の見た目からの推定で、実際にやらせて確かめてはいません。
- 「任せ方」は任せた量だけを見ていて、任せた結果の良し悪しは見ていません。
- 料金はプログラム内の表で計算します。新しいモデルは `collect.py` か `codex.py` の `PRICE` に足してください。表にないモデルは費用0になります。
- 字体は游教科書体を使います。ない環境では別の字体になります。
