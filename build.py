"""把 docs/post/ 的文章生成为纯静态站点（每篇一个真实 URL + 服务端渲染公式）。

**为什么不再用 docsify**：docsify 是 hash 路由 + 浏览器端渲染，实测首页 HTML 只有
`<div id="app"></div>`，`site:` 查询一条都搜不到。搜索引擎（尤其百度）拿到的是一张空页，
28 篇文章等于 0 个页面。静态生成后每篇文章是独立 HTML，正文与公式都在源码里。

**公式为什么自己写管线**：markdown_katex 只认 ```` ```math ```` 块语法，文章里是 621 个
`$...$` 与 127 个 `$$...$$`；前端 KaTeX 又会在「$5 到 $10」这类货币文本上误判。
这里在构建时提取公式、一次调用 Node 的 katex 批量渲染、再回填，既能被搜索引擎读到，
也不会误伤货币。

用法：
    python3 build.py           # 全量生成
    python3 build.py --check   # 只校验（不写文件）
"""

from __future__ import annotations

import argparse
import json
import posixpath
import re
import shutil
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path
from urllib.parse import quote

import markdown
from jinja2 import Template

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"
POSTS = DOCS / "post"
SITE = "https://carboncmdr.github.io/blog"       # 站点根（改域名时只改这一行）
SITE_PATH = "/blog"                           # 部署子路径，首页旧链接跳转用
CATEGORY_ORDER = ["复利与交易", "Statistics", "模式识别与机器学习"]  # 首页分类排序，未列的按名称排后面
SITE_TITLE = "碳基長官の藏经阁"
SITE_DESC = "碳基長官の藏经阁：量化交易、统计检验、机器学习与工程实践的技术笔记。"
AUTHOR = "碳基長官"
KATEX_BIN = ROOT / "tmp" / "node" / "node_modules" / ".bin" / "katex"
MATH_RENDERER = ROOT / "scripts" / "render_math.js"

DATE_RE = re.compile(r"^创建于\s*(\d{4}-\d{2}-\d{2})")
KEYWORD_RE = re.compile(r"^关键词[:：]\s*(.+?)[.。]?\s*$")
TITLE_MARK = re.compile(r"<!-- title: (.*?) -->")
SOURCE_MARK = re.compile(r"<!-- source: [^>]* -->")
ORDER_MARK = re.compile(r"<!-- order: (\d+) -->")
SHORT_MARK = re.compile(r"<!-- short:\s*([a-z0-9-]+)\s*-->")
BLOCK_MATH = re.compile(r"(?<!\\)\$\$(.+?)\$\$", re.S)
INLINE_MATH = re.compile(r"(?<!\\)\$(?!\$)([^$\n]{1,200}?)(?<!\\)\$(?!\$)")
CJK = re.compile(r"[\u4e00-\u9fff]")
FENCE = re.compile(r"^\s*(```|~~~)")

SITE_TAGLINE = "量化交易 · 统计检验 · 机器学习"

# 站点图标：深色圆角底 + 亮色六边形（碳环）+ 中心圆点。纯 SVG，16px 下轮廓仍清晰。
FAVICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<rect width="64" height="64" rx="14" fill="#0d1117"/>
<path d="M32 10 L51 21 L51 43 L32 54 L13 43 L13 21 Z" fill="none" stroke="#58a6ff" stroke-width="4" stroke-linejoin="round"/>
<circle cx="32" cy="32" r="5.5" fill="#58a6ff"/>
</svg>
"""


CSS = """
:root{
  --bg:#0d1117;--surface:#161b22;--surface2:#1c2128;--border:#30363d;
  --text:#e6edf3;--muted:#9198a1;--accent:#58a6ff;--accent-soft:rgba(88,166,255,.12);
  --radius:10px;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--text);
  font:16.5px/1.85 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Noto Sans SC","Microsoft YaHei",sans-serif;
  -webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
.wrap{max-width:740px;margin:0 auto;padding:0 24px}

/* ── header / footer ── */
.site-header{border-bottom:1px solid var(--border);background:linear-gradient(180deg,rgba(22,27,34,.85),transparent)}
.site-header .wrap{display:flex;align-items:baseline;gap:14px;padding:20px 24px}
.brand{color:var(--text);text-decoration:none;font-weight:700;font-size:19px;letter-spacing:.01em}
.brand:hover{color:var(--accent)}
.tagline{color:var(--muted);font-size:13px;margin:0;line-height:1.6}
.site-footer{margin-top:72px;border-top:1px solid var(--border);padding:24px 0 48px;color:var(--muted);font-size:13px;line-height:1.9}
.site-footer p{margin:0}
.site-footer a{color:var(--muted);text-decoration:none}
.site-footer a:hover{color:var(--accent)}

