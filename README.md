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

## 通信簿の解説

通信簿の画像と一緒に、2枚目の解説 `guide.png` ができます（文章は `guide.txt`）。項目の意味、先生からのことば、AI の使い方のコツが書かれています。
入るのは点と集計した数だけで、依頼の文章は入りません。

## 採点する項目

使いこみ・モデル選び・しくみづくり・頼み方・任せ方の5つです。満点の線と数え方は [CRITERIA.md](CRITERIA.md) にあります。
下の欄には出席日数、できた友だち（裏で呼んだAIの数。100人以上で「100人達成」）、係が出ます。調べた期間（直近30日）を毎日使うと「皆勤賞」が付きます。
係は、依頼ごとにAIがした仕事で決めます（図書係＝調べ物、学級委員＝裏のAIをまとめる、おつかい係＝画面の操作、掲示係＝資料を載せる、工作係＝プログラム、図工係＝見た目、生き物係＝自分の道具の手入れ、放送係＝連絡）。
依頼に鍵の形をした文字列があれば、伏せ字にして保存し、手元の `report.html` で知らせます。画像には出しません。

## 何を読み、何を送るか

- 読む: `~/.claude/projects`（`CLAUDE_CONFIG_DIR`）か、`~/.codex/sessions`（`CODEX_HOME`）の記録。あわせて、記録に出てくる作業フォルダと有効なプラグインにある指示書（行数と更新日だけ）、スキルの名前、フックの数
- 書く: `~/.ai-tsushinbo/claude` か `~/.ai-tsushinbo/codex`（`TSUSHINBO_OUT` で変更可）
- 送る: `--no-judge` を付けると何も送りません。付けないと、抜き出した依頼の冒頭と返答の締め（依頼は600字、締めは300字まで）などを、Claude Code なら `claude -p` で Anthropic に、Codex なら `codex exec` で OpenAI に送ります。依頼が多い人で最大500件ほどで、利用枠を使います（API料金換算で4ドル前後）。

`report.html` `turns.json` `labels*.json` には依頼文が入ります。共有しないでください。
画像（`card.png`）には依頼文、プロジェクト名、金額は入りません。利用の量や時間帯の数字は入ります。

## 限界

- 「軽いモデルで足りた」は依頼の見た目からの推定で、実際にやらせて確かめてはいません。
- 「任せ方」は任せた量だけを見ていて、任せた結果の良し悪しは見ていません。
- 抜き取りは費用の大中小で分けます。費用はプログラム内の表で計算するので、新しいモデルは `collect.py` か `codex.py` の `PRICE` に足してください。表にないモデルは費用0になります。
- 字体は游教科書体を使います。ない環境では別の字体になります。
