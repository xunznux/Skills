# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown-it-py>=4,<5", "pillow>=10.4,<14"]
# ///
"""按书目生成可直接打开的多页源码专题，省略 --out 时只校验。"""

import argparse
import json
import math
import re
import sys
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
from render import parse_article, toc

ASSETS = Path(__file__).resolve().parent.parent / "assets"


def read_book(file):
    book = json.loads(file.read_text(encoding="utf-8-sig"))
    if not isinstance(book, dict) or set(book) - {"source_guide"} != {"brand", "groups"}:
        raise ValueError("清单需包含 brand 和 groups，另可选填 source_guide")
    source_guide = book.get("source_guide", False)
    if not isinstance(source_guide, bool):
        raise ValueError("source_guide 必须为 true 或 false")
    brand, groups = book["brand"], book["groups"]
    if not isinstance(brand, str) or not brand.strip() or not isinstance(groups, list):
        raise ValueError("请填写站名并提供分组列表")
    if not source_guide and not groups:
        raise ValueError("单视图专题至少需要一个分组")
    order = ["index", "source"] if source_guide else ["index"]
    sections = {}
    for item in groups:
        if not isinstance(item, dict) or set(item) != {"slug", "chapters"}:
            raise ValueError("每组填写 slug 和 chapters")
        group, chapters = item["slug"], item["chapters"]
        if not isinstance(chapters, list) or not chapters:
            raise ValueError("每组至少收录一章")
        for slug in (group, *chapters):
            if not isinstance(slug, str) or not re.fullmatch("[a-z][a-z0-9-]*", slug):
                raise ValueError(f"无效文件名 {slug!r}，请使用小写字母开头的英文短名")
            if slug in order:
                raise ValueError(f"文件名重复或保留：{slug}")
            order.append(slug)
        sections[group] = chapters

    articles = {}
    root = file.resolve().parent
    routes = set(order)
    for slug in order:
        source = root / f"{slug}.md"
        if not source.is_file() or source.resolve().parent != root:
            raise ValueError(f"原稿缺失或越界：{source.name}")
        try:
            articles[slug] = parse_article(source, routes)
        except ValueError as exc:
            raise ValueError(f"{source.name}，{exc}") from exc
    for slug, page in articles.items():
        for target, anchor, line in page.links:
            if anchor and anchor not in articles[target].ids:
                raise ValueError(f"{slug}.md 第 {line} 行，找不到 {target}.md#{anchor}")
    return escape(brand.strip()), sections, articles


# 页面控件使用线形图标，正文配图仍来自稿件中的 PNG。
ICONS = {
    "book": "M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14",
    "grid": "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
    "list": "M8 6h13M8 12h13M8 18h13M3 6h1M3 12h1M3 18h1",
    "search": "M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 0 1 15 0 M16 16l5 5",
    "sun": "M17 12a5 5 0 1 1-10 0 5 5 0 0 1 10 0 M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5",
    "clock": "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0 M12 7v5l3 2",
    "text": "M5 3h10l4 4v14H5z M14 3v5h5M9 12h6m-6 4h6",
    "focus": "M3 9V4h5m8 0h5v5M3 15v5h5m8 0h5v-5",
    "right": "M5 12h14m-6-6 6 6-6 6",
    "down": "M6 9l6 6 6-6",
    "close": "M6 6l12 12M6 18 18 6",
}


def icon(name):
    return (f'<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24">'
            f'<path d="{ICONS[name]}"/></svg>')


def size(page):
    return len(re.findall(r"[\u3400-\u9fff]|[\w.-]+", page.text, re.ASCII))


def minutes(page):
    return max(1, math.ceil(size(page) / 360))


