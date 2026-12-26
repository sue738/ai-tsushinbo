"""X に1本ずつ貼る投稿文を posts.txt に書き出す。集計した数だけを使い、依頼の文章は入れない。"""
import os

from paths import DAYS, OUT

NEXT = {"モデル選び": "軽い仕事は軽いAIに頼んで", "しくみづくり": "よくやる作業をスキルにして",
        "スキル": "使っていないスキルを整理して", "フック": "守りたい決まりをフックにして",
        "指示書": "指示書を短く整えて", "外の道具": "よく使うサービスをAIにつないで",
        "頼み方": "どうなったら完成かまで伝えて", "任せ方": "もう少しまとめて任せて"}


def build(d, kind, duty, weak):
    ex, stats = d["extra"], d.get("stats", {})
    head = f"{d['tool']} の使い方を採点する「AI通信簿」をもらいました。"
    if weak is None:  # 記録が少ないときは1本だけ
        return [f"{head}\nまだ依頼が{d['asks']}件なので、点はこれからです。\nもっと使ってみたいと思っています。\n#AI通信簿"]
    by = {a["title"]: a for a in d["axes"]}
    out = [f"{head}\n総合は{d['total']}点の{d['grade']}、タイプは「{kind}」です。\n項目ごとに振り返ります。\n#AI通信簿"]

    def add(title, *lines):
        if title in by and by[title]["score"] is not None:
            out.append("\n".join([f"【{title}】{by[title]['score']}点", *filter(None, lines)]))

    days = ex["active_days"]
    add("使いこみ", f"この1か月で{days}日使い、{d['asks']:,}件お願いしていました。", "皆勤賞でした。" if days >= DAYS else "")
    score = (by.get("モデル選び") or {}).get("score")
    if score is not None:
        add("モデル選び", "仕事の重さに合わせてAIを選べていました。" if score >= 85 else
            "だいたいは仕事に合うAIを選べていました。" if score >= 70 else "軽いAIで足りる仕事にも、強いAIを使っていました。")
    add("しくみづくり",
        f"自分で置いたスキル{ex['skills_installed']}個のうち、{ex['skills_used']}個が活躍しました。" if ex["skills_installed"] else "スキルはこれから作っていきます。",
        f"決まりを自動で守らせるフックは{ex['hooks']}個あります。" if ex["hooks"] else "")
    if "clear" in stats:
        add("頼み方", f"仕事を頼み始めるとき、「何を」「どこまで」「なぜ」を2つ以上伝えていたのは{stats['clear']:.0%}でした。")
    add("任せ方", f"依頼の{stats['long']:.0%}で、AIが10回以上続けて作業していました。",
        f"全体の作業の{stats['back']:.0%}は、裏で呼んだAIの担当です。" if stats["back"] >= .01 else "")
    extra = [f"裏で呼んだAIを友だちと数えたら、{ex['agents']:,}人できていました。" if ex["agents"] else "",
             f"係は{duty.replace('・', 'と')}でした。" if duty != "これから" else ""]
    if any(extra):
        out.append("\n".join(["【おまけ】", *filter(None, extra)]))
    out.append(f"次は、{NEXT.get(by[weak].get('low'), NEXT[weak])}いきたいと思っています。")
    return out


def write(d, kind, duty, weak):
    path = os.path.join(OUT, "posts.txt")
    posts = build(d, kind, duty, weak)
    with open(path, "w") as f:
        f.write("\n\n".join(f"---- {i}本目{'（画像を添える）' if i == 1 else ''} ----\n{p}" for i, p in enumerate(posts, 1)) + "\n")
    return path
