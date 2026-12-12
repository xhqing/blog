# blog（碳基長官の藏经阁）

> 个人博客 · 构建时静态生成的文档站 · https://carboncmdr.github.io/blog

## 这是什么

用户的个人博客「碳基長官の藏经阁」。文章在 `docs/post/<分类>/` 下，由 `build.py` 在构建时生成静态页（每篇一个独立 URL，公式服务端渲染），线上由 GitHub Pages 从 `main` 分支的 `docs/` 目录直接发布，因此**推送即上线**。

## 归谁负责

**social-agent（Gatsby，社媒运营官）**。2026-11-11 由 Kit（assistant-agent）移交到 Gatsby 名下，归属记在全局 `~/.pi/agent/docs/agents-registry.md` 的子项目映射表里。

## 内容怎么进来

1. **手写**：直接改 `docs/post/`。首行 `创建于 YYYY-MM-DD<br>`，标题用二级 `##`。
2. **同步**：`social-agent` 的 `docs/articles/` → 本仓库 `docs/post/`，脚本 `scripts/sync_articles.py`，只发脚本里 `PUBLISHED` 白名单登记的篇目、只碰带 `<!-- source: … -->` 标记的文件，不碰手写文章。

**发布红线（2026-11-13 用户立）**：没有用户当轮明确同意，不能往博客发布任何文章；未完成的文章不发。源仓库 `docs/articles/` 里的文章只是稿件，落盘不等于发布。

**发布流程（2026-12-09 起）**：main 有强保护（PR 必过 + required check `validate` + 禁直推，管理员同样生效），Actions bot 既不能直推、它建的 PR 也不触发 CI，所以 `.github/workflows/sync-articles.yml` 只做 dry-run 预演、不发布。真发布走三步：① `python3 scripts/sync_articles.py --source ~/Developer/social-agent`；② `python3 scripts/validate.py`；③ 分支 → 提交 → PR → CI → 合并，合并进 main 即上线（Pages 从 `docs/` 发布）。新文章先在 `social-agent` 合并稿子，再在 `PUBLISHED` 白名单加一行。