class Reader:
    def __init__(self, brand, sections, articles):
        self.brand, self.sections, self.pages = brand, sections, articles
        self.order = list(articles)
        self.titles = {key: escape(p.title) for key, p in articles.items()}
        self.parent = {s: g for g, items in sections.items() for s in items}
        self.number = {s: f"{i:02}" for i, s in enumerate(self.parent, 1)}
        # 兼容旧书中名为 source 的分组或章节。
        self.source_guide = "source" in articles and "source" not in self.parent and "source" not in sections
        self.overview = "source" if self.source_guide else "index"
        self.entries = ({"index": "项目图解", "source": "技术视图"} if self.source_guide
                        else {"index": "专题总览"})

    def navigation(self, key, group):
        def link(slug, text):
            current = ' aria-current="page"' if key == slug else ""
            return f'<a href="{slug}.html"{current}>{text}</a>'

        tabs = [link(slug, icon("grid" if slug == "index" else "book") + label)
                for slug, label in self.entries.items()]
        left = "".join(tabs)
        for i, (g, items) in enumerate(self.sections.items(), 1):
            active = ' class="active"' if group == g else ""
            tabs.append(f'<a href="{g}.html"{active}>{icon("book")}{self.titles[g]}</a>')
            state = " open" if group == g or (key == "index" and not self.source_guide) else ""
            left += (f'<details{state}><summary><b>{i:02}</b><span>{self.titles[g]}</span>'
                     f'{icon("down")}</summary><div>{link(g, "分组导读")}')
            for s in items:
                left += link(s, f'<span>{self.number[s]}.</span><span>{self.titles[s]}</span>')
            left += "</div></details>"
        return "".join(tabs), f'<nav aria-label="专题目录">{left}</nav>'

    def directory(self, key, tree):
        overview = key == self.overview
        if not overview and key not in self.sections:
            return ""
        html = ""
        for i, (g, items) in enumerate(self.sections.items(), 1):
            if not overview and key != g:
                continue
            anchor = "part:" + g
            heading = self.titles[g] if overview else "章节目录"
            tree.append((anchor, self.pages[g].title if overview else heading, []))
            if overview:
                heading = (f'<a href="{g}.html"><b>{i:02}</b>{heading}'
                           f'<small>分组导读 {icon("right")}</small></a>')
            html += f'<section class="directory"><h2 id="{anchor}">{heading}</h2><ol>'
            for slug in items:
                intro = self.pages[slug].intro
                desc = escape(intro)
                html += (f'<li><a href="{slug}.html"><span class="ordinal">{self.number[slug]}</span>'
                         f'<span><strong>{self.titles[slug]}</strong><small>{desc}</small></span>'
                         f'{icon("right")}</a></li>')
            html += "</ol></section>"
        return html

    def pager(self, key):
        i = self.order.index(key)
        sides = []
        for step, label in ((-1, "← 上一篇"), (1, "下一篇 →")):
            if 0 <= i + step < len(self.order):
                slug = self.order[i + step]
                rel = "prev" if step == -1 else "next"
                sides.append(f'<a rel="{rel}" href="{slug}.html"><small>{label}</small>{self.titles[slug]}</a>')
        return '<nav class="pager" aria-label="连续阅读">' + "".join(sides) + "</nav>"

    def page(self, key):
        page = self.pages[key]
        title = self.titles[key]
        group = self.parent.get(key, key)
        tabs, left = self.navigation(key, group)
        tree = list(page.tree)
        directory = self.directory(key, tree)
        right = (f'<nav class="outline" aria-label="本页内容">{toc(tree)}</nav>' if tree
                 else '<a href="#top">回到篇首</a>')
        trail = f'<a href="index.html">{icon("book")}{self.titles["index"]}</a>'
        if self.source_guide and key not in self.entries:
            trail += f' / <a href="source.html">{self.entries["source"]}</a>'
        label = self.entries.get(key, "分组导读")
        if key in self.parent:
            trail += f' / <a href="{group}.html">{self.titles[group]}</a>'
            label = f'第 {self.number[key]} 章'
        if key in self.parent or not self.sections or (self.source_guide and key == "index"):
            meta = f'{icon("text")}约 {size(page)} 字'
            duration = minutes(page)
        else:
            items = self.parent if key == self.overview else self.sections[key]
            duration = sum(minutes(self.pages[s]) for s in items)
            count = f'{len(self.sections)} 组 · ' if key == self.overview else ""
            meta = f'{icon("list")}{count}{len(items)} 章'
        info = (f'<div class="meta"><span>{label}</span><span>{meta}</span>'
                f'<span>{icon("clock")}约 {duration} 分钟</span></div>')
        article = page.html.replace("</h1>", "</h1>" + info, 1)
        return f"""<!doctype html>
<html lang="zh-CN" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'; style-src 'self'; img-src data:; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<title>{title} · {self.brand}</title>
<meta name="description" content="{escape(page.intro)}">
<link rel="stylesheet" href="./reader.css">
<script src="./reader.js" defer></script>
</head>
<body id="top">
<a class="skip" href="#ui:main">跳至正文</a>
<header>
  <div class="bar">
    <a href="index.html" class="brand"><span class="mark">{icon("book")}</span><span class="name">{self.brand}</span></a>
    <nav class="tabs" aria-label="分组导航">{tabs}</nav>
    <div class="tools enhanced"><button class="theme" aria-label="切换明暗主题">{icon("sun")}</button>
    <button class="search-open" aria-label="搜索专题">{icon("search")}<span>搜索专题</span><kbd>⌘ K</kbd></button></div>
  </div>
  <div class="mobile">
    <details class="mobile-book"><summary>{icon("list")}专题目录{icon("down")}</summary><div>{left}</div></details>
    <details class="mobile-outline"><summary>本页内容{icon("down")}</summary><div>{right}</div></details>
  </div>
  <div class="progress"></div>
</header>
<div class="layout">
  <aside class="book">{left}</aside>
  <main id="ui:main">
    <nav class="trail" aria-label="当前位置">{trail} / <span>{label}</span></nav>
    <article>{article}{directory}</article>
    {self.pager(key)}
  </main>
  <aside class="local"><strong>{icon("list")}本页内容</strong>{right}<a class="back" href="#top">↑ 回到顶部</a></aside>
</div>
<button class="focus enhanced" aria-pressed="false">{icon("focus")}<span>沉浸阅读</span></button>
<dialog class="search" aria-label="搜索专题">
  <div>{icon("search")}<input type="search" aria-label="搜索标题与正文" placeholder="搜索标题与正文" autocomplete="off">
  <button class="close-search" aria-label="关闭搜索">{icon("close")}</button></div>
  <div class="results"></div>
</dialog>
</body></html>
"""


