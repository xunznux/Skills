# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown-it-py>=4,<5", "pillow>=10.4,<14"]
# ///
"""检查独立 Markdown 稿件。指定 --out 时生成无脚本的单文件 HTML，不覆盖已有文件。

支持 CommonMark、管道表格、相对路径静态 PNG、页内锚点和 HTTP(S) 资料链接。
首行标题后接导语，不接收前置元数据或原生 HTML。只检查已解析的结构与图片，
不判断事实、图意、链接可达性或内容能否公开。图片按原始字节嵌入，含其元数据。
"""

import argparse
import re
from base64 import b64encode
from html import escape
from io import BytesIO
from pathlib import Path
from typing import NamedTuple
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt
from PIL import Image


STYLE = """
:root{color-scheme:light dark;--paper:#fdfcf8;--ink:#252e3a;--accent:#02645d;
 --muted:#586773;--rule:#d9dfdc;--tint:#eef2ef}
@media(prefers-color-scheme:dark){
 :root{--paper:#141c21;--ink:#e2e9ef;--accent:#79d6c5;--muted:#adc0cc;--rule:#38454e;--tint:#202d34}}
*{box-sizing:border-box}
body{margin:0 auto;padding:clamp(24px,5vw,72px) 5% 12vh;max-width:1260px;
 background:var(--paper);color:var(--ink);overflow-wrap:anywhere;
 font:18px/1.9 system-ui,"PingFang SC","Microsoft YaHei",sans-serif}
main{display:grid;grid-template-columns: minmax(180px,1fr) minmax(0,740px);
 gap:clamp(40px,6vw,88px);align-items:start}
article{min-width:0}
article:only-child{grid-column:1/-1;max-width:740px;width:100%;margin:auto}
h1,h2,h3,h4{line-height:1.44;margin:2em 0 .7em;text-wrap:pretty;scroll-margin-top:1.2rem}
h1{font-size:clamp(1.75em,4vw,2.36em);margin:0 0 .8em}
h1+p{font-size:1.07em;padding-bottom:1.5em;border-bottom:1px solid var(--rule)}
h2{font-size:1.48em}h3{font-size:1.23em}h4{font-size:1.06em;color:var(--accent)}
p{margin:1em 0}ul,ol{padding-left:1.55em}li+li{margin-top:.32em}
a,summary{color:var(--accent);text-underline-offset:.2em}
:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
blockquote{margin:1.6em 0;border-left:3px solid var(--accent);padding:0 1em;color:var(--muted)}
hr{border:0;border-top:1px solid var(--rule);margin:2em 0}
aside{position:sticky;top:2em;max-height:calc(100vh - 4em);overflow:auto;padding:6px;
 font-size:.86em;line-height:1.65}
nav ol{list-style:none;margin:.6em 0;padding:0}nav ol ol{padding-left:1em;border-left:1px solid var(--rule)}
nav a{display:block;text-decoration:none;color:var(--muted);padding:.25em 0}
nav a:hover{text-decoration:underline;color:var(--accent)}
details{display:none}summary{cursor:pointer}
img{display:block;max-width:100%;height:auto;margin:1.75em auto;border-radius:6px}
code{font:.88em/1.7 ui-monospace,Consolas,monospace;background:var(--tint);padding:.13em .3em;border-radius:4px}
pre,.scroll{max-width:100%;overflow-x:auto;margin:1.5em 0}
pre{padding:1em;background:var(--tint);border-radius:8px;line-height:1.55;tab-size:4}
pre code{padding:0;white-space:pre}
table{border-collapse:collapse;width:100%;font-size:.9em;line-height:1.6}
th,td{min-width:7em;padding:.65em .85em;text-align:left;vertical-align:top;border-bottom:1px solid var(--rule)}
th{background:var(--tint)}
@media(max-width:900px){
 body{font-size:17px;max-width:812px}main{display:block}aside{display:none}
 details{display:block;margin-bottom:1.4em;font-size:.92em}}
@media print{body{max-width:none;padding:0;font-size:12pt}main{display:block}aside,details{display:none}
 pre code{white-space:pre-wrap}pre,.scroll{overflow:visible}th,td{min-width:0}img{break-inside:avoid}}
"""


def png_uri(root, src):
    url = urlsplit(src)
    path = Path(unquote(url.path, errors="strict"))
    if (url.scheme or url.netloc or url.query or url.fragment or path.is_absolute()
            or ".." in path.parts or path.suffix.lower() != ".png"):
        raise ValueError("图片须为稿件目录内的相对路径 PNG")
    file = (root / path).resolve()
    if not file.is_relative_to(root) or not file.is_file():
        raise ValueError("图片越界或不存在")
    data = file.read_bytes()
    with Image.open(BytesIO(data), formats=["PNG"]) as image:
        image.verify()
    with Image.open(BytesIO(data), formats=["PNG"]) as image:
        if image.is_animated or image.convert("RGBA").getchannel("A").getextrema()[0] < 255:
            raise ValueError("图片必须是完全不透明的静态 PNG")
    return "data:image/png;base64," + b64encode(data).decode("ascii")


def toc(nodes):
    links = "".join(f'<li><a href="#{key}">{escape(text)}</a>{toc(children)}</li>'
                    for key, text, children in nodes)
    return f"<ol>{links}</ol>" if links else ""


def plain(token):
    return "".join(t.content for t in token.children or [] if t.type in ("text", "code_inline")).strip()


class ArticleMarkdown(MarkdownIt):
    def validateLink(self, url):
        # 将被解析器默认为普通文字的危险协议也报给作者。
        if not super().validateLink(url):
            raise ValueError("链接或图片使用了不安全的协议")
        return True


