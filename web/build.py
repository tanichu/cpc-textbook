"""Overlay the new CPC textbook edition on the existing Pages output."""
import json
import re
import shutil
import sys
from hashlib import sha256
from html import escape
from pathlib import Path
from urllib.parse import urlencode

WEB = Path(__file__).resolve().parent
CSS_REVISION = sha256((WEB / "assets/site.css").read_bytes()).hexdigest()[:12]
JS_REVISION = sha256((WEB / "assets/site.js").read_bytes()).hexdigest()[:12]
OUT = Path(sys.argv[1]).resolve()
ORIGIN = "https://tanichu.github.io/cpc-textbook/"
ISSUES = "https://github.com/tanichu/cpc-textbook/issues/new"
AUTHOR = "谷口忠大（たにちゅー）とAIエージェントチームの仲間たち"
AUTHOR_EN = "Tadahiro Taniguchi and Members of Tanichu's AI Agent Team"
EDITION = "2026年12月ドラフト版"
STAGES = {"draft": "草稿", "in-review": "レビュー中", "revising": "改訂中", "reviewed": "レビュー済み"}
MANGA = {
    "01": "どうして「みかん」が通じるの？ 個人の感覚経験と社会のことばが互いに影響する仕組み。",
    "02": "赤いランプがついた。箱の中は何？ ベイズ推論、変分推論、MCMCを果物の例で学ぶ。",
    "03": "二人の手がかりから、どの名前を選ぶ？ CPCの生成モデルと、尤度を掛け合わせる集合推論。",
}


def history(id_, data):
    entries = list(reversed(data[id_]))
    if any(not re.fullmatch(r"\d{4}-\d{2}-\d{2}", entry["date"]) for entry in entries):
        raise ValueError(f"Invalid history date in chapter {id_}")
    return sorted(entries, key=lambda entry: entry["date"], reverse=True)


def progress(entries):
    status = next((STAGES[e["stage"]] for e in entries if e.get("stage") in STAGES), "評価待ち")
    date = next((e["date"] for e in entries if e.get("contentChanged") is True), "—")
    return status, date


def document(title, description, route, content, prefix="", feedback_route="chapters/01.html#feedback"):
    return f"""<!doctype html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description, quote=True)}">
<link rel="canonical" href="{ORIGIN}{route}">
<link rel="stylesheet" href="{prefix}assets/cpc/site.css?v={CSS_REVISION}">
<script defer src="{prefix}assets/cpc/site.js?v={JS_REVISION}"></script>
<script defer src="{prefix}assets/cpc/reading.js"></script>
</head><body>
<header class="site-header"><div class="shell">
  <a class="brand" href="{prefix or './'}">CPC Textbook</a>
  <nav aria-label="サイト案内"><a href="{prefix}index.html#chapters">章一覧</a>
    <a href="{prefix}{feedback_route}">フィードバック</a>
    <a href="{prefix}index.html#videos">関連動画</a></nav>
</div></header>
{content}
<footer class="page-footer shell">
  <img src="{prefix}assets/cpc/symbol-emergence.png" alt="Symbol Emergence" loading="lazy">
  <p>{AUTHOR}</p>
  <p>公開ドラフトです。引用・転載はお控えください。 · <a href="{prefix}legacy.html">旧版サイト</a></p>
</footer>
</body></html>
"""


def video_card(video):
    id_ = video["id"]
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", id_):
        raise ValueError(f"Invalid YouTube ID: {id_}")
    return f"""<a class="video-card" href="https://www.youtube.com/watch?v={id_}">
<img src="https://i.ytimg.com/vi/{id_}/mqdefault.jpg" alt="" width="320" height="180" loading="lazy" referrerpolicy="no-referrer">
<span class="video-title">{escape(video["title"])}</span>
<span class="video-source">{escape(video.get("source", "TANICHU NEVER KNOWS"))} · YouTube</span></a>"""


def videos():
    data = json.loads((WEB / "videos.json").read_text(encoding="utf-8"))
    keynote = data["keynote"]
    featured = "\n".join(video_card(v) for v in data["selected"])
    crosstalk = "\n".join(video_card(v) for v in data["cross"])
    return f"""<section id="videos" class="section-block">
<h2>谷口忠大の講演・解説</h2>
<aside class="keynote"><strong>{escape(keynote["title"])}</strong>
<a href="{escape(keynote["url"], quote=True)}">IWAI 2026 基調講演サイトを開く ↗</a></aside>
<div class="video-grid">{featured}</div>
</section>
<section class="section-block" id="crosstalk">
<h2>記号創発クロストーク</h2>
<p class="playlist-link"><a href="https://www.youtube.com/playlist?list={data['playlist']}">YouTubeで公式プレイリストを見る ↗</a></p>
<div class="video-grid">{crosstalk}</div>
</section>"""