def build(manifest, dest):
    reader = Reader(*read_book(manifest))
    data = [[s, page.title, page.text] for s, page in reader.pages.items()]
    css = (ASSETS / "reader.css").read_text(encoding="utf-8")
    js = "const pages = " + json.dumps(data, ensure_ascii=False) + ";\n"
    js += (ASSETS / "reader.js").read_text(encoding="utf-8")
    if dest is None:
        print(f"已核对 {len(reader.order)} 页及其图片、章节引用和锚点，未写入文件。")
        return
    if dest.exists() or dest.is_symlink():
        raise ValueError("输出目标已存在，请指定新目录")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as temp:
        folder = Path(temp) / "site"
        folder.mkdir()
        (folder / "reader.css").write_text(css, encoding="utf-8")
        (folder / "reader.js").write_text(js, encoding="utf-8")
        for key in reader.order:
            (folder / f"{key}.html").write_text(reader.page(key), encoding="utf-8")
        folder.rename(dest)
    summary = (f"{len(reader.sections)} 个分组、{len(reader.parent)} 章" if reader.sections
               else "项目图解和技术视图两页")
    print(f"已生成 {summary}。打开 {dest / 'index.html'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="专题清单 book.json")
    parser.add_argument("--out", type=Path, help="尚不存在的输出目录")
    args = parser.parse_args()
    try:
        build(args.manifest, args.out)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
