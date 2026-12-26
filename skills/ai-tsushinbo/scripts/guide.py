"""通信簿の2枚目「解説」を作る。項目の意味と先生からのことば、AI の使い方のコツを並べる。依頼の文章は入れない。"""
import os

from criteria import COMMON, RULES, TITLES, VERSION
from paths import DAYS, OUT, SOURCE
from shot import CHROME, FONT, HEAD, INK, PAPER, RED, RULE, SUB, shoot

NOTES, LIGHT = ("AGENTS.md", "Sol・Terra・Luna") if SOURCE == "codex" else ("CLAUDE.md", "Sonnet・Haiku")
HTML, PNG, TXT = (os.path.join(OUT, "guide." + ext) for ext in ("html", "png", "txt"))
DUTIES = {"図書係": "調べ物", "学級委員": "裏のAIのまとめ役", "掲示係": "資料を載せる", "おつかい係": "画面の操作",
          "工作係": "プログラムを作る", "図工係": "見た目を作る", "生き物係": "自分の道具の手入れ", "放送係": "連絡"}


def level(score):
    return "" if score is None else "よくできる" if score >= 70 else "できる" if score >= 50 else "もう少し"


def sections(d, kind, duty, few):
    ex, stats = d["extra"], d.get("stats", {})
    by = {a["title"]: a["score"] for a in d["axes"]}
    good = {title: (by.get(title) or 0) >= 70 for title in TITLES}
    none = "今回は点をつけていません（判定役を呼んでいないか、判定できた件数が足りません）。"
    items = []

    def item(title, comment, tip, words=()):
        see, how = RULES[title]
        items.append({"title": title, "score": by.get(title), "what": see, "how": how, "comment": comment, "tip": tip, "words": words})

    days = ex["active_days"]
    praise = "毎日よく取り組みました。" if ex["streak"] >= DAYS else "よく使えています。" if good["使いこみ"] else "まずは毎日ひとつ、頼んでみましょう。"
    item("使いこみ",
         f"{days}日使い、{d['asks']:,}件お願いしました。{praise}",
         "使う回数が増えると、任せられる仕事と苦手な仕事が分かってきます。")

    if by.get("モデル選び") is None:
        comment = none
    else:
        found = "、".join(f"{label}{n}件では{m:.0%}" for label, n, m in stats["sides"])
        low = "と".join(label for label, _, m in stats["sides"] if m < .7)  # 片方が低ければ、そこを指す
        praise = f"{low}は、軽い仕事を軽いAIにも任せてみましょう。" if low else "よく選べています。"
        comment = f"仕事に合うAIを使っていたのは、{found}でした。{praise}"
    item("モデル選び", comment,
         f"調べ物や決まった直しは軽いAI（{LIGHT}）で足ります。設計や原因の分からない不具合は、強いAIが頼りになります。切り替えは /model です。")

    praise = "自分で道具をそろえて、しっかり使えています。" if good["しくみづくり"] else "よくやる作業を、ひとつスキルにしてみましょう。"
    item("しくみづくり",
         f"スキルを{ex['skills_used']}種類使いました。フックは{ex['hooks']}個、指示書は{ex['notes_count']}本（いちばん長いもので{ex['notes_max']}行）、"
         f"外の道具は{ex['servers']}種類です。{praise}",
         "同じことを2回頼んだら、指示書かスキルに残しましょう。指示書は短いほど守られやすくなります。",
         ((f"指示書（{NOTES}）", "毎回読まれる約束ごと"), ("スキル", "よくやる作業の手順をまとめたもの"),
          ("フック", "決まったタイミングで自動で動くもの"), ("外の道具（MCP）", "SlackやNotionなどとAIをつなぐもの")))

    if by.get("頼み方") is None:
        comment = none
    else:
        praise = "相手に伝わる頼み方ができています。" if good["頼み方"] else "もうひとこと足すと、もっと伝わります。"
        comment = f"会話の最初の依頼{stats['judged_first']}件のうち{stats['clear']:.0%}で、2つ以上書けていました。{praise}"
    item("頼み方", comment,
         "「ログインのボタンが押せないので直して」に「押してトップに移れば完成です」を足すと、やり直しが減ります。")

    praise = "まとまった仕事を、上手に任せています。" if good["任せ方"] else "次は、ゴールを伝えてまとめて任せてみましょう。"
    item("任せ方",
         none if by.get("任せ方") is None else
         f"依頼の{stats.get('long', 0):.0%}でAIが10回以上続けて作業し、作業の{stats.get('back', 0):.0%}は裏で呼んだAIが受け持ちました。{praise}",
         "手順を1つずつ言うより、ゴールと確かめ方を伝えましょう。たくさん読む作業は裏のAIに出すと、会話が散らかりません。")

    names = duty.split("・")
    mine = "、".join(f"{name}は{DUTIES[name]}" for name in names if name in DUTIES)
    others = "、".join(name for name in DUTIES if name not in names)
    tail = [("タイプ", kind, "記録が増えると、呼び名が決まります。" if few else "点の高い項目と、これから伸びる項目の組み合わせで決まる呼び名です。"),
            ("出席日数", f"{days}日", f"AIを使った日の数です。調べた期間（直近{DAYS}日）を毎日使うと皆勤賞です。"),
            ("できた友だち", f"{ex['agents']:,}人", "裏で呼んだAI（サブエージェント）の数です。100人以上で「100人達成」です。"),
            ("係", duty, "AIにしてもらった仕事で多いものです。" + (f"{mine}の係です。ほかに{others}があります。" if mine else ""))]

    intro = ["AIの使い方を5つの項目で見ています。", *COMMON]
    if few:
        intro.append(f"依頼がまだ{d['asks']}件なので、今回の点は参考です。")
    return {"intro": intro, "items": items, "tail": tail}


