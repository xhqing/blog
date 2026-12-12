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


LIGHT_VARS = """
  --bg:#faf9f7;--surface:#ffffff;--surface-2:#f4f2ef;
  --text:#1a1a1a;--text-soft:#3a3a3a;--muted:#78736c;
  --border:#e8e4dd;--border-strong:#d7d1c8;
  --accent:#1f5fa8;--accent-soft:rgba(31,95,168,.06);
  --code-bg:#f4f2ef;--code-text:#2b2b2b;
  --glow:rgba(188,140,96,.20);--grain:.022;--mark:.13;--mark-ring:#b08a63;
"""

DARK_VARS = """
  --bg:#141414;--surface:#1b1b1b;--surface-2:#212121;
  --text:#e8e5e0;--text-soft:#d2cec7;--muted:#8f8a83;
  --border:#2c2c2c;--border-strong:#3d3d3d;
  --accent:#8ab4e8;--accent-soft:rgba(138,180,232,.10);
  --code-bg:#1b1b1b;--code-text:#e2ded7;
  --glow:rgba(120,168,230,.20);--grain:.038;--mark:.14;--mark-ring:#7fa8d8;
"""

CSS = """
:root{
  color-scheme:light dark;
  --serif:Georgia,"Songti SC","Noto Serif CJK SC","Source Han Serif SC","SimSun",serif;
  --sans:-apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Noto Sans SC","Microsoft YaHei",sans-serif;
  --mono:ui-monospace,SFMono-Regular,"SF Mono",Menlo,monospace;
  --measure:40rem;--radius:8px;
__LIGHT__
}
@media (prefers-color-scheme:dark){
  :root:not([data-theme="light"]){__DARK__}
}
:root[data-theme="dark"]{__DARK__}
:root[data-theme="light"]{__LIGHT__}

*{box-sizing:border-box}
html{scroll-behavior:smooth;-webkit-text-size-adjust:100%}
body{
  margin:0;background:var(--bg);color:var(--text);
  font:17px/1.85 var(--sans);
  -webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility;
  transition:background-color .2s ease,color .2s ease;
}
.wrap{max-width:calc(var(--measure) + 3rem);margin:0 auto;padding:0 1.5rem}

/* ── header ── */
.site-header{padding:1.6rem 0 0}
.site-header .wrap{display:flex;align-items:baseline;gap:1rem}
.brand{
  font-family:var(--serif);font-size:1.15rem;font-weight:600;letter-spacing:.02em;
  color:var(--text);text-decoration:none;white-space:nowrap;
}
.brand:hover{color:var(--accent)}
.tagline{color:var(--muted);font-size:.8rem;margin:0;flex:1;line-height:1.5}
.theme-toggle{
  border:1px solid var(--border);background:transparent;color:var(--muted);
  width:2rem;height:2rem;border-radius:999px;cursor:pointer;font-size:.85rem;
  line-height:1;display:grid;place-items:center;transition:.18s;flex:none;
}
.theme-toggle:hover{border-color:var(--accent);color:var(--accent)}
.rule{border:0;border-top:1px solid var(--border);margin:1.4rem 0 0}

/* ── 首页 ── */
.intro{padding:3.2rem 0 .5rem}
.intro p{margin:0;font-size:1rem;color:var(--text-soft)}
.intro .count-line{color:var(--muted);font-size:.82rem;margin-top:.5rem}
.cat{margin:3rem 0 1rem;display:flex;align-items:center;gap:.7rem}
.cat h2{
  font-family:var(--serif);font-size:1.02rem;font-weight:600;margin:0;color:var(--text);
}
.cat .count{font-size:.72rem;color:var(--muted);font-variant-numeric:tabular-nums}
.post-list{list-style:none;margin:0;padding:0}
.post-item{border-top:1px solid var(--border)}
.post-item:last-child{border-bottom:1px solid var(--border)}
.post-item a{display:block;padding:1.15rem 0;text-decoration:none;transition:.15s}
.post-item h3{
  font-family:var(--serif);font-size:1.12rem;font-weight:600;line-height:1.55;
  margin:0 0 .35rem;color:var(--text);transition:color .15s;
}
.post-item a:hover h3{color:var(--accent)}
.post-item .excerpt{
  margin:0 0 .5rem;color:var(--muted);font-size:.86rem;line-height:1.75;
  display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;
}
.post-item time{font-size:.76rem;color:var(--muted);font-variant-numeric:tabular-nums}

/* ── 文章页 ── */
article{padding:3rem 0 0}
.article-meta{display:flex;flex-wrap:wrap;align-items:center;gap:.6rem;margin-bottom:1rem;font-size:.78rem;color:var(--muted)}
.article-meta .dot{opacity:.45}
.chip{color:var(--accent);text-decoration:none;border-bottom:1px solid var(--accent-soft)}
.article-title{
  font-family:var(--serif);font-size:2.1rem;line-height:1.42;font-weight:700;
  margin:0 0 1.6rem;letter-spacing:.005em;
}
.content{font-size:1.02rem;line-height:1.92;color:var(--text-soft)}
.content p{margin:1.1em 0}
.content h2{
  font-family:var(--serif);font-size:1.42rem;font-weight:650;color:var(--text);
  margin:2.4em 0 .7em;padding-bottom:.35em;border-bottom:1px solid var(--border);
}
.content h3{font-family:var(--serif);font-size:1.16rem;font-weight:650;color:var(--text);margin:1.9em 0 .5em}
.content h4{font-size:1rem;font-weight:650;margin:1.6em 0 .4em}
.content a{
  color:var(--accent);text-decoration:none;
  border-bottom:1px solid color-mix(in srgb,var(--accent) 35%,transparent);
}
.content a:hover{border-bottom-color:var(--accent)}
.content strong{color:var(--text);font-weight:650}
.content em{font-style:italic}
.content code{
  font-family:var(--mono);font-size:.85em;background:var(--surface-2);
  color:var(--code-text);padding:.12em .38em;border-radius:4px;
}
.content pre{
  background:var(--code-bg);border:1px solid var(--border);border-radius:var(--radius);
  padding:1rem 1.1rem;overflow-x:auto;margin:1.4em 0;
}
.content pre code{background:none;padding:0;font-size:.82rem;line-height:1.75;color:var(--code-text)}
.content blockquote{
  margin:1.5em 0;padding:.1em 0 .1em 1.2em;border-left:2px solid var(--border-strong);
  color:var(--muted);
}
.content blockquote p{margin:.45em 0}
.content img{
  max-width:100%;height:auto;border-radius:var(--radius);
  border:1px solid var(--border);display:block;margin:1.6em auto;
}
.content table{
  border-collapse:collapse;width:100%;margin:1.6em 0;font-size:.9rem;
  display:block;overflow-x:auto;
}
.content th,.content td{border:0;border-bottom:1px solid var(--border);padding:.6em .8em;text-align:left;vertical-align:top}
.content th{font-weight:650;color:var(--text);border-bottom-color:var(--border-strong)}
.content tbody tr:last-child td{border-bottom:1px solid var(--border-strong)}
.content ul,.content ol{padding-left:1.4em}
.content li{margin:.4em 0}
.content hr{border:0;border-top:1px solid var(--border);margin:2.6em 0}
.katex-display{overflow-x:auto;overflow-y:hidden;padding:.4em 0}

/* ── 上下篇 ── */
.pager{display:grid;grid-template-columns:1fr 1fr;gap:1rem;margin:3.5rem 0 0;border-top:1px solid var(--border);padding-top:1.4rem}
.pager a{display:block;text-decoration:none;color:var(--text);font-size:.9rem;line-height:1.6;transition:color .15s}
.pager a:hover{color:var(--accent)}
.pager .label{display:block;font-size:.72rem;color:var(--muted);margin-bottom:.25rem}
.pager .next{text-align:right}

/* ── footer ── */
.site-footer{margin-top:4.5rem;border-top:1px solid var(--border);padding:1.4rem 0 3rem;color:var(--muted);font-size:.78rem;line-height:1.9}
.site-footer p{margin:0}
.site-footer a{color:var(--muted);text-decoration:none}
.site-footer a:hover{color:var(--accent)}

@media(max-width:640px){
  .wrap{padding:0 1.15rem}
  .site-header .wrap{flex-wrap:wrap;gap:.5rem}
  .tagline{order:3;flex-basis:100%;font-size:.76rem}
  .article-title{font-size:1.6rem}
  .content{font-size:.98rem}
  .pager{grid-template-columns:1fr}
  .pager .next{text-align:left}
}

/* ── 视觉层：颗粒底噪 + 顶部光晕 + 碳环水印（纯 CSS，零额外请求） ── */
body{position:relative}
body::before{
  content:"";position:fixed;inset:0;pointer-events:none;z-index:0;opacity:var(--grain);
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.8' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='160' height='160' filter='url(%23n)'/%3E%3C/svg%3E");
  mix-blend-mode:multiply;
}
:root[data-theme="dark"] body::before{mix-blend-mode:screen}
@media (prefers-color-scheme:dark){
  :root:not([data-theme="light"]) body::before{mix-blend-mode:screen}
}
.wrap{position:relative;z-index:1}
.hero{position:relative;height:0;pointer-events:none}
.hero .glow{
  position:absolute;right:-140px;top:-90px;
  width:720px;height:520px;
  background:radial-gradient(ellipse at 50% 50%,var(--glow) 0%,transparent 68%);
  filter:blur(8px);
}
.hero .mark{
  position:absolute;right:-40px;top:6px;width:250px;height:250px;
  opacity:var(--mark);stroke:var(--mark-ring);fill:none;stroke-width:2.2;stroke-linejoin:round;
}
.hero .mark circle{fill:var(--mark-ring);stroke:none}
@media(max-width:640px){.hero .mark{width:150px;height:150px;right:-40px;top:-10px}.hero .glow{top:-220px;height:420px}}
""".replace("__LIGHT__", LIGHT_VARS).replace("__DARK__", DARK_VARS)