/* ── 首页 ── */
.intro{padding:48px 0 8px}
.intro p{margin:0;font-size:16px;line-height:1.7;color:var(--text)}
.intro .count-line{color:var(--muted);font-size:13.5px;margin-top:8px}
.cat{display:flex;align-items:center;gap:10px;margin:44px 0 16px}
.cat h2{font-size:15px;margin:0;font-weight:600;letter-spacing:.01em}
.cat .count{font-size:12px;color:var(--muted);background:var(--surface);border:1px solid var(--border);padding:1px 9px;border-radius:999px}
.post-list{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:12px}
.post-item a{display:block;padding:17px 20px;border:1px solid var(--border);border-radius:var(--radius);
  background:var(--surface);text-decoration:none;transition:border-color .18s,background .18s,transform .18s}
.post-item a:hover{border-color:var(--accent);background:var(--surface2);transform:translateY(-1px)}
.post-item h3{margin:0 0 7px;font-size:16.5px;font-weight:600;color:var(--text);line-height:1.55}
.post-item a:hover h3{color:var(--accent)}
.post-item .excerpt{margin:0 0 10px;color:var(--muted);font-size:14px;line-height:1.75}
.post-item time{font-size:12.5px;color:var(--muted);font-variant-numeric:tabular-nums}

/* ── 文章页 ── */
article{padding:48px 0 0}
.article-meta{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin-bottom:16px;font-size:13px;color:var(--muted)}
.article-meta time,.article-meta .read{font-variant-numeric:tabular-nums}
.article-meta .dot{opacity:.5}
.chip{background:var(--accent-soft);color:var(--accent);padding:2px 11px;border-radius:999px;font-size:12.5px;text-decoration:none}
.article-title{font-size:31px;line-height:1.4;margin:0 0 22px;letter-spacing:-.01em;font-weight:700}
.content{font-size:17px;line-height:1.92;color:#d8dee6}
.content p{margin:1.15em 0}
.content h2{font-size:22px;margin:2.2em 0 .75em;padding-bottom:.42em;border-bottom:1px solid var(--border);font-weight:650;color:var(--text)}
.content h3{font-size:18px;margin:1.8em 0 .55em;font-weight:650;color:var(--text)}
.content h4{font-size:16px;margin:1.6em 0 .5em;font-weight:600}
.content a{color:var(--accent);text-decoration:none;border-bottom:1px solid rgba(88,166,255,.35)}
.content a:hover{border-bottom-color:var(--accent)}
.content strong{color:#fff;font-weight:650}
.content code{background:var(--surface2);border:1px solid var(--border);padding:.12em .42em;border-radius:5px;
  font-size:.86em;font-family:ui-monospace,SFMono-Regular,"SF Mono",Menlo,monospace}
.content pre{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);padding:16px 18px;overflow-x:auto;margin:1.4em 0}
.content pre code{background:none;border:none;padding:0;font-size:13.5px;line-height:1.75}
.content blockquote{margin:1.4em 0;padding:10px 18px;border-left:3px solid var(--accent);
  background:var(--accent-soft);border-radius:0 8px 8px 0;color:var(--muted)}
.content blockquote p{margin:.4em 0}
.content img{max-width:100%;height:auto;border-radius:8px;border:1px solid var(--border);display:block;margin:1.6em auto}
.content table{border-collapse:collapse;width:100%;margin:1.6em 0;font-size:15px;display:block;overflow-x:auto;border-radius:var(--radius)}
.content th,.content td{border:1px solid var(--border);padding:9px 13px;text-align:left;vertical-align:top}
.content th{background:var(--surface);font-weight:600}
.content tr:nth-child(even) td{background:rgba(255,255,255,.016)}
.content ul,.content ol{padding-left:1.5em}
.content li{margin:.45em 0}
.content hr{border:0;border-top:1px solid var(--border);margin:2.6em 0}
.katex-display{overflow-x:auto;overflow-y:hidden;padding:6px 0}

/* ── 上下篇 ── */
.pager{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:56px 0 0}
.pager a{display:block;padding:15px 18px;border:1px solid var(--border);border-radius:var(--radius);
  background:var(--surface);text-decoration:none;color:var(--text);font-size:14.5px;line-height:1.6;transition:.18s}
.pager a:hover{border-color:var(--accent);color:var(--accent)}
.pager .label{display:block;font-size:12px;color:var(--muted);margin-bottom:5px}
.pager .next{text-align:right}

@media(max-width:640px){
  .wrap{padding:0 18px}
  .site-header .wrap{flex-direction:column;gap:4px;padding:16px 18px}
  .intro{padding:36px 0 12px}
  .intro h1{font-size:25px}
  .article-title{font-size:25px}
  .content{font-size:16px;line-height:1.85}
  .pager{grid-template-columns:1fr}
}
"""

PAGE_TMPL = Template("""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{ title }}</title>
<meta name="description" content="{{ desc }}">
<meta name="author" content="{{ author }}">
<link rel="canonical" href="{{ canonical }}">
<meta property="og:type" content="{{ og_type }}">
<meta property="og:title" content="{{ title }}">
<meta property="og:description" content="{{ desc }}">
<meta property="og:url" content="{{ canonical }}">
<meta property="og:site_name" content="{{ site_title }}">
<meta name="twitter:card" content="summary">
<link rel="icon" href="{{ root }}favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{{ root }}assets/katex.css">
<link rel="stylesheet" href="{{ root }}assets/site.css">
{% if jsonld %}<script type="application/ld+json">{{ jsonld | safe }}</script>{% endif %}
</head>
<body>
<header class="site-header"><div class="wrap">
  <a class="brand" href="{{ root }}">{{ site_title }}</a>
  <p class="tagline">{{ site_tagline }}</p>
