"""藏经阁（docsify 博客）的构建步骤。

`docs/post/` 就是文章本体，本脚本只做三件事：

1. 生成侧边栏 `docs/_sidebar.md` 与首页 `docs/README.md`（按目录结构，链接文字取文章标题）；
2. 给首行「创建于 …」补 `<br>`（docsify 里单换行不断行，日期和关键词会挤成一行）；
3. 把 `\\tr` 换成 `\\operatorname{tr}`（KaTeX 不认 `\\tr`）。

**为什么删掉了旧版的目录拷贝**：旧版 `refference_modify()` 先
`shutil.rmtree("./docs/post")`、再 `cp -r ./post ./docs/`，而根目录的 `post/`
早在某次整理时就不存在了——于是这段逻辑会**先删掉全部文章、再拷贝失败**，
等于一次运行清空整站。现在文章直接活在 `docs/post/`，构建只读不改，不再有拷贝步骤。

用法：
    python3 deploy.py          # 重新生成侧边栏与首页、修首行与公式宏
    python3 deploy.py --check  # 只检查有没有格式问题，不写文件
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

DOCS = Path("docs")
POSTS = DOCS / "post"
DATE_RE = re.compile(r"^创建于 \d{4}-\d{2}-\d{2}(<br>)?$")
ORDER_RE = re.compile(r"<!-- order: (\d+) -->")
LINK_RE = re.compile(r"\]\(([^)]+)\)")
NAV_LINE_RE = re.compile(r"\s*- \[[^\[\]\\]*\]\([^)]+\)\s*")
NAV_FILES = ("_sidebar.md", "README.md")
# 链接目标里会断 markdown 解析（或被浏览器误解）的字符。
# 2026-12-09 踩过的坑：文件名带空格时，侧边栏写成 `](post/a b.md)`，marked 解析不出链接，
# 整行退化成文字、点不动。所以文件名与链接目标一律不允许出现这些字符，而不是生成时再编码——
# 不编码就不依赖 docsify 对 %20 的处理，链接能不能点只取决于一个能写进测试的约束。
UNSAFE_IN_LINK = re.compile(r"[\s()<>\"'`%#?\[\]{}|\\^]")

# 固定页面：不属于任何文章分类、但要出现在侧边栏与首页的页面。
# 结构：分组名 → （链接文字, docs 下的相对路径）。加页面时在这里登记一行即可。
FIXED_PAGES: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = (
    ("关于", (("版权与许可", "license.md"),)),
)


TITLE_MARK_RE = re.compile(r"<!-- title: (.*?) -->")


def post_title(path: Path) -> str:
    """侧边栏显示的文章名：优先取同步时记下的正文标题，取不到退回文件名。

    为什么不直接读正文？同步过来的文章一级标题已被剥掉（博客页面自己显示标题），
    所以标题得由 `sync_articles.py` 写成 `<!-- title: … -->` 标记带进来。

    为什么不用文件名？文件名为了「链接安全」把空格去掉了（见 `link_problems`），
    而中文里「夏普比率与 t 检验 t 值的关系」带空格才对——去掉空格是中英混排版面的退化。
    显示标题求可读、文件名求安全，两件事分开。手写文章没有标记，继续用文件名，行为不变。
    """
    m = TITLE_MARK_RE.search(path.read_text(encoding="utf-8")[:600])
    if m and m.group(1).strip():
        return m.group(1).strip()
    return path.stem


def post_order(path: Path) -> int:
    """同步脚本给系列文章写的顺序标记；手写文章没有标记，排在后面、按文件名排。"""
    m = ORDER_RE.search(path.read_text(encoding="utf-8")[:500])
    return int(m.group(1)) if m else 999


def iter_posts() -> list[tuple[str, Path]]:
    """按「分类目录 → 顺序标记 → 文件名」列出全部文章（结果稳定、可复现）。"""
    items: list[tuple[str, Path]] = []
    for category in sorted(p for p in POSTS.iterdir() if p.is_dir()):
        for post in sorted(category.glob("*.md"), key=lambda f: (post_order(f), f.stem)):
            items.append((category.name, post))
    return items


def render_entries() -> list[str]:
    """文章列表（分类 → 顺序标记 → 文件名），侧边栏与首页共用这一份。"""
    lines: list[str] = []
    current: str | None = None
    for category, post in iter_posts():
        if category != current:
            current = category
            lines.append(f" - :books: **{category}**")
        lines.append(f"   - [{post_title(post)}](post/{category}/{post.name})")
    return lines


def render_fixed_entries() -> list[str]:
    """固定页面（如许可页），排在文章列表之后。"""
    lines: list[str] = []
    for group, pages in FIXED_PAGES:
        lines.append(f" - :scroll: **{group}**")
        for title, path in pages:
            lines.append(f"   - [{title}]({path})")
    return lines


def render_sidebar() -> str:
    return "\n".join(render_entries() + render_fixed_entries()) + "\n"


def render_readme() -> str:
    lines = ["# 藏经阁", "", " - **Repo Address**: https://github.com/xhqing/blog/"]
    return "\n".join(lines + render_entries() + render_fixed_entries()) + "\n"


def fix_first_line(text: str) -> str:
    """首行「创建于 …」补 `<br>`，否则日期和关键词会被 docsify 渲染成同一行。"""
    lines = text.split("\n")
    if lines and lines[0].startswith("创建于") and not lines[0].endswith("<br>"):
        lines[0] = lines[0].rstrip() + "<br>"
    return "\n".join(lines)


def fix_math_macros(text: str) -> str:
    return text.replace("\\tr", "\\operatorname{tr}")


REF_HEADING_RE = re.compile(r"^###\s+\[(\d+)\]\s+.*$", re.M)
REF_LINK_RE = re.compile(r'<a href="#[^"]*">\[(\d+)\]</a>')
REF_ID_RE = re.compile(r'<a href="#(ref-\d+)">')


def fix_ref_anchors(text: str) -> str:
    """把参考文献改成带稳定 id 的 `<h3 id="ref-N">`，上标链接指向 `#ref-N`。

    为什么：docsify 自己生成的标题 id 不可预测——实测 `### [1] Sharpe (1994)` 的 id 是
    `_1-sharpe-1994`（首位数字加了 `_`），`### [3] Karlin & Rubin (1956)` 是
    `_3-karlin-amp-rubin-1956`（`&` 被当成实体变成 `amp`）。源稿里 `#3-karlin--rubin-1956`
    这种手写锚点永远对不上，注释里的 `<sup><a href="#…">[N]</a></sup>` 点了不跳。

    这里按「上标里显示的是第几条」建立显式 id，不依赖标题文字：标题改成 HTML heading、
    链接改成 `#ref-N`，两边必定对得上；以后改标题或作者名字也不会把锚点弄断。
    只在文章里确实有 `<a href="#…">[N]</a>` 上标时才处理，普通文章零影响。
    """
    if not REF_LINK_RE.search(text):
        return text
    text = REF_HEADING_RE.sub(
        lambda m: f'<h3 id="ref-{m.group(1)}">{m.group(0)[4:].strip()}</h3>', text
    )
    return REF_LINK_RE.sub(lambda m: f'<a href="#ref-{m.group(1)}">[{m.group(1)}]</a>', text)


def is_link_safe(name: str) -> bool:
    """文件名 / 链接目标能不能直接写进 markdown 链接而不需要编码。"""
    return not UNSAFE_IN_LINK.search(name)


def link_problems() -> list[str]:
    """生成物体检：文章文件名与导航链接都得是「链接安全」的，且每个链接都落到真实文件。

    这份检查同时被 validate.py（CI）与 deploy.py 的生成流程调用——生成完发现问题就非零退出，
    不让带病导航推到线上。
    """
    problems: list[str] = []
    for post in POSTS.rglob("*.md"):
        if not is_link_safe(post.name):
            problems.append(
                f"{post.relative_to(DOCS).as_posix()}: 文件名里有会断链接的字符（空格 / 括号 / % 等），"
                "侧边栏会退化成文字；把文件名里的空格去掉或换成 -"
            )
        # 显示标题也要能写进链接文本：方括号会提前闭合 `[文字]`，反斜杠是转义符。
        # 空格、全角括号、中文都允许（显示文本本来就该可读）。
        title = post_title(post)
        bad = [c for c in "[]\\" if c in title]
        if bad:
            problems.append(
                f"{post.relative_to(DOCS).as_posix()}: 显示标题里有 {''.join(bad)}，会断链接文本，"
                f"请转义或去掉：{title}"
            )
        text = post.read_text(encoding="utf-8")
        ref_ids = set(re.findall(r'id="(ref-\d+)"', text))
        for ref in set(REF_ID_RE.findall(text)):
            if ref not in ref_ids:
                problems.append(
                    f"{post.relative_to(DOCS).as_posix()}: 上标锚点 #{ref} 找不到对应参考文献（"
                    f'参考文献标题应改写成 <h3 id="{ref}">）'
                )
    for nav in NAV_FILES:
        path = DOCS / nav
        if not path.exists():
            problems.append(f"docs/{nav}: 缺失")
            continue
        content = path.read_text(encoding="utf-8")
        for target in LINK_RE.findall(content):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            if not is_link_safe(target):
                problems.append(f"docs/{nav}: 链接目标含空格等会断解析的字符，点不动：{target}")
            elif not (DOCS / target).exists():
                problems.append(f"docs/{nav}: 链接目标在磁盘上不存在：{target}")
        # 目录行的结构体检：显示文本会随标题变，写坏一点整行就退化成文字。
        for line in content.splitlines():
            if not line.lstrip().startswith("- ["):
                continue
            if not NAV_LINE_RE.fullmatch(line):
                problems.append(f"docs/{nav}: 这行不是合法链接（显示文本或目标里有会断解析的字符）：{line.strip()[:80]}")
    return problems


def collect_problems() -> list[str]:
    """检查文章格式：一级标题、首行日期、是否进了侧边栏。"""
    problems: list[str] = []
    sidebar = (DOCS / "_sidebar.md").read_text(encoding="utf-8") if (DOCS / "_sidebar.md").exists() else ""
    for category, post in iter_posts():
        rel = post.relative_to(DOCS).as_posix()
        text = post.read_text(encoding="utf-8")
        first = text.split("\n", 1)[0]
        if not DATE_RE.match(first):
            problems.append(f"{rel}: 首行应为「创建于 YYYY-MM-DD<br>」，实际是 {first[:40]!r}")
        for n, line in enumerate(text.splitlines(), 1):
            if line.startswith("# "):
                problems.append(f"{rel}:{n}: 一级标题请改用二级（`## `），docsify 侧边栏只认到二级")
                break
        if rel not in sidebar:
            problems.append(f"{rel}: 没有出现在 docs/_sidebar.md 里（跑一次 python3 deploy.py）")
    for _, pages in FIXED_PAGES:
        for _, path in pages:
            if not (DOCS / path).exists():
                problems.append(f"docs/{path}: 固定页面缺失（deploy.py 的 FIXED_PAGES 登记了它，侧边栏里有链接）")
    return problems


def build(check_only: bool = False) -> int:
    if check_only:
        problems = collect_problems() + link_problems()
        for p in problems:
            print(f"✗ {p}")
        print(f"\n检查完成：{len(problems)} 个问题")
        return 1 if problems else 0

    changed: list[str] = []
    for _, post in iter_posts():
        original = post.read_text(encoding="utf-8")
        fixed = fix_first_line(fix_math_macros(fix_ref_anchors(original)))
        if fixed != original:
            post.write_text(fixed, encoding="utf-8")
            changed.append(post.relative_to(DOCS).as_posix())

    for name, content in (("_sidebar.md", render_sidebar()), ("README.md", render_readme())):
        target = DOCS / name
        if not target.exists() or target.read_text(encoding="utf-8") != content:
            target.write_text(content, encoding="utf-8")
            changed.append(f"docs/{name}")

    print(f"构建完成：更新 {len(changed)} 个文件" + (f"（{', '.join(changed)}）" if changed else ""))

    # 生成完立刻体检：链接目标不合法 / 指向不存在的文件时非零退出，
    # 别让带病导航推上线（2026-12-09 空格文件名导致侧边栏链接点不动就是这么漏出去的）。
    problems = collect_problems() + link_problems()
    for p in problems:
        print(f"✗ {p}")
    if problems:
        print(f"\n构建后体检发现 {len(problems)} 个问题，导航可能点不动，修完再提交")
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="藏经阁构建步骤")
    parser.add_argument("--check", action="store_true", help="只检查格式，不写文件")
    args = parser.parse_args()
    if not POSTS.is_dir():
        sys.exit(f"找不到文章目录 {POSTS}，请在仓库根目录运行本脚本")
    return build(check_only=args.check)


if __name__ == "__main__":
    raise SystemExit(main())