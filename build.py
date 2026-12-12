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
SITE_TITLE = "藏经阁"
SITE_DESC = "碳基长官的技术笔记：交易机制、统计检验、机器学习与工程实践。公式与推导写全，结论给边界。"
AUTHOR = "碳基长官"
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

CSS = """
:root{--fg:#1c1c1e;--muted:#6b6b70;--bg:#fff;--line:#e6e6ea;--accent:#0b63ce;--code-bg:#f6f6f8}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.75 -apple-system,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif}
.wrap{max-width:760px;margin:0 auto;padding:0 20px}
header.site{border-bottom:1px solid var(--line);padding:14px 0;margin-bottom:32px}
header.site a{color:var(--fg);text-decoration:none;font-weight:700;font-size:18px}
header.site .sub{color:var(--muted);font-size:13px;margin-left:10px;font-weight:400}
h1{font-size:26px;line-height:1.4;margin:0 0 8px}
h2{font-size:20px;margin:34px 0 12px;padding-top:6px;border-top:1px solid var(--line)}
h3{font-size:17px;margin:24px 0 10px}
p{margin:14px 0}
a{color:var(--accent)}
.meta{color:var(--muted);font-size:13px;margin-bottom:26px}
.meta span+span{margin-left:14px}
code{background:var(--code-bg);padding:1px 5px;border-radius:4px;font-size:14px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
pre{background:var(--code-bg);padding:14px 16px;border-radius:8px;overflow-x:auto}
pre code{background:none;padding:0;font-size:13.5px;line-height:1.6}
blockquote{margin:16px 0;padding:2px 16px;border-left:3px solid var(--line);color:var(--muted)}
table{border-collapse:collapse;width:100%;margin:18px 0;font-size:14.5px;display:block;overflow-x:auto}
th,td{border:1px solid var(--line);padding:7px 10px;text-align:left}
th{background:var(--code-bg)}
img{max-width:100%;height:auto}
.katex-display{overflow-x:auto;overflow-y:hidden;padding:4px 0}
hr{border:0;border-top:1px solid var(--line);margin:32px 0}
nav.pager{display:flex;justify-content:space-between;gap:16px;border-top:1px solid var(--line);margin-top:44px;padding-top:18px;font-size:14px}
nav.pager a{text-decoration:none}
.cat{margin:30px 0 6px;font-size:13px;letter-spacing:.06em;color:var(--muted);text-transform:uppercase}
ul.posts{list-style:none;padding:0;margin:0}
ul.posts li{padding:9px 0;border-bottom:1px dashed var(--line)}
ul.posts a{text-decoration:none;color:var(--fg)}
ul.posts a:hover{color:var(--accent)}
ul.posts .d{color:var(--muted);font-size:13px;margin-left:10px}
footer.site{border-top:1px solid var(--line);margin-top:60px;padding:20px 0 40px;color:var(--muted);font-size:13px}
footer.site a{color:var(--muted)}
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
<link rel="stylesheet" href="{{ root }}assets/katex.css">
<link rel="stylesheet" href="{{ root }}assets/site.css">
{% if jsonld %}<script type="application/ld+json">{{ jsonld | safe }}</script>{% endif %}
</head>
<body>
<header class="site"><div class="wrap"><a href="{{ root }}">{{ site_title }}</a><span class="sub">{{ site_desc_short }}</span></div></header>
<main class="wrap">
{{ body | safe }}
</main>
<footer class="site"><div class="wrap">{{ site_title }} · 版权归作者所有 · <a href="{{ root }}">回到首页</a></div></footer>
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
        head = "\n".join(lines[:8])
        m = TITLE_MARK.search(head)
        self.title = m.group(1).strip() if m else self.stem
        m = ORDER_MARK.search(head)
        self.order = int(m.group(1)) if m else 999
        m = SHORT_MARK.search(head)
        self.short = m.group(1) if m else ""
        self.desc = self._make_desc()

    def _make_desc(self) -> str:
        text = re.sub(r"[`*#>\[\]()$]", "", self.body_md)
        text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
        text = re.sub(r"\s+", " ", text).strip()
        if self.keywords:
            return f"{self.title}：{text[:110]}" if len(text) > 110 else f"{self.title}：{text}"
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
        pager.append(f'<a href="{quote(prev_p.category)}/{quote(prev_p.stem)}/">← {prev_p.title}</a>')
    else:
        pager.append("<span></span>")
    if next_p:
        pager.append(f'<a href="{quote(next_p.category)}/{quote(next_p.stem)}/"> {next_p.title} →</a>')
    body = "\n".join([
        f"<h1>{post.title}</h1>",
        f'<div class="meta"><span>{post.date}</span>'
        + (f"<span>关键词：{post.keywords}</span>" if post.keywords else "") + "</div>",
        html,
        f'<nav class="pager">{"".join(pager)}</nav>',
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
        site_desc_short=SITE_DESC[:40],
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
    blocks: list[str] = []
    for cat in cats:
        blocks.append(f'<div class="cat">{cat}</div><ul class="posts">')
        for p in sorted(groups[cat], key=lambda x: (x.order, x.stem)):
            blocks.append(
                f'<li><a href="post/{quote(p.category)}/{quote(p.stem)}/">{p.title}</a>'
                f'<span class="d">{p.date}</span></li>'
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
        site_desc_short="",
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