</div></header>
<main class="wrap">
{{ body | safe }}
</main>
<footer class="site-footer"><div class="wrap">
  <p>{{ author }} · 版权归作者所有</p>
  <p><a href="{{ root }}">首页</a> · <a href="{{ root }}sitemap.xml">站点地图</a> · <a href="{{ root }}feed.xml">RSS</a></p>
</div></footer>
</body>
</html>
""")


class Post:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.rel_md = path.relative_to(DOCS).as_posix()              # post/复利与交易/x.md
        self.category = path.parent.name
        self.stem = path.stem
        # URL：post/<分类>/<文件名>/  （GitHub Pages 直接服务 index.html）
        self.url_path = f"post/{quote(self.category)}/{quote(self.stem)}/"
        self.url = f"{SITE}/{self.url_path}"
        raw = path.read_text(encoding="utf-8")
        lines = raw.split("\n")
        self.date = ""
        self.keywords = ""
        body_start = 0
        for i, line in enumerate(lines[:8]):
            m = DATE_RE.match(line.strip())
            if m:
                self.date = m.group(1)
                body_start = i + 1
                continue
            m2 = KEYWORD_RE.match(line.strip())
            if m2:
                self.keywords = m2.group(1).strip()
                body_start = i + 1
                continue
            if line.strip() == "" or line.strip().startswith("<!--"):
                body_start = i + 1
                continue
            break
        self.body_md = "\n".join(lines[body_start:]).strip()
        self.chars = len(CJK.findall(self.body_md))
        # 块公式读起来比正文慢，按 60 字/个折进阅读时长，否则公式密集的推导会被低估一半。
        self.math_blocks = len(BLOCK_MATH.findall(self.body_md))
        head = "\n".join(lines[:8])
        m = TITLE_MARK.search(head)
        self.title = m.group(1).strip() if m else self.stem
        m = ORDER_MARK.search(head)
        self.order = int(m.group(1)) if m else 999
        m = SHORT_MARK.search(head)
        self.short = m.group(1) if m else ""
        self.desc = self._make_desc()

    def _make_desc(self) -> str:
        # 先去掉图片、代码块与链接语法，否则摘要里会混进 `![alt](path)` 这种字符串。
        text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", self.body_md)
        text = re.sub(r"```.*?```", "", text, flags=re.S)
        text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
        text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
        text = re.sub(r"^#{1,6}\s*", "", text, flags=re.M)
        text = re.sub(r"[`*#>|$]", "", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text[:120]

    def output(self) -> Path:
        return DOCS / "post" / self.category / self.stem / "index.html"


def rewrite_links(post: "Post", text: str) -> str:
    """把文章里的相对链接改成相对新页面目录的路径。

    文章在 `post/<分类>/x.md`，页面在 `post/<分类>/x/index.html`，多了一层。
    图片 `img/a.png` 与 `./a.png` 都相对 md 目录，直接加一个 `../` 会错；
    这里把路径先归一，再重算相对新页面的位置。`.md` 链接同时改成静态页 URL。
    """
    base = posixpath.dirname(post.rel_md)          # post/复利与交易
    new_base = f"{base}/{post.stem}"               # post/复利与交易/xxx

    def fix(target: str) -> str:
        target = target.strip()
        if not target or target.startswith(("http://", "https://", "//", "data:", "#", "mailto:")):
            return target
        anchor = ""
        if "#" in target:
            target, frag = target.split("#", 1)
            anchor = "#" + frag
        if not target:
            return anchor
        if target.endswith(".md"):
            page_dir = posixpath.normpath(posixpath.join(base, target))[:-3]
            return posixpath.relpath(page_dir, new_base) + "/" + anchor
        return posixpath.relpath(posixpath.normpath(posixpath.join(base, target)), new_base) + anchor

    def sub_link(m: re.Match) -> str:
        return m.group(1) + fix(m.group(2)) + m.group(3)

    text = re.sub(r"(!?\[[^\]]*\]\()([^)]+)(\))", sub_link, text)
    text = re.sub(r'(<img[^>]+src=["\'])([^"\']+)(["\'])', sub_link, text)
    return text


def extract_math(text: str) -> tuple[str, list[dict]]:
    """把公式替换成占位符，返回（替换后的文本, 公式列表）。

    代码块内的 `$` 不动；行内公式要求不含中文、不超长、不是纯数字（排除 $5 这类货币）。
    """
    formulas: list[dict] = []

    def add(tex: str, display: bool) -> str:
        formulas.append({"tex": tex.strip(), "display": display})
        return f"@@MATH{len(formulas) - 1}@@"

    out_lines: list[str] = []
    in_fence = False
    for line in text.split("\n"):
        if FENCE.match(line):
            in_fence = not in_fence
            out_lines.append(line)
            continue
        if in_fence:
            out_lines.append(line)
            continue
        out_lines.append(line)
    text = "\n".join(out_lines)

    text = BLOCK_MATH.sub(lambda m: add(m.group(1), True), text)

    def inline_sub(m: re.Match) -> str:
        tex = m.group(1)
        if CJK.search(tex) or re.fullmatch(r"[\d,.\s%]+", tex):
            return m.group(0)
        return add(tex, False)

    text = INLINE_MATH.sub(inline_sub, text)
    return text, formulas


def render_math(formulas: list[dict]) -> list[str]:
    if not formulas:
        return []
    payload = json.dumps(formulas, ensure_ascii=False)
    proc = subprocess.run(
        ["node", str(MATH_RENDERER)],
        input=payload, capture_output=True, text=True, timeout=300,
    )
    if proc.returncode != 0:
        raise SystemExit(f"公式渲染失败：{proc.stderr[:800]}")
    return json.loads(proc.stdout)


def to_html(post: Post) -> tuple[str, list[str]]:
    text, formulas = extract_math(rewrite_links(post, post.body_md))
    md = markdown.Markdown(
        extensions=["tables", "fenced_code", "toc", "attr_list", "def_list", "sane_lists"],
        output_format="html",
    )
    html = md.convert(text)
    rendered = render_math(formulas)
    warn: list[str] = []

    def fill(m: re.Match) -> str:
        idx = int(m.group(1))
        if idx < len(rendered) and rendered[idx]:
            return rendered[idx]
        warn.append(f"公式 #{idx} 渲染为空：{formulas[idx]['tex'][:40]}")
        return formulas[idx]["tex"]

    html = re.sub(r"@@MATH(\d+)@@", fill, html)
    return html, warn


def build_post(post: Post, all_posts: list[Post], check: bool) -> list[str]:
    html, warn = to_html(post)
    idx = all_posts.index(post)
    prev_p = all_posts[idx - 1] if idx > 0 else None
    next_p = all_posts[idx + 1] if idx < len(all_posts) - 1 else None
    pager = []
    if prev_p:
        pager.append(
            f'<a class="prev" href="{quote(prev_p.category)}/{quote(prev_p.stem)}/">'
            f'<span class="label">← 上一篇</span>{prev_p.title}</a>'
        )
    else:
        pager.append("<span></span>")
    if next_p:
        pager.append(
            f'<a class="next" href="{quote(next_p.category)}/{quote(next_p.stem)}/">'
            f'<span class="label">下一篇 →</span>{next_p.title}</a>'
        )
    else:
        pager.append("<span></span>")
    minutes = max(1, round((post.chars + post.math_blocks * 60) / 350))
    meta_bits = [
        f'<a class="chip" href="../../../">{post.category}</a>' if post.category else "",
        f"<time>{post.date}</time>" if post.date else "",
        f'<span class="read">约 {minutes} 分钟</span>',
    ]
    meta = '<div class="article-meta">' + "".join(b + '<span class="dot">·</span>' for b in [m for m in meta_bits if m]) + "</div>"
    body = "\n".join([
        "<article>",
        meta.replace('<span class="dot">·</span></div>', "</div>"),
        f'<h1 class="article-title">{post.title}</h1>',
        f'<div class="content">{html}</div>',
        f'<nav class="pager">{"".join(pager)}</nav>',
        "</article>",
    ])
    jsonld = json.dumps({
        "@context": "https://schema.org",
        "@type": "TechArticle",
        "headline": post.title,
        "description": post.desc,
        "datePublished": post.date,
        "inLanguage": "zh-CN",
        "author": {"@type": "Person", "name": AUTHOR},
        "mainEntityOfPage": {"@type": "WebPage", "@id": post.url},
        "keywords": post.keywords,
    }, ensure_ascii=False)
    page = PAGE_TMPL.render(
        title=f"{post.title} | {SITE_TITLE}",
        desc=post.desc,
        author=AUTHOR,
        canonical=post.url,
        og_type="article",
        root="../../../",
        site_title=SITE_TITLE,
        site_tagline=SITE_TAGLINE,
        body=body,
        jsonld=jsonld,
    )
    target = post.output()
    if not check:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(page, encoding="utf-8")
    return warn


def build_index(posts: list[Post], check: bool) -> None:
    groups: dict[str, list[Post]] = {}
    for p in posts:
        groups.setdefault(p.category, []).append(p)
    order = {name: i for i, name in enumerate(CATEGORY_ORDER)}
    cats = sorted(groups, key=lambda c: (order.get(c, 999), c))
    blocks: list[str] = [
        '<div class="intro">'
        '<p>量化交易、统计检验、机器学习与工程实践。</p>'
        f'<p class="count-line">共 {len(posts)} 篇 · 按分类排列</p>'
        "</div>"
    ]
    for cat in cats:
        items = sorted(groups[cat], key=lambda x: (x.order, x.stem))
        blocks.append(f'<div class="cat"><h2>{cat}</h2><span class="count">{len(items)}</span></div>')
        blocks.append('<ul class="post-list">')
        for p in items:
            excerpt = p.desc[:96] + ("…" if len(p.desc) > 96 else "")
            blocks.append(
                f'<li class="post-item"><a href="post/{quote(p.category)}/{quote(p.stem)}/">'
                f'<h3>{p.title}</h3><p class="excerpt">{excerpt}</p>'
                f'<time>{p.date}</time></a></li>'
            )
        blocks.append("</ul>")
    # 旧 docsify 的 hash 链接（微信 / 朋友圈里已经发出去的）打开时会落在首页，
    # 这一段把它们转回新的静态地址，不让外部老链接变成死链。
    redirect = (
        "<script>(function(){var h=location.hash;"
        "if(h.indexOf('#/post/')===0){var p=decodeURIComponent(h.slice(2)).replace(/\\.md$/,'');"
        f"location.replace('{SITE_PATH}/'+p+'/');}}}})();</script>"
    )
    jsonld = json.dumps({
        "@context": "https://schema.org",
        "@type": "Blog",
        "name": SITE_TITLE,
        "description": SITE_DESC,
        "url": SITE + "/",
        "author": {"@type": "Person", "name": AUTHOR},
    }, ensure_ascii=False)
    page = PAGE_TMPL.render(
        title=SITE_TITLE,
        desc=SITE_DESC,
        author=AUTHOR,
        canonical=SITE + "/",
        og_type="website",
        root="",
        site_title=SITE_TITLE,
        site_tagline=SITE_TAGLINE,
        body="".join(blocks) + redirect,
        jsonld=jsonld,
    )
    if not check:
        (DOCS / "index.html").write_text(page, encoding="utf-8")


def build_short_links(posts: list[Post], check: bool) -> int:
    made = 0
    for p in posts:
        if not p.short:
            continue
        page = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>{p.title}</title>
<meta name="robots" content="noindex">
<link rel="canonical" href="{p.url}">
<meta http-equiv="refresh" content="0; url=../../post/{quote(p.category)}/{quote(p.stem)}/">
<script>location.replace("../../post/{quote(p.category)}/{quote(p.stem)}/")</script>
</head><body><p>正在跳转到《{p.title}》…</p>
<p><a href="../../post/{quote(p.category)}/{quote(p.stem)}/">点这里</a></p></body></html>
"""
        target = DOCS / "go" / p.short / "index.html"
        if not check:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(page, encoding="utf-8")
        made += 1
    return made