def manga_action(id_):
    chapter = int(id_)
    return f"""<span class="manga-action" data-manga-dialog="chapter-{id_}-manga-dialog">
<a class="button manga-button" href="pdf/ch{id_}-manga.pdf"
aria-label="第{chapter}章の学習マンガを読む">
<svg aria-hidden="true" focusable="false" viewBox="0 0 24 24" width="18" height="18"
fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
<path d="M12 6.5c-3-2-6-2.5-9-1v13c3-1.5 6-1 9 1 3-2 6-2.5 9-1v-13c-3-1.5-6-1-9 1Zm0 0v13M6 9l3 .5M6 12l3 .5m6-3 3-.5m-3 3.5 3-.5"/>
</svg>マンガ</a>
<span class="manga-preview" hidden><img data-src="assets/cpc/ch{id_}-manga.webp"
alt="" width="1191" height="1684"></span>
</span>"""


def manga_dialog(id_):
    chapter = int(id_)
    return f"""<dialog class="manga-dialog" id="chapter-{id_}-manga-dialog" aria-labelledby="chapter-{id_}-manga-title">
<div class="manga-toolbar">
<h2 id="chapter-{id_}-manga-title">第{chapter}章の学習マンガ</h2>
<span class="actions"><a class="button" href="pdf/ch{id_}-manga.pdf" target="_blank" rel="noopener">PDFを開く</a>
<form method="dialog"><button class="button" type="submit" autofocus>閉じる</button></form></span>
</div>
<img class="manga-page" data-src="assets/cpc/ch{id_}-manga.webp" width="1191" height="1684"
alt="{escape(MANGA[id_], quote=True)} 本文を選択できるPDFもあります。">
</dialog>"""


def home(groups, history_data):
    released_count = sum("release" in item for group in groups for item in group["chapters"])
    availability = (
        f"全{released_count}章をHTMLと章別PDFでお読みいただけます。"
        if released_count == sum(len(group["chapters"]) for group in groups)
        else f"公開中の{released_count}章をHTMLと章別PDFでお読みいただけます。"
    )
    slides = "\n".join(
        f'<img src="figures/{name}" alt="{description}" width="2172" height="724" '
        f'{"fetchpriority=high" if index == 0 else "loading=lazy"}>'
        for index, (name, description) in enumerate([
            ("banner.jpg", "朝の川辺に集う人々とロボット"),
            ("banner2.jpg", "昼の大学正門前に集う人々とロボット"),
            ("banner3.jpg", "夜の大学正門前で灯りを囲む人々とロボット"),
            ("banner4.jpg", "明るい部屋でのワークショップ")
        ])
    )
    parts = []
    for group in groups:
        rows = []
        for item in group["chapters"]:
            id_ = item["id"]
            name = escape(item["title"])
            chapter_no = int(id_)
            stage, updated = progress(history(id_, history_data))
            if "release" in item:
                action = (f'<a class="button primary" href="chapters/{id_}.html" aria-label="第{chapter_no}章をHTMLで読む">HTML</a>'
                          f'<a class="button" href="pdf/ch{id_}.pdf" aria-label="第{chapter_no}章をPDFで読む">PDF</a>')
                if id_ in MANGA:
                    action += manga_action(id_)
            else:
                action = '<span class="pending">公開準備中</span>'
            rows.append(f"""<li class="row" id="ch{id_}"><span class="chapter-number">第{chapter_no}章</span>
<strong class="chapter-title">{name}</strong><span class="metadata"><span>完成度 <strong>{stage}</strong></span><span>最終更新日 <strong>{updated}</strong></span></span>
<span class="actions">{action}</span></li>""")
        parts.append(f'<h3 class="part-title">{escape(group["title"])}</h3><ol class="chapters">{"".join(rows)}</ol>')
    content = f"""<main class="shell">
<section class="hero" aria-labelledby="title"><div class="rule"></div>
<h1 id="title" lang="en">Collective <span class="accent">Predictive</span> Coding</h1>
<div class="hero-details"><div><p class="jp-title">集合的予測符号化</p>
<p class="subtitle">記号創発システムの数理チュートリアル</p></div>
<div><p>PDFを原本とし、章ごとに公開しています。{availability}</p>
<div class="actions"><a class="button primary" href="chapters/01.html">第1章を読む</a>
<a class="button" href="#chapters">章一覧</a></div></div></div>
<div class="banner" id="header-slides">{slides}</div>
<div class="banner-control"><button class="button" type="button" id="banner-toggle" aria-controls="header-slides" hidden>画像の切り替えを停止</button></div>
<div class="byline"><div><p class="jp-author">谷口忠大（たにちゅー）と<br>AIエージェントチームの仲間たち</p>
<p class="en-author" lang="en">{AUTHOR_EN}</p></div>
<img src="assets/cpc/author-team.png" alt="研究室で作業する谷口とAIエージェントチームのイラスト" width="2172" height="500"></div>
</section>
<section id="chapters" class="section-block"><h2>章一覧</h2>
<div class="resume" id="resume-reading" hidden><p></p><a class="button primary" href="chapters/01.html">続きから読む</a></div>
{"".join(parts)}</section>{videos()}</main>{"".join(manga_dialog(id_) for id_ in MANGA)}"""
    return document("CPC Textbook｜集合的予測符号化", "章ごとに読む集合的予測符号化の数理チュートリアル。", "", content)


