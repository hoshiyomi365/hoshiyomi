# -*- coding: utf-8 -*-
"""「今日の12星座ランキング」を、その日の正午（日本時間）の天体位置から作る。

  python3 build_ranking.py                       今日の分で seiza.html・data/ranking.json・sitemap.xml の日付を作り直す
  python3 build_ranking.py --date 2027-01-01     指定日
  python3 build_ranking.py --preview out.html --date 2026-12-31 --days 3
                                                 見本（CSS込みの1ファイル、計測・広告タグなし）
"""
import argparse
import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path

from astro import JST, moon_sign_change, positions
from ranking_text import COLORS, HOUSES, PLANETS

ROOT = Path(__file__).resolve().parent.parent
SIGNS = [("おひつじ座", "♈", "3/21〜4/19", "ohitsuji"), ("おうし座", "♉", "4/20〜5/20", "oushi"),
         ("ふたご座", "♊", "5/21〜6/21", "futago"), ("かに座", "♋", "6/22〜7/22", "kani"),
         ("しし座", "♌", "7/23〜8/22", "shishi"), ("おとめ座", "♍", "8/23〜9/22", "otome"),
         ("てんびん座", "♎", "9/23〜10/23", "tenbin"), ("さそり座", "♏", "10/24〜11/22", "sasori"),
         ("いて座", "♐", "11/23〜12/21", "ite"), ("やぎ座", "♑", "12/22〜1/19", "yagi"),
         ("みずがめ座", "♒", "1/20〜2/18", "mizugame"), ("うお座", "♓", "2/19〜3/20", "uo")]
# 角度ごとの点（間は直線でつなぐ）。0・60・120度を追い風、90・180度を向かい風とする伝統的な見方による。
ASPECT = [(0, 4), (30, 0.5), (60, 3.5), (90, -3), (120, 4.5), (150, -0.5), (180, -3)]
# 動きの遅い星を重くすると同じ星座が何か月も有利になるため、火星・木星・土星は軽くする。
WEIGHT = {"月": 1.0, "太陽": 0.22, "水星": 0.2, "金星": 0.22, "火星": 0.12, "木星": 0.12, "土星": 0.1}
WEEK = "月火水木金土日"
DAYS_AHEAD = 14  # 更新が止まっても、この日数は正しい順位を出し続ける
METHOD_START = date(2026, 12, 31)  # この決め方で公開を始めた日


def aspect_points(angle):
    for (a, p), (b, q) in zip(ASPECT, ASPECT[1:]):
        if angle <= b:
            return p + (q - p) * (angle - a) / (b - a)
    return ASPECT[-1][1]


