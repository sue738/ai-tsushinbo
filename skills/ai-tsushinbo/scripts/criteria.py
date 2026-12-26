"""点の付け方。数字と説明はこのファイルだけに書く。 python3 criteria.py で CRITERIA.md の中身を出す。"""
from paths import DAYS

VERSION = 2
FULL_DAYS, FULL_ASKS = 20, 300
FULL_MATCH, MIN_MODEL = .90, 30
FULL_SKILLS, FULL_HOOKS, FULL_SERVERS, SHORT_LINES = 5, 3, 3, 200
NOTE_BASE, NOTE_SHORT, NOTE_FRESH = 40, 30, 30
FULL_CLEAR, MIN_FIRST, MAX_FIRST = .80, 20, 150
LONG_CALLS, FULL_LONG, FULL_BACK, MIN_ASKS = 10, .30, .40, 30
HEADROOM = 30
GRADES = ((85, "S"), (70, "A"), (50, "B"), (0, "C"))
TITLES = ("使いこみ", "モデル選び", "しくみづくり", "頼み方", "任せ方")

# 項目: (何を見るか, 点の付け方)
RULES = {
    "使いこみ": ("どれだけ使ったか。",
             f"「使った日÷{FULL_DAYS}日」と「依頼÷{FULL_ASKS}件」の平均。どちらも100点が上限。"),
    "モデル選び": ("仕事の重さに合うAIを選べたか。",
              f"依頼と裏のAIへの指示のそれぞれで合っていた割合を出し、その平均÷{FULL_MATCH:.0%}。合っていないのは、軽い仕事に最上位のAIを使ったときと、"
              f"軽いAIの返事が足りず重い仕事で言い直したとき。{MIN_MODEL}件以上判定できたら点をつける。"),
    "しくみづくり": ("毎回言わなくて済む仕組みを用意して、使っているか。",
               f"次の4つの平均。指示書（あれば{NOTE_BASE}点、半分以上が{SHORT_LINES}行以内なら+{NOTE_SHORT}点、{DAYS}日以内に直していれば+{NOTE_FRESH}点）、"
               f"使ったスキル÷{FULL_SKILLS}種類、フック÷{FULL_HOOKS}個、外の道具÷{FULL_SERVERS}種類。"
               "自分・プロジェクト・プラグインのものを数え、最初から入っているスキルは数えない。"),
    "頼み方": ("頼み始めの文がはっきりしているか。",
            f"会話の最初の依頼（最大{MAX_FIRST}件を抜き取り）のうち、「何を」「どうなったら完成か」「理由や条件」が"
            f"2つ以上ある割合÷{FULL_CLEAR:.0%}。{MIN_FIRST}件以上判定できたら点をつける。"),
    "任せ方": ("まとまった仕事を任せているか。",
            f"「AIが{LONG_CALLS}回以上続けて作業した依頼の割合÷{FULL_LONG:.0%}」と「裏のAIがやった作業の割合÷{FULL_BACK:.0%}」の平均。"
            f"依頼{MIN_ASKS}件以上で点をつける。"),
}

COMMON = [
    f"数えるのは、直近{DAYS}日にそのパソコンに残っている記録です。依頼は自分で打ったもので、自動実行や機械が入れた文は数えません。",
    f"総合は、点がついた項目の平均です。使いこみの点+{HEADROOM}点を超えません。",
    "85点以上がS、70点以上がA、50点以上がB、それより下がCです。丸は70点以上が「よくできる」、50点以上が「できる」、それより下が「もう少し」です。",
    "モデル選びと頼み方は、抜き取った依頼を2つの判定役が読むので、数点ぶれます。",
    "Claude Code と Codex は判定役も記録の形も違うので、点を比べないでください。",
    "満点の線は仮に決めたものです。比べるときは、同じ版の基準で付けた点を使ってください。",
]


def doc():
    rows = "\n".join(f"| {title} | {see} | {how} |" for title, (see, how) in RULES.items())
    notes = "\n".join(f"- {line}" for line in COMMON)
    return f"# 採点の基準（第{VERSION}版）\n\n| 項目 | 見るもの | 点の付け方（0〜100点） |\n|---|---|---|\n{rows}\n\n{notes}\n"


if __name__ == "__main__":
    print(doc(), end="")