def chapter_page(chapter, part, entries):
    id_ = chapter["id"]
    chapter_name = f"第{int(id_)}章"
    title = chapter["title"]
    release = chapter["release"]
    start, end = release["pdf_pages"]
    frag = (WEB / f"chapters/{id_}-body.html").read_text(encoding="utf-8")
    headings = re.findall(r'<h2 id="([^"]+)">(.+?)</h2>', frag, re.S)
    toc = "".join(f'<li><a href="#{escape(id_, quote=True)}">{label}</a></li>' for id_, label in headings)
    stage, updated = progress(entries)
    log = "".join(
        f'<li><time datetime="{item["date"]}">{item["date"]}</time>　'
        f'{escape(item["author"])}　{escape(item["summary"])}</li>'
        for item in entries
    )
    feedback = ISSUES + "?" + urlencode({
        "title": f"[{chapter_name}] ",
        "body": f"対象：{chapter_name}「{title}」\n原本の版：{EDITION}\n節・図・式番号またはPDFページ：\n\n指摘・質問：\n"
    })
    content = f"""<main class="reader shell">
<p class="status"><a href="../index.html#ch{id_}">章一覧</a> / {escape(part)} / {chapter_name}</p>
<h1>{escape(title)}</h1>
<p lang="en">{escape(release["title_en"])}</p>
<div class="edition"><p>原本の版：{EDITION}（原本PDFの{start}～{end}ページ）</p>
<p class="metadata">完成度：{stage}　／　原本の最終更新日：{updated}</p>
<div class="actions"><a class="button primary" href="../pdf/ch{id_}.pdf">章別PDFを読む</a>
<a class="button" href="#feedback">フィードバック</a><a class="button" href="#history">変更履歴</a></div></div>
<details class="toc" open><summary>この章の目次</summary><ol>{toc}</ol></details>
<article aria-label="{chapter_name} 本文">{frag}</article>
<aside class="reading-tools" aria-label="読書のしおり">
<span id="save-reading-status" role="status"></span><button type="button" class="button primary" id="save-reading-position">ここまで読んだ</button></aside>
<section class="section-block" id="feedback"><h2>この章へのフィードバック</h2>
<div class="feedback-box"><p>誤記・数式・説明についての指摘や質問を受け付けています。本文の一節を選んだ場合は、その箇所を投稿の下書きに添えられます。</p>
<p id="selection-status" class="status" aria-live="polite"></p>
<a class="button primary" id="send-feedback" href="{escape(feedback, quote=True)}">GitHubで指摘・質問を送る</a>
<p class="status">GitHubへのログインが必要です。投稿は公開されます。</p></div></section>
<section class="section-block" id="history"><h2>変更履歴</h2>
{f"<ul>{log}</ul>" if log else "<p>変更履歴はまだありません。</p>"}</section>
</main>"""
    return document(f"{chapter_name} {title}｜CPC Textbook", f"集合的予測符号化 {chapter_name}の公開ドラフト。",
                    f"chapters/{id_}.html", content, "../", f"chapters/{id_}.html#feedback")


def main():
    groups = json.loads((WEB / "catalog.json").read_text(encoding="utf-8"))
    history_data = json.loads((WEB.parent / "chapter-history.json").read_text(encoding="utf-8"))
    chapters = [c for g in groups for c in g["chapters"]]
    if [ch["id"] for ch in chapters] != [f"{n:02}" for n in range(1, 22)]:
        raise ValueError("Expected the full 21-chapter catalog")
    old = OUT / "index.html"
    if old.is_file() and "assets/cpc/site.css" not in old.read_text(encoding="utf-8"):
        shutil.copy2(old, OUT / "legacy.html")
    for destination in ("chapters", "pdf", "assets/cpc", "figures"):
        (OUT / destination).mkdir(parents=True, exist_ok=True)
    for src in (WEB / "assets").iterdir():
        shutil.copy2(src, OUT / "assets/cpc" / src.name)
    for name in ("banner.jpg", "banner2.jpg", "banner3.jpg", "banner4.jpg"):
        shutil.copy2(WEB.parent / "figures" / name, OUT / "figures" / name)
    for id_ in MANGA:
        manga_file = f"ch{id_}-manga.pdf"
        shutil.copy2(WEB / "pdf" / manga_file, OUT / "pdf" / manga_file)
    for group in groups:
        part = group["title"].split(" ", 1)[0]
        for chapter in group["chapters"]:
            if "release" not in chapter:
                continue
            id_ = chapter["id"]
            pdf = f"ch{id_}.pdf"
            shutil.copy2(WEB / "pdf" / pdf, OUT / "pdf" / pdf)
            page = chapter_page(chapter, part, history(id_, history_data))
            (OUT / f"chapters/{id_}.html").write_text(page, encoding="utf-8")
    old.write_text(home(groups, history_data), encoding="utf-8")


if __name__ == "__main__":
    main()