def ranking(day):
    """順位順のリスト。各要素は星座番号・合計点・天体ごとの点・月のいる部屋・月との角度。"""
    pos = positions(datetime(day.year, day.month, day.day, 12, tzinfo=JST))
    rows = []
    for i in range(12):
        center = i * 30 + 15
        angle = {p: abs((lon - center + 180) % 360 - 180) for p, lon in pos.items()}
        part = {}
        for p, w in WEIGHT.items():
            pts = aspect_points(angle[p])
            if p in ("火星", "土星") and angle[p] < 30:  # 重なりは負担と見る
                pts = -2 * (1 - angle[p] / 30) + 0.5 * angle[p] / 30
            part[p] = w * pts
        rows.append({"sign": i, "score": sum(part.values()), "part": part,
                     "house": (int(pos["月"] // 30) - i) % 12 + 1, "angle": angle["月"]})
    rows.sort(key=lambda r: -r["score"])
    return rows, pos


def comments(rows, day):
    """順位順の文章。同じ日に同じ一文を2度使わず、上位3つには向かい風の文を付けない。"""
    n, used, out = day.toordinal(), set(), []
    for rank, row in enumerate(rows, 1):
        theme, good, care = HOUSES[row["house"]][1][n % 3]
        order = sorted(PLANETS, key=lambda p: -abs(row["part"][p] / WEIGHT[p]))
        s = (n + row["sign"]) % 3
        order = order[s:3] + order[:s] + order[3:]
        cand = [PLANETS[p][0 if row["part"][p] >= 0 else 1][(n + v) % 2]
                for v in (0, 1) for p in order if rank > 3 or row["part"][p] >= 0]
        sub = next((c for c in cand if c not in used), "")
        used.add(sub)
        out.append((theme + (good if rank <= 6 else care), sub))
    return out


def lucky_colors(rows, day):
    """星座ごとに、角度のよい天体の色を選ぶ。12星座で色が重ならないよう上位から決める。"""
    n, used, out = day.toordinal(), set(), []
    for row in rows:
        order = sorted(COLORS, key=lambda p: -row["part"][p] / WEIGHT[p])
        pick = next((p, c) for p in order for c in (COLORS[p][n % 2], COLORS[p][1 - n % 2]) if c[0] not in used)
        used.add(pick[1][0])
        out.append(pick)
    return out


def phase(pos):
    a = (pos["月"] - pos["太陽"]) % 360
    names = ["新月のころ", "三日月のころ", "上弦の半月のころ", "満月へ向かう月", "満月のころ", "満月を過ぎた月", "下弦の半月のころ", "新月へ向かう細い月"]
    return names[int((a + 22.5) // 45) % 8]


def jp(day):
    return f"{day.year}年{day.month}月{day.day}日（{WEEK[day.weekday()]}）"


def body(day):
    rows, pos = ranking(day)
    prev = {r["sign"]: k for k, r in enumerate(ranking(day - timedelta(days=1))[0], 1)}
    moon = SIGNS[int(pos["月"] // 30)][0]
    midnight = datetime(day.year, day.month, day.day, tzinfo=JST)
    change = moon_sign_change(datetime(day.year, day.month, day.day, 12, tzinfo=JST)) + timedelta(seconds=30)
    nxt = SIGNS[(int(pos["月"] // 30) + 1) % 12][0]
    gap = (change.date() - midnight.date()).days
    when = ("今日" if gap == 0 else "明日" if gap == 1 else f"{change.month}月{change.day}日") + f"の{change.hour}時ごろ"
    top, low = rows[0], rows[-1]
    out = [f'''  <header class="page-hero">
    <h1>今日の12星座ランキング</h1>
    <p class="rank-date"><time datetime="{day}">{jp(day)}</time>の運勢</p>
  </header>

  <section class="card sky">
    <h2>今日の空</h2>
    <p>今日の月は<strong>{moon}</strong>にいます（{phase(pos)}）。{when}に{nxt}へ移ります。</p>
    <p>{"月と相性のよい角度にいる" if top["part"]["月"] > 1.5 else "いくつもの星に支えられた"}<strong>{SIGNS[top["sign"]][0]}</strong>が1位。{SIGNS[low["sign"]][0]}は{"月" if low["part"]["月"] < -1 else "ほかの星"}との角度がきつめなので、ゆっくり過ごしたい日です。</p>
  </section>

  <div id="rankList">''']
    texts, colors = comments(rows, day), lucky_colors(rows, day)
    for k, r in enumerate(rows, 1):
        name, mark, period, slug = SIGNS[r["sign"]]
        main, sub = texts[k - 1]
        diff = prev[r["sign"]] - k
        move = f'<span class="up">↑{diff}</span>' if diff > 0 else f'<span class="down">↓{-diff}</span>' if diff < 0 else "<span>→</span>"
        star = max(1, min(5, round(3 + r["score"] / 3)))
        best, (cname, code) = colors[k - 1]
        out.append(f'''    <article class="card rank-card{f" top{k}" if k <= 3 else ""}">
      <div class="rank-side"><div class="rank-badge">{k}位</div><p class="rank-move">昨日 {prev[r["sign"]]}位 {move}</p></div>
      <div class="rank-body">
        <h2 class="rank-sign"><a href="seiza/{slug}.html">{mark} {name}</a><span class="period">{period}</span></h2>
        <p class="rank-stars" aria-label="5段階で{star}">{"★" * star}{"☆" * (5 - star)}</p>
        <p class="rank-theme">今日のテーマ：{HOUSES[r["house"]][0]}</p>
        <p class="rank-comment">{main}{sub}</p>
        <p class="rank-lucky"><span class="swatch" style="background:{code}"></span>ラッキーカラー：{cname}（{best}の色）</p>
      </div>
    </article>''')
    week = []
    for b in range(1, 8):
        d = day - timedelta(days=b)
        rr, pp = ranking(d)
        week.append(f'<tr><th>{d.month}/{d.day}（{WEEK[d.weekday()]}）</th><td>{SIGNS[int(pp["月"] // 30)][0]}</td><td>{"・".join(SIGNS[x["sign"]][0] for x in rr[:3])}</td></tr>')
    note = ""
    if day < METHOD_START + timedelta(days=7):
        note = f'\n    <p class="dim">{METHOD_START.month}月{METHOD_START.day}日に順位の決め方を変えました。それより前の順位は、いまの決め方で計算し直したものです。</p>'
    plus = [p for p in sorted(top["part"], key=lambda p: -top["part"][p]) if top["part"][p] > 0][:2]
    out.append(f'''  </div>

  <div class="cta-box"><a class="cta" href="./">名前と生年月日で占う →</a></div>

  <section class="card how">
    <h2>順位の決め方</h2>
    <p>このランキングは、その日の正午に月・太陽・水星・金星・火星・木星・土星がどこにいるかを計算し、12星座それぞれとの角度に点をつけて決めています。</p>
    <ul>
      <li>西洋占星術で調和とされる角度（60度・120度）は追い風、緊張とされる角度（90度・180度）は向かい風として数えます。</li>
      <li>毎日大きく動く月をいちばん重く見ています。月は2日半ほどで次の星座へ移るので、順位も日ごとに変わります。</li>
      <li>「今日のテーマ」は、あなたの星座から数えて月が何番目の星座にいるかで決まります。</li>
    </ul>
    <p>今日の1位の{SIGNS[top["sign"]][0]}は、{"と".join(plus)}の点が高くなりました。月との角度は約{round(top["angle"])}度です。</p>
    <p class="dim">点のつけ方は星詠みが独自に決めたものです。科学的な根拠はなく、娯楽としてお楽しみください。</p>
  </section>

  <section class="card how">
    <h2>この1週間の上位</h2>
    <table class="week"><thead><tr><th>日付</th><td>月の星座</td><td>1位・2位・3位</td></tr></thead><tbody>{"".join(week)}</tbody></table>{note}
  </section>

  <section class="card how" id="kaisetsu">
    <h2>12星座の性格解説</h2>
    <nav class="toc">{"".join(f'<a href="seiza/{s[3]}.html">{s[1]} {s[0]}</a>' for s in SIGNS)}</nav>
  </section>''')
    return "\n".join(out)


STYLE = """
.rank-date { text-align:center; font-family:"Shippori Mincho",serif; font-size:16px; color:var(--gold-soft); letter-spacing:.1em; }
.sky h2, .how h2 { font-family:"Shippori Mincho",serif; font-size:17px; color:var(--gold); letter-spacing:.1em; margin-bottom:10px; }
.sky p, .how p, .how li { font-size:14px; line-height:1.95; margin-bottom:8px; }
.how ul { padding-left:1.3em; margin-bottom:8px; }
.how .dim { color:var(--text-dim); font-size:12.5px; }
.rank-card { display:flex; gap:14px; padding:18px; margin-bottom:12px; }
.rank-side { flex:0 0 62px; text-align:center; }
.rank-badge { width:48px; height:48px; margin:0 auto 6px; display:flex; align-items:center; justify-content:center; font-family:"Shippori Mincho",serif; font-size:17px; color:var(--gold); border:1px solid var(--card-border); border-radius:50%; background:rgba(230,198,122,.08); }
.top1 .rank-badge { background:linear-gradient(135deg,#f0d692,var(--gold-soft)); color:#1b1230; }
.top2 .rank-badge, .top3 .rank-badge { background:rgba(230,198,122,.22); }
.rank-move { font-size:11px; line-height:1.5; color:var(--text-dim); }
.rank-move span { display:block; } .rank-move .up { color:#a8d8b0; } .rank-move .down { color:#d8a8b8; }
.rank-body { flex:1; min-width:0; }
.rank-sign { font-family:"Shippori Mincho",serif; font-size:17px; font-weight:500; }
.rank-sign a { color:var(--gold); text-decoration:none; }
.rank-sign .period { font-size:11px; color:var(--text-dim); margin-left:8px; }
.rank-stars { font-size:13px; color:var(--gold); letter-spacing:.1em; margin:3px 0 4px; }
.rank-theme { font-size:12.5px; color:var(--gold-soft); margin-bottom:4px; }
.rank-comment { font-size:14px; line-height:1.9; }
.rank-lucky { font-size:12px; color:var(--text-dim); margin-top:6px; display:flex; align-items:center; gap:6px; }
.swatch { width:12px; height:12px; border-radius:50%; border:1.5px solid rgba(255,255,255,.55); }
.week { width:100%; border-collapse:collapse; font-size:12.5px; line-height:1.7; }
.week th, .week td { text-align:left; font-weight:400; padding:7px 6px 7px 0; border-bottom:1px solid rgba(169,163,194,.2); vertical-align:top; }
.week th { white-space:nowrap; } .week thead { color:var(--text-dim); }
.stale { display:none; text-align:center; font-size:12.5px; color:var(--gold-soft); margin-bottom:14px; }
"""

FOOT = '''  <footer>
    <nav class="footer-links">
      <a href="./">今日の運勢</a><a href="aishou.html">相性占い</a><a href="unmeisu.html">運命数の意味</a><a href="tarot.html">タロットの意味</a><a href="about.html">運営者情報</a><a href="privacy.html">プライバシーポリシー</a>
    </nav>
    <p>※本サービスは娯楽を目的としたものであり、結果や効果を保証するものではありません。</p>
    <p>© 2026 星詠み</p>
  </footer>'''
CRUMB = '  <nav class="crumb"><a href="./">🌙 星詠み</a><span class="sep">›</span><span>今日の12星座ランキング</span></nav>'


def page(day):
    """公開用。<head> の計測・広告タグは今の seiza.html のものをそのまま使う。"""
    old = (ROOT / "seiza.html").read_text(encoding="utf-8")
    head = old[:old.index("<style>")]
    return f'''{head}<style>{STYLE}</style>
</head>
<body>
<canvas id="stars"></canvas>
<main>
{CRUMB}
  <p class="stale" id="stale">今日の分を準備しています。下は{day.month}月{day.day}日の結果です。</p>
<div id="ranking">
{body(day)}
</div>

{FOOT}
</main>
<script src="assets/stars.js"></script>
<script>
(function () {{
  var today = new Date(Date.now() + 9 * 3600 * 1000).toISOString().slice(0, 10);
  if (today === "{day}") return;
  // 日付が変わったら、先に用意してある今日の分へ差し替える
  fetch("data/ranking.json", {{ cache: "no-cache" }}).then(function (r) {{ return r.json(); }}).then(function (d) {{
    document.getElementById("ranking").innerHTML = d.days[today].html;
  }}).catch(function () {{ document.getElementById("stale").style.display = "block"; }});
}})();
</script>
</body>
</html>
'''


def build(day):
    (ROOT / "seiza.html").write_text(page(day), encoding="utf-8")
    days = {}
    for k in range(DAYS_AHEAD):
        d = day + timedelta(days=k)
        days[str(d)] = {"order": [r["sign"] for r in ranking(d)[0]], "html": body(d)}
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data/ranking.json").write_text(
        json.dumps({"built_for": str(day), "days": days}, ensure_ascii=False), encoding="utf-8")
    path = ROOT / "sitemap.xml"
    text, n = re.subn(r"(<loc>https://hoshiyomi365\.com/seiza\.html</loc>)(\s*<lastmod>[^<]*</lastmod>)?",
                      rf"\1\n    <lastmod>{day}</lastmod>", path.read_text(encoding="utf-8"))
    if n != 1:
        raise SystemExit("sitemap.xml に seiza.html の行が見つかりません")
    path.write_text(text, encoding="utf-8")


def preview(first, days):
    css = (ROOT / "assets/site.css").read_text(encoding="utf-8")
    ds = [first + timedelta(days=k) for k in range(days)]
    tabs = "".join(f'<button data-d="{d}">{d.month}/{d.day}の結果</button>' for d in ds)
    parts = "".join(f'<div class="day" id="d{d}">{body(d)}</div>'.replace('id="rankList"', "").replace('id="kaisetsu"', "") for d in ds)
    text = f'''<!DOCTYPE html>
<html lang="ja"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="robots" content="noindex"><title>見本：今日の12星座ランキング</title>
<style>{css}{STYLE}
.pv {{ position:sticky; top:0; z-index:5; background:#0b1026; border-bottom:1px solid var(--card-border); padding:10px 12px; text-align:center; font-size:12px; color:var(--text-dim); }}
.pv button {{ font:inherit; color:var(--gold-soft); background:none; border:1px solid var(--card-border); border-radius:99px; padding:8px 12px; margin:6px 3px 0; }}
.pv button.on {{ background:var(--gold-soft); color:#1b1230; }}
</style></head><body>
<div class="pv">未公開の見本です（日付を切り替えられます）<br>{tabs}</div>
<main>{CRUMB}{parts}{FOOT}</main>
<script>
var bs = [].slice.call(document.querySelectorAll(".pv button"));
function show(b) {{ bs.forEach(function (x) {{ x.className = x === b ? "on" : ""; document.getElementById("d" + x.dataset.d).style.display = x === b ? "" : "none"; }}); scrollTo(0, 0); }}
bs.forEach(function (b) {{ b.onclick = function () {{ show(b); }}; }}); show(bs[0]);
document.querySelectorAll("main a").forEach(function (a) {{ a.addEventListener("click", function (e) {{ e.preventDefault(); }}); }});
</script></body></html>'''
    return text


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", type=date.fromisoformat, default=datetime.now(JST).date())
    ap.add_argument("--days", type=int, default=3)
    ap.add_argument("--preview", type=Path)
    a = ap.parse_args()
    if a.preview:
        a.preview.write_text(preview(a.date, a.days), encoding="utf-8")
        print(f"見本: {a.preview}")
    else:
        build(a.date)
        print(f"{a.date} から {DAYS_AHEAD}日分を書き出しました")