PAGE_TMPL = Template("""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<script>(function(){try{var t=localStorage.getItem("theme");if(t==="dark"||t==="light")document.documentElement.dataset.theme=t;}catch(e){}})();</script>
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
  <button class="theme-toggle" type="button" aria-label="切换浅色 / 暗色主题"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M20.6 14.3A8.7 8.7 0 1 1 9.7 3.4a6.9 6.9 0 0 0 10.9 10.9z"/></svg></button>
</div></header>
<main class="wrap">
{{ body | safe }}
</main>
<footer class="site-footer"><div class="wrap">
  <p>{{ author }} · 版权归作者所有</p>
  <p><a href="{{ root }}">首页</a> · <a href="{{ root }}sitemap.xml">站点地图</a> · <a href="{{ root }}feed.xml">RSS</a></p>
</div></footer>
<script>
(function(){
  var b=document.querySelector(".theme-toggle"),r=document.documentElement;
  if(!b)return;
  var mq=window.matchMedia("(prefers-color-scheme: dark)");
  function cur(){return r.dataset.theme||(mq.matches?"dark":"light");}
  var SUN=`<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><circle cx="12" cy="12" r="4.1"/><path d="M12 2.2v2.1M12 19.7v2.1M4.4 4.4l1.5 1.5M18.1 18.1l1.5 1.5M2.2 12h2.1M19.7 12h2.1M4.4 19.6l1.5-1.5M18.1 5.9l1.5-1.5"/></svg>`,MOON=`<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M20.6 14.3A8.7 8.7 0 1 1 9.7 3.4a6.9 6.9 0 0 0 10.9 10.9z"/></svg>`;
  function paint(){b.innerHTML=cur()==="dark"?SUN:MOON;}
  b.addEventListener("click",function(){
    var n=cur()==="dark"?"light":"dark";r.dataset.theme=n;
    try{localStorage.setItem("theme",n);}catch(e){}
    paint();
  });
  paint();
})();
</script>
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
        '<div class="hero" aria-hidden="true"><div class="glow"></div>'
        '<svg class="mark" viewBox="0 0 64 64"><path d="M32 10 L51 21 L51 43 L32 54 L13 43 L13 21 Z"/>'
        '<circle cx="32" cy="32" r="5.5"/></svg></div>',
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