class Article(NamedTuple):
    title: str
    intro: str
    tree: list
    ids: set
    html: str
    text: str
    links: list


def parse_article(source, routes=None):
    """共用 Markdown 和图片检查。只有专题构建器能传入有效的跨页路径。"""
    md = ArticleMarkdown("commonmark").enable("table")
    tokens = md.parse(source.read_text(encoding="utf-8-sig"))
    if (len(tokens) < 6 or tokens[0].tag != "h1" or tokens[3].type != "paragraph_open"
            or not plain(tokens[4])):
        raise ValueError("请从一个 # 标题和一段文字导语开始")
    title, intro = plain(tokens[1]), plain(tokens[4])
    tree, ids, targets = [], {"top"}, set()
    links = []
    parents = [tree]
    for i, token in enumerate(tokens):
        line = token.map[0] + 1 if token.map else 0
        if token.type == "heading_open":
            level = int(token.tag[1])
            text = plain(tokens[i + 1])
            if (token.level or token.markup != "#" * level or level > 4 or not text
                    or (level == 1 and i) or level > len(parents) + 1):
                raise ValueError(f"第 {line} 行需用非空的顶层标题，从 # 到 #### 逐级展开")
            stem = re.sub(r"\s+", "-", re.sub(r"[^\w\s-]", "", text.lower())) or "section"
            key, n = stem, 1
            while key in ids:
                key, n = f"{stem}-{n}", n + 1
            token.attrSet("id", key)
            ids.add(key)
            if level > 1:
                del parents[level - 1:]
                children = []
                parents[-1].append((key, text, children))
                parents.append(children)
        elif token.type == "fence":
            if not re.fullmatch(r"[\w.+#-]+", token.info.strip()):
                raise ValueError(f"第 {line} 行围栏须标一个语言名，纯文本用 text")
            # CommonMark 会在父块或文末自动补齐缺失的结束围栏。
            lines = token.content.count("\n") + (bool(token.content) and not token.content.endswith("\n"))
            if token.map[1] - token.map[0] != lines + 2:
                raise ValueError(f"第 {line} 行的代码围栏未闭合")
        elif token.type in ("code_block", "html_block"):
            raise ValueError(f"第 {line} 行不支持缩进代码块或原生 HTML，请用带语言的围栏")
        for child in token.children or []:
            if child.type == "html_inline":
                raise ValueError(f"第 {line} 行附近不支持原生 HTML")
            if child.type == "link_open":
                href = child.attrGet("href")
                url = urlsplit(href)
                if href.startswith("#"):
                    targets.add(unquote(href[1:]))
                elif (routes is not None and not url.scheme and not url.netloc and not url.query
                      and re.fullmatch(r"(?:\./)?[a-z][a-z0-9-]*\.md", url.path)):
                    slug = url.path.removeprefix("./")[:-3]
                    if slug not in routes:
                        raise ValueError(f"第 {line} 行附近的目标未列入专题：{slug}.md")
                    links.append((slug, unquote(url.fragment), line))
                    child.attrSet("href", slug + ".html" + ("#" + url.fragment if url.fragment else ""))
                elif url.scheme not in ("http", "https") or not url.hostname or url.username is not None:
                    extra = "、清单内的同级 .md" if routes is not None else ""
                    raise ValueError(f"第 {line} 行附近的链接限页内锚点{extra}或 HTTP(S) 资料")
            if child.type == "image":
                if not plain(child) or any(t.type in ("html_inline", "image") for t in child.children):
                    raise ValueError(f"第 {line} 行附近的图片需要文字替代说明")
                try:
                    child.attrSet("src", png_uri(source.resolve().parent, child.attrGet("src")))
                except (OSError, ValueError, RuntimeError, SyntaxError, Image.DecompressionBombError) as exc:
                    raise ValueError(f"第 {line} 行附近的 PNG 不可用，{exc}") from exc
    if targets - ids:
        raise ValueError("找不到页内锚点 " + "、".join(sorted(targets - ids)))
    article = md.renderer.render(tokens, md.options, {})
    article = article.replace("<table>", '<div class="scroll" tabindex="0"><table>').replace("</table>", "</table></div>")
    article = article.replace("<pre>", '<pre tabindex="0">')
    text = " ".join(t.content if t.type == "fence" else plain(t)
                    for t in tokens if t.type in ("inline", "fence"))
    return Article(title, intro, tree, ids, article, text, links)


def render(source):
    page = parse_article(source)
    title, intro, tree, article = page.title, page.intro, page.tree, page.html
    nav = f'<nav aria-label="本篇目录">{toc(tree)}</nav>'
    sidebar = f'<aside><strong>本篇目录</strong>{nav}<a href="#top">↑ 回到篇首</a></aside>'
    mobile = f'<details><summary>本篇目录</summary>{nav}</details>'
    return f"""<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<title>{escape(title)}</title>
<meta name="description" content="{escape(intro)}">
<style>{STYLE}</style></head>
<body id="top"><main>{sidebar + mobile if tree else ""}
<article>{article}</article></main></body></html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="UTF-8 Markdown 稿件")
    parser.add_argument("--out", type=Path, help="新建 .html 单页，省略则只检查")
    args = parser.parse_args()
    try:
        page = render(args.source)
        if args.out:
            if args.out.suffix.lower() != ".html":
                raise ValueError("输出扩展名须为 .html")
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with args.out.open("x", encoding="utf-8") as dest:
                dest.write(page)
            print(f"已生成 {args.out}")
        else:
            print("稿件结构与图片文件检查通过，未写入 HTML。")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