def build_feeds(posts: list[Post], check: bool) -> None:
    today = date.today().isoformat()
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
               f"<url><loc>{SITE}/</loc><lastmod>{today}</lastmod><priority>1.0</priority></url>"]
    for p in posts:
        lm = p.date or today
        sitemap.append(f"<url><loc>{p.url}</loc><lastmod>{lm}</lastmod><priority>0.8</priority></url>")
    sitemap.append("</urlset>")
    robots = f"""User-agent: *
Allow: /
Disallow: /*.md$

User-agent: GPTBot
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: PerplexityBot
Allow: /

Sitemap: {SITE}/sitemap.xml
"""
    llms = [f"# {SITE_TITLE}", "", f"> {SITE_DESC}", "", "## 文章", ""]
    for p in sorted(posts, key=lambda x: (x.category, x.order, x.stem)):
        llms.append(f"- [{p.title}]({p.url})：{p.desc[:80]}")
    rss_items = "\n".join(
        f"""  <item><title>{p.title}</title><link>{p.url}</link>
  <guid>{p.url}</guid><pubDate>{p.date}</pubDate><description>{p.desc}</description></item>"""
        for p in posts[:30]
    )
    feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>{SITE_TITLE}</title><link>{SITE}/</link>
<description>{SITE_DESC}</description><language>zh-CN</language>
{rss_items}
</channel></rss>
"""
    if check:
        return
    (DOCS / "sitemap.xml").write_text("\n".join(sitemap) + "\n", encoding="utf-8")
    (DOCS / "robots.txt").write_text(robots, encoding="utf-8")
    (DOCS / "llms.txt").write_text("\n".join(llms) + "\n", encoding="utf-8")
    (DOCS / "feed.xml").write_text(feed, encoding="utf-8")


def build_assets(check: bool) -> None:
    if check:
        return
    assets = DOCS / "assets"
    assets.mkdir(exist_ok=True)
    (DOCS / "favicon.svg").write_text(FAVICON.strip() + "\n", encoding="utf-8")
    (assets / "site.css").write_text(CSS.strip() + "\n", encoding="utf-8")
    src = ROOT / "tmp" / "node" / "node_modules" / "katex" / "dist" / "katex.min.css"
    if src.exists():
        shutil.copy(src, assets / "katex.css")
    fonts = ROOT / "tmp" / "node" / "node_modules" / "katex" / "dist" / "fonts"
    if fonts.exists():
        target = assets / "fonts"
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(fonts, target)


def collect() -> list[Post]:
    posts = [Post(p) for p in sorted(POSTS.rglob("*.md"))]
    return sorted(posts, key=lambda p: (p.date or "0000", p.category, p.order, p.stem), reverse=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    if not POSTS.is_dir():
        sys.exit("找不到 docs/post，请在仓库根目录运行")

    posts = collect()
    build_assets(args.check)
    build_index(posts, args.check)
    warnings: list[str] = []
    for p in posts:
        warnings += [f"{p.rel_md}: {w}" for w in build_post(p, posts, args.check)]
    shorts = build_short_links(posts, args.check)
    build_feeds(posts, args.check)

    print(f"生成完成：{len(posts)} 篇文章、{shorts} 个短链页")
    for w in warnings[:20]:
        print(f"  ! {w}")
    if len(warnings) > 20:
        print(f"  …… 另有 {len(warnings) - 20} 条警告")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