def plain(s):
    out = ["AI通信簿の解説", "\n".join(s["intro"])]
    for i in s["items"]:
        score = "点なし" if i["score"] is None else f"{i['score']}点・{level(i['score'])}"
        out.append("\n".join([f"■ {i['title']}（{score}）", f"見ていること：{i['what']}", f"点の付け方：{i['how']}", f"先生から：{i['comment']}", f"コツ：{i['tip']}",
                              *(f"・{name}：{meaning}" for name, meaning in i["words"])]))
    out += [f"■ {label}：{value}\n{note}" for label, value, note in s["tail"]]
    return "\n\n".join(out) + "\n"


def page(d, s):
    year, month, day = d["since"].split("-")
    rows = ""
    for i in s["items"]:
        words = "".join(f"<li><b>{name}</b>…{meaning}</li>" for name, meaning in i["words"])
        score = "－" if i["score"] is None else f"{i['score']}<small>点</small>"
        rows += (f'<tr><th>{i["title"]}<span class="n">{score}</span><span class="lv">{level(i["score"])}</span></th>'
                 f'<td><p class="what">{i["what"]}</p><p class="what">点の付け方：{i["how"]}</p><p class="say">{i["comment"]}</p><p class="tip"><em>コツ</em>{i["tip"]}</p>'
                 + (f"<ul>{words}</ul>" if words else "") + "</td></tr>")
    tail = "".join(f'<tr><th>{label}</th><td><p class="say">{value}</p><p class="what">{note}</p></td></tr>' for label, value, note in s["tail"])
    return f"""<!doctype html><html lang="ja"><meta charset="utf-8"><style>
html,body{{margin:0;background:{PAPER};color:{INK};font-family:{FONT};font-weight:500;line-break:strict;word-break:auto-phrase}}
.sheet{{box-sizing:border-box;width:1080px;padding:26px}}
.frame{{border:5px solid {RULE};padding:9px}} .inner{{border:1.5px solid {RULE};padding:30px 30px 34px}}
h1{{margin:0;font-size:64px;line-height:1.2}} h1 span{{font-size:40px;margin-left:20px;color:{RED}}}
.date{{margin:4px 0 18px;font-size:22px;color:{SUB}}} .intro{{margin:0 0 20px;font-size:21px;line-height:1.7}}
table{{width:100%;border-collapse:collapse;border:3px solid {RULE};margin-bottom:18px}}
th,td{{border:1.5px solid {RULE};padding:14px 18px;vertical-align:top}}
th{{width:176px;background:{HEAD};font-size:26px;text-align:center;font-weight:700}}
.n{{display:block;font-size:44px;margin-top:8px}} .n small{{font-size:20px;margin-left:4px}}
.lv{{display:block;font-size:19px;color:{RED}}}
p{{margin:0;text-wrap:pretty}} .what{{font-size:19px;color:{SUB};line-height:1.6}} .say{{font-size:25px;line-height:1.65;margin:6px 0}}
.tip{{font-size:20px;line-height:1.65}} em{{font-style:normal;color:{RED};font-weight:700;margin-right:10px}}
ul{{margin:8px 0 0;padding:8px 0 0;border-top:1px dashed {RULE};list-style:none;font-size:18px;line-height:1.7}}
.tail .say{{margin:0 0 2px}}
</style><div class="sheet"><div class="frame"><div class="inner">
<h1>AI通信簿<span>解説</span></h1>
<p class="date">{d['tool']} の使い方　{year}年{int(month)}月{int(day)}日からの記録　基準の第{VERSION}版</p>
<p class="intro">{"<br>".join(s["intro"])}</p>
<table>{rows}</table><table class="tail">{tail}</table>
</div></div></div>
<script>document.body.setAttribute("data-h", document.querySelector(".sheet").offsetHeight)</script>"""


def write(d, kind, duty, few):
    """文章と HTML を書き出す。画像は render() で作る。"""
    s = sections(d, kind, duty, few)
    with open(TXT, "w") as f:
        f.write(plain(s))
    with open(HTML, "w") as f:
        f.write(page(d, s))
    return TXT


def render():
    return PNG if CHROME and shoot(HTML, PNG, 1080) else HTML