**链接必须「链接安全」（2026-12-09 立）**：生成任何 markdown 链接前，先假定目标名可能是任意字符——文件名不允许出现空格、ASCII 括号、`%`、`#`、`?` 这类会断解析的字符，由 `scripts/sync_articles.py` 的 `safe_name()` 规范化；**显示文本与文件名是两件事**——文件名求安全，显示标题求可读（`sync_articles.py` 写 `<!-- title: … -->`、`deploy.post_title()` 读它，允许空格与全角标点，但不许含 `[` `]` `\`）；`deploy.py` 的 `link_problems()` 在每次生成后检查「链接目标不含不安全字符 + 目标文件在磁盘上存在」，有问题非零退出；`scripts/validate.py`（CI）跑同一份检查。

**站点是构建时静态生成的（2026-12-10 起，取代 docsify 的 hash 路由）**：`build.py` 读 `docs/post/**.md`，为每篇文章输出 `docs/post/<分类>/<文件名>/index.html`（正文与公式都在 HTML 里），同时生成首页、`sitemap.xml`、`robots.txt`、`llms.txt`、`feed.xml` 与 `/go/<slug>/` 短链页。

- **为什么换**：docsify 是 hash 路由 + 浏览器渲染，实测首页 HTML 只有 `<div id="app"></div>`，`site:` 查询一条都搜不到，28 篇文章对搜索引擎等于 0 个页面。
- **改内容后必须重新生成**：`python3 build.py`，生成物随源码一起提交（Pages 直接从 `docs/` 发布，CI 不跑构建）。依赖：`requirements.txt` 加 Node 的 `katex`（本地在 `tmp/node`，脚本 `scripts/render_math.js` 批量渲染公式）。
- **公式是服务端渲染的**：KaTeX 输出含 MathML，搜索引擎与 AI 读到的是排版好的公式；代码块里的 `$` 与「$5 这类货币」不会误判成公式。
- **图片与相对链接**：文章在 `post/<分类>/x.md`、页面在 `post/<分类>/x/index.html`，深了一层，所以 `build.py` 的 `rewrite_links()` 会重算所有相对路径；`.md` 之间的链接自动转成静态页 URL。
- **旧链接不失效**：首页带一段 JS，把 `#/post/...` 的旧地址转到新地址；短链页 `/go/<slug>/` 改指新 URL。
- **`deploy.py` 仍保留**：它管链接安全与文献锚点，`_sidebar.md` / `docs/README.md` 还是它生成（`validate.py` 要用），但已经不是站点的渲染路径。

**发布验收必须验交互（2026-12-09 立）**：HTTP 200 与正文存在只证明文件取得回来，不证明链接能点。上线后逐项验：① 侧边栏与首页目录里这一篇点进去能到正文；② 正文里的文献上标 / 目录锚点点了能跳到对应位置（`<a href>` 与目标 `id` 对得上）；③ `python3 deploy.py --check` 与 `python3 scripts/validate.py` 都通过。做法：无头浏览器打开线上地址、读渲染后的 DOM 核对，不看状态码就下结论。文献上标由 `deploy.py` 的 `fix_ref_anchors()` 统一改写成 `<h3 id="ref-N">` + `#ref-N`（docsify 自动生成的标题 id 不可预测，实测会给首位数字补 `_`、把 `&` 变成 `amp`），id 不依赖标题文字。这条由上面的机械检查兜住「链接语法与目标存在」，但「实际能点」只能靠这一步眼见为实。

**对外分享用短链页 `/go/<slug>/`（2026-12-10 立）**：docsify 的文章地址是 hash 路由加中文路径，URL 编码后 210 个字符，贴进聊天窗口又长又难读。文章头部标 `<!-- short: slug -->`（同步稿在 `scripts/sync_articles.py` 的 `SHORT` 表登记），`deploy.py` 就生成 `docs/go/<slug>/index.html` 跳转页：`https://carboncmdr.github.io/blog/go/<slug>/`，48 个字符。slug 只允许小写字母、数字与连字符，非法或重名直接报错；文章改名或下线时旧页自动清理（只删带生成标记的页）；标了标记却没生成页，`deploy.py --check` 与 CI 都会红。**发帖、写摘要、群里分享一律用短链**，长链接只在必须精确指向某个锚点时用。

2026-11-11 的旧口径「发布不区分写完没写完」已作废，当日同步过来的 6 篇文章与配图已于 2026-11-13 全部撤下。

## 会话角色边界

- **本项目主工作区停在 `main` 分支的会话是 subLeader**：管本仓库自身——local `main` 只 `fetch` + `merge --ff-only`；从本仓库 main 建删任务 worktree；把活派给 Worker；按全局工作流（分支 → push → PR → CI 合并）合并本仓库的 PR；发本仓库的版；Worker 用完即清。对上级 Agent 项目（social-agent）与其它子项目**只读**——要它们变就走 `agent_call` 找其 Leader，或给对方仓库建 Issue。
- **停在非 `main` 分支 worktree 的会话是 Worker**：只干当前 worktree 的具体活（改脚本、修文章、跑校验、提交 + push 自己的分支 + PR），干完向派它的 Leader 汇报；不碰 local `main`、不建 / 不删 worktree、不合并 PR、不发版。
- **不手改带同步标记的文章**——那些是同步脚本的产出，改了下次同步会被覆盖。要改就改 `social-agent` 里的源文章。
- 角色判据与四类 `dir` 目录见全局 `~/.pi/agent/AGENTS.md`「会话间协作」节与 `~/.pi/agent/docs/agents-registry.md` 第 5 条。

## 本地 clone 的 sparse-checkout（2026-12-12 调整）

本仓库工作区用 **cone 模式**：检入 `docs/`、`scripts/`、`.github/`、`.pi/`、`notes/`、`quant/`、`assets/`、`slides/`、`post/` 与**根目录全部文件**；`ebooks/`（128 MB）与 `papers/`（25 MB）只在 git 历史里，不检出。

重建规则（新 clone 或换机器时跑一次）：

```bash
git sparse-checkout set --cone docs scripts .github .pi notes quant assets slides post
```

**为什么改成这样**：旧规则是逐条白名单（`/docs/*.md`、`/deploy.py`、`/docs/go` …），每新增一个路径都要手动补，漏了就会出 `favicon.svg` 那种事故——`git add` 只打一行 `hint` 就跳过，PR 里少文件，线上 404。改成 cone 模式后，只要新文件落在上面这些路径里，`git add` 不需要 `--sparse`；只有落在 `ebooks` / `papers` 这两个排除目录里的才会被跳过。

## 规则索引

- 本仓库硬约束：`.pi/APPEND_SYSTEM.md`
- 变更记录：`CHANGELOG.md`（版本号以 `VERSION` 为唯一权威）
- 仓库自检：`python3 scripts/validate.py`（CI 跑的就是这个）
- 全局规则：`~/.pi/agent/AGENTS.md`（任何目录都会加载）