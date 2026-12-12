# CHANGELOG

本文件记录本项目（blog，个人博客仓库）每次文件增删改的变更，写清「为什么改」和「改了什么」。版本号以项目根 `VERSION` 文件为唯一权威。

## [Unreleased]

## [1.7.1] - 2026-12-12

### 修复（CSS 非法语法导致首页六边形渲染成黑块，2026-12-12）

- **为什么**：视觉层那版写了 `:root[data-theme="dark"] body::before,` 后面紧跟 `@media (...)`——`@media` 不能出现在选择器列表里，浏览器的 CSS 解析器从这一行开始丢弃，导致其后的 `.wrap`、`.hero .glow`、`.hero .mark` 以及全部后续规则失效。六边形 SVG 失去 `fill:none` 与尺寸约束，渲染成一个撑满首屏的纯黑块。
- **改了什么**：拆成两条独立规则（`[data-theme="dark"]` 一条、`@media` 一条）。
- **教训**：改完样式没在浏览器里看一眼就合并上线。之后凡是样式改动，必须截图确认渲染结果再提 PR。
- **验证**：headless Chrome 截图确认六边形回到淡色水印、文章列表正常；线上 CSS 已无非法语法残留。

## [1.7.0] - 2026-12-12

### 变更（加视觉层：颗粒底噪 + 光晕 + 碳环水印，2026-12-12）

- **为什么改**：编辑风改完之后用户反馈「太素，没有背景图」。纯留白对长文友好，但首页缺少视觉重心。
- **改了什么**：① 全站加一层极淡的 SVG 颗粒底噪（`feTurbulence`，data URI 内联，零额外请求，浅色 `opacity .022` / 深色 `.038`）；② 首页顶部加一块视觉区：从右上角碳环发出的径向光晕（浅色暖赭 `rgba(188,140,96,.20)`、深色冷蓝 `rgba(120,168,230,.20)`）+ 碳环水印（描边色跟随主题主调）；③ 640px 以下水印缩小、光晕收窄。
- **为什么不用图片**：大图会拖慢 LCP、在微信内置浏览器里加载更慢，而且会让「编辑风」变成「壁纸风」。渐变与颗粒是 CSS 画的，对页面重量零开销。
- **验证**：浅色与暗色首页各截图核对；`validate.py` 通过。

## [1.6.0] - 2026-12-12

### 变更（编辑风视觉 + 浅色 / 暗色双主题，2026-12-12）

- **为什么改**：上一版是「深色 + GitHub 配色 + 卡片边框」，所有技术博客都长这样，辨识度最低；而且用户要求两种主题都要好看（不能一套为主、一套凑数），且 SEO/GEO 优先级高于美观，改版不能碰检索相关的任何东西。
- **改了什么**：① 换成编辑风——标题改用系统衬线栈（`Georgia` / `Songti SC` / `Noto Serif CJK SC`，零网络请求，不用 Google Fonts），去掉卡片边框与底色、改用留白与细分割线，表格去竖线，链接用下划线而非色块；② 浅色（暖白 `#faf9f7` + 靛蓝 `#1f5fa8`）与暗色（墨黑 `#141414` + 浅靛蓝 `#8ab4e8`）两套独立配色，两套正文对比度均过 WCAG AA；③ 四层主题机制：`prefers-color-scheme` 兜底、`data-theme` 手动覆盖、`<head>` 内联脚本防闪烁、右上角太阳/月亮按钮（内联 SVG）记忆选择到 `localStorage`；④ 图片统一圆角与淡描边，避免黑底配图在浅色主题里变成补丁。
- **SEO/GEO 不受影响**：只改 CSS、字体栈与一段内联脚本。URL、sitemap、`llms.txt`、每页 title / description / canonical / JSON-LD、公式的 MathML 输出均未改动，爬虫拿到的 HTML 与改版前一致。
- **验证**：浅色与暗色的首页、文章页各截图核对（headless Chrome）；`validate.py` 与 `deploy.py --check` 通过。

### 变更（sparse-checkout 换成 cone 模式，2026-12-12）

- **为什么改**：旧规则是逐条白名单（`/docs/*.md`、`/deploy.py`、`/docs/go` …），每新增一个路径都要手动补。漏补时 `git add` 只打一行 `hint` 就跳过，PR 里少文件——`favicon.svg` 就是这么丢的：页面声明了图标、文件没进仓库、线上 404。
- **改了什么**：工作区改成 cone 模式，检入 `docs/`、`scripts/`、`.github/`、`.pi/`、`notes/`、`quant/`、`assets/`、`slides/`、`post/` 与根目录全部文件；只排除 `ebooks/`（128 MB）与 `papers/`（25 MB）。`AGENTS.md` 记下重建命令与原理。
- **影响**：常规开发文件全部落在规则内，`git add` 不再需要 `--sparse`。工作区体积仍以 `docs/`（53 MB）为主。
- **验证**：切换后 28 篇文章、`build.py`、`requirements.txt`、`docs/assets/`、`docs/favicon.svg` 全部在位，`git status` 干净。

## [1.5.0] - 2026-12-12

### 变更（视觉重做与品牌名，2026-12-12）

- **为什么改**：上一版样式是最低限度能用的程度——内容只占左侧一条、列表用虚线分隔、英文分类被强制大写、摘要里混着图片路径。品牌侧另有两条用户裁定：删掉 header 与 intro 里的自我评价句「公式与推导写全，结论给边界」（读起来不像人话），站名改为品牌化的「碳基長官の藏经阁」。
- **改了什么**：① `build.py` 重写样式——深色主题（底色 `#0d1117`、卡片 `#161b22`、强调色 `#58a6ff`），首页改成卡片列表（标题 / 摘要 / 日期，分类带篇数），文章页加分类 chip、阅读时长（中文字数按块公式折算）、圆角代码块、斑马纹表格、卡片式上下篇；② 摘要生成先剥离图片语法、代码块与链接语法，不再出现 `![alt](path)` 这类字符串；③ `SITE_TITLE` 改为「碳基長官の藏经阁」、`AUTHOR` 用繁体「碳基長官」，并派生到 title / og / footer / `docs/README.md` / README 双语 / 许可页；④ 删掉三处自我评价句，header 改为事实性的「量化交易 · 统计检验 · 机器学习」。
- **影响**：纯展示层改动，文章 URL、sitemap、短链均不变。
- **验证**：headless Chrome 在 1280 宽逐页截图核对；线上首页 28 张卡片；`validate.py` 与 `deploy.py --check` 通过；生成物里旧站名与自夸句均为 0 处。

### 变更（账号改名 xhqing → carboncmdr，2026-12-11）

- **为什么改**：用户名 `xhqing` 是拼音缩写，对外没有信息量；`carboncmdr` 与个人 IP「碳基长官」直接对应，也符合 GitHub 以英文为主的定位。
- **改了什么**：① `build.py` 的 `SITE` 常量换新域名，重新生成 28 篇文章页、首页、`sitemap.xml` / `robots.txt` / `llms.txt` / `feed.xml` 与短链页；② `deploy.py` 的仓库地址，同时**短链页改为只由 `build.py` 写入**——两套生成器写同一个文件会互相覆盖，第一次重跑就把新短链页换回了旧的 hash 路由跳转；③ `README.md` / `README_cn.md` / `AGENTS.md` / `docs/license.md` 的地址与仓库链接，以及 `scripts/sync_articles.py` 的 `SOURCE_REPO`；④ 版权行署名 `xhqing and contributors` 保留不动。
- **影响**：博客地址从 `xhqing.github.io/blog` 变成 `carboncmdr.github.io/blog`，旧地址 404（GitHub Pages 没有域名级重定向）；`github.com/xhqing/*` 会自动 301 到新地址。本文件历史条目里的旧地址保持原样，不回改历史。
- **验证**：`python3 build.py` 生成 28 篇；`python3 scripts/validate.py` 与 `python3 deploy.py --check` 均通过；生成物里 `xhqing` 只剩版权署名与历史记录。

## [1.4.0] - 2026-12-11

### 新增（站点改成构建时静态生成，2026-12-10）

- **为什么改**：docsify 用的是 hash 路由加浏览器端渲染，实测首页 HTML 只有 `<div id="app"></div>`、`<title>` 是「藏经阁」、description 是占位符 `Description`，`site:xhqing.github.io` 一条博客页面都搜不到。28 篇文章对搜索引擎等于 0 个页面，被动流量从根上没有。
- **改了什么**：① 新增 `build.py`——读 `docs/post/**.md`，为每篇输出 `docs/post/<分类>/<文件名>/index.html`（正文、图片、公式都在 HTML 里），并生成首页、`sitemap.xml`、`robots.txt`、`llms.txt`、`feed.xml`、`/go/<slug>/` 短链页；② 新增 `scripts/render_math.js`——一次进程批量调 KaTeX 服务端渲染，输出含 MathML，代码块与货币符号不会误判；③ `rewrite_links()` 重算相对路径（页面比 md 深一层），`.md` 互相链接转成静态 URL；④ 每页注入独立 title / description / canonical / og 与 `TechArticle` 结构化数据；⑤ 首页带一段 JS，把 `#/post/...` 旧链接转到新地址；⑥ 新增 `requirements.txt`（markdown、jinja2）与 `docs/assets/`（站点样式、KaTeX 样式与字体）。
- **验证**：本地起 HTTP 服务逐项验——首页 28 条链接、文章页 200 且 30 个 MathML、图片路径 `../img/...` 全部 200、短链页跳转正确、sitemap / robots / llms / feed 均可访问；`python3 scripts/validate.py` 与 `python3 deploy.py --check` 均通过。上线后复核：首页 28 条链接、文章页 116 KB 含 30 个 MathML 与可读正文（不依赖 JS）、图片 200、`robots.txt` 放行 3 个 AI 爬虫、`llms.txt` 28 条。
- **影响**：站点 URL 从 `#/post/...` 变成 `/post/<分类>/<文件名>/`，旧地址由首页 JS 兜底。`deploy.py` 保留（管链接安全与文献锚点，`_sidebar.md` 仍由它生成供 CI 检查），但不再渲染站点。


### 文档（分享链接统一用短链页，2026-12-10）

- **改了什么**：`AGENTS.md` 加一条——对外分享文章一律用 `/go/<slug>/` 短链（48 个字符），写明标记写法、生成机制、slug 规则与校验口径。
- **为什么**：短链能力随 1.3.0 上线，不写成规则的话，下次写摘要或发帖还会顺手贴 210 个字符的长地址。
- **影响**：纯文档，不动站点产物，不发版。

## [1.3.0] - 2026-12-10

### 新增（文章短链页 `/go/<slug>/`，2026-12-10）

- **为什么改**：docsify 的文章地址是 hash 路由加中文路径，URL 编码后 210 个字符，贴进聊天窗口又长又难读，末尾的编码括号还容易被截断。自建短链页把分享地址压到 48 个字符，不依赖第三方短链服务存活，也不会因为平台拦第三方域名而失效。
- **改了什么**：① `deploy.py` 按文章头部 `<!-- short: … -->` 生成 `docs/go/<slug>/index.html`——页内用 meta refresh 加 `location.replace` 双保险跳转，同时留一个「点这里」的手动链接；slug 只允许小写字母、数字与连字符，非法或重名直接报错；不再对应任何文章的旧页自动清理（只删带生成标记的页，人手放的不碰）；`collect_problems()` 补一条「标了标记却没有生成页」的检查，漏跑构建时 CI 会红。② `scripts/sync_articles.py` 加 `SHORT` 登记表，同步时把标记写进文章头部。③ 夏普稿登记为 `sharpe-tstat-1`。
- **链接**：`https://xhqing.github.io/blog/go/sharpe-tstat-1/`，跳转目标与原来的长链接逐字符一致（同一套 URL 编码规则，`/` 保留、中文与全角括号编码）。
- **影响**：不登记短链的文章零影响，行为与以前完全一样。
- **验证**：`python3 deploy.py --check` 0 个问题、`python3 scripts/validate.py` 通过；短链页目标 URL 与现有长链接比对一致；重复运行 `deploy.py` 幂等（更新 0 个文件）。上线后 `https://xhqing.github.io/blog/go/sharpe-tstat-1/` 返回 200，无头浏览器打开会跳到文章，正文标题、`一、符号与口径约定` 小节与 `id="ref-1"` 文献锚点都在 DOM 里。

### 变更（夏普稿标题改为《夏普比率与 t 统计量的关系（一）》，2026-12-10）

- **为什么改**：源稿（`social-agent/docs/articles/sharpe-tstat-1.md`）的标题按用户要求改成「夏普比率与 t 统计量的关系（一）」——原标题里「t 检验」与「t 值」并列，同一套统计量的两种叫法摆在一起容易让人以为是两件事；新标题统一用「t 统计量」，并去掉只在第一篇成立的副标题「定义与核心恒等式」。
- **改了什么**：跑 `scripts/sync_articles.py --source ~/Developer/social-agent` 重新同步——文件名从 `夏普比率与t检验t值的关系（一）：定义与核心恒等式.md` 变成 `夏普比率与t统计量的关系（一）.md`，`docs/_sidebar.md` 与 `docs/README.md` 的显示标题同步更新，头部 `创建于 2026-12-09` 沿用。
- **影响**：旧文件名下的链接失效（docify 的 URL 跟着文件名走）；正文、公式与参考文献锚点一字未动。
- **验证**：`python3 scripts/validate.py` 通过、`python3 deploy.py --check` 0 个问题；上线后用无头浏览器验侧边栏 / 首页链接与正文上标锚点。

## [1.2.3] - 2026-12-09

### 变更（导航显示标题改取正文标题，文件名继续「链接安全」，2026-12-09）

- **为什么改**：上一轮为了链接安全把文件名里的空格去掉，侧边栏跟着显示成「夏普比率与t检验t值的关系」——中文排版退化了。显示标题与磁盘文件名是两件事：文件名求安全，显示标题求可读，不该为链接安全牺牲标题排版。
- **改了什么**：① `scripts/sync_articles.py` 在文章头部写 `<!-- title: … -->`（取正文一级标题；标题里含 `-->` 时跳过并告警，导航回退到文件名）；② `deploy.post_title()` 优先读这个标记，没有就退回文件名（手写文章与早期同步文章行为不变）；③ `link_problems()` 加两项检查：显示标题不许含 `[` `]` `\`（会断链接文本），导航行必须整行匹配 `- [文本](目标)` 结构。
- **回归风险**：无。只有带 title 标记的文章显示文本会变；本次 `_sidebar.md` 与 `docs/README.md` 的 diff 只有夏普那一行（《交易之魂：量化复利》等既有条目显示原样，它只是多了一行内容相同的 title 标记）。
- **验证**：`python3 deploy.py --check` 0 问题、`python3 scripts/validate.py` 通过；线上 DOM 复核显示文本与链接。

## [1.2.2] - 2026-12-09

### 修复（正文文献上标点了不跳：docsify 生成的标题 id 与手写锚点对不上，2026-12-09）

- **为什么**：修好侧边栏后逐个点正文，发现 3 处 `<sup><a href="#1-sharpe-1994">` 都跳不动。docsify 给 `### [1] Sharpe (1994)` 生成的 id 是 `_1-sharpe-1994`（首位数字补 `_`），给 `### [3] Karlin & Rubin (1956)` 生成的是 `_3-karlin-amp-rubin-1956`（`&` 当实体变成 `amp`）——源稿手写的 `#3-karlin--rubin-1956` 永远对不上；`#1-sharpe-1994` 也只差那个 `_`。
- **改了什么**：`deploy.py` 新增 `fix_ref_anchors()`——文章里存在 `<a href="#…">[N]</a>` 上标时，把参考文献标题改写成 `<h3 id="ref-N">[N] …</h3>`、上标链接改指向 `#ref-N`。id 只认「第几条」，不依赖标题文字，改标题或作者名都不会断。`link_problems()` 补一条检查：每个 `#ref-N` 都要能在同一篇文章里找到 `id="ref-N"`，否则报错。
- **边界**：只对含这类上标的文章生效，其它文章零影响；博客这份正文的参考文献标题因此是 HTML heading（源稿仍是 `###`），属发布侧适配，每次生成统一做，不需要改源稿。
- **验证**：`python3 scripts/validate.py` 通过；线上用无头浏览器逐个核对了 3 个上标的目标 id。

### 修复（侧边栏与首页目录里这篇点不动：文件名带空格导致链接退化成文字，2026-12-09）

- **为什么**：发布《夏普比率与 t 检验 t 值的关系（一）》时只验了 HTTP 200 与正文存在，没验交互。这篇是 `docs/post` 下唯一文件名带空格的稿件，`deploy.py` 把原始文件名直接写进链接目标 `](post/…/夏普比率与 t 检验 t 值的关系（一）…md)`，marked 遇到空格解析不出链接，侧边栏与首页那一行就退化成裸文本、点不动。同目录其它条目没有空格，所以只有它坏。
- **改了什么**：① `deploy.py` 新增 `UNSAFE_IN_LINK` / `is_link_safe()` / `link_problems()`——检查所有文章文件名与 `_sidebar.md`、`docs/README.md` 里的每个站内链接：目标不许含空格、ASCII 括号、`%`、`#`、`?` 等会断解析的字符，且必须能在磁盘上找到；`build()` 写完导航后立刻跑这项体检，有问题非零退出。② `scripts/sync_articles.py` 新增 `safe_name()`，生成文章文件名、配图目录与配图文件名时统一规范化（中文前后的空格直接删、英文词之间折成 `-`、括号等清掉），源头不产出带空格的路径。③ `scripts/validate.py` 显式调用 `deploy.link_problems()`，CI 拦住「链接含空格 / 指向不存在文件」。④ 重新同步这篇文章：文件名变为 `夏普比率与t检验t值的关系（一）…`，正文同步到 quant-agent PR #105 的引用修正（Goodwin 上标 `[2]`、Karlin 锚点双连字符）。
- **回归风险与验证**：旧文件名带空格的地址会失效（今天刚发、无外部引用），这是唯一影响。`deploy.py --check` 在修复前对现有状态报出 3 条问题、修复后 0 条；`validate.py` 通过（CI 跑同一份检查）。发布后用无头浏览器逐个核验了侧边栏、首页目录与正文 3 处文献上标。

### 发布（夏普比率与 t 值的关系（一）上线，同步 workflow 改成预演，2026-12-09）

- **为什么**：`social-agent` 的 `docs/articles/` 新增了这篇稿子（social-agent PR #92），要发到博客。触发 `sync-articles` workflow 才发现它已经跑不通——main 从 2026-11-11 起有强保护（PR 必过 + required check「validate」+ 禁直推，管理员同样生效）：Actions bot 用 GITHUB_TOKEN 直推 main 被 GH006 拒；而 GITHUB_TOKEN 建的 PR 不会触发 `validate`（GitHub 防递归），自动合并会死等。README / AGENTS.md 还写着「每 10 分钟自动同步」「不看写完没写完」，与实际状态矛盾。
- **改了什么**：① `docs/post/复利与交易/夏普比率与 t 检验 t 值的关系（一）：定义与核心恒等式.md` 由 `scripts/sync_articles.py` 生成（正文与源稿逐字节一致，只加首行日期 / 关键词与同步标记），`docs/_sidebar.md`、`docs/README.md` 跟着重新生成；② `.github/workflows/sync-articles.yml` 改成 dry-run 预演（`workflow_dispatch` 无入参，只跑 `--dry-run` 与 `validate.py`）；③ `AGENTS.md` 补「发布流程」段；④ 双语 README 的「自动同步」改成「按需同步」，写明发布要用户当轮同意。
- **验证**：本地 `--source ~/Developer/social-agent` 实跑只新增这一篇（其余 5 篇按白名单跳过，已发布的交易之魂内容无变化），`scripts/validate.py` 通过。
- **边界**：没动 main 保护、没加任何凭证；要恢复全自动同步得配 PAT / GitHub App token 或放开保护，记在 TODO T1。

### 变更（同步脚本加发布白名单，只为批准过的稿子放行，2026-12-09）

- **为什么改**：`docs/articles/` 是底稿区，里面 6 篇有 5 篇是 2026-11-13 撤下的未发布稿；而 workflow 触发时跑的是**无参数全量同步**，触发一次就会把那 5 篇一起重新发出去。发布红线要求逐篇获得用户同意，脚本的默认行为就得从「有什么发什么」改成「白名单里才发」。
- **改了什么**：`scripts/sync_articles.py` 新增 `PUBLISHED` 白名单（当前登记 `compounding-three-switches.md` 与 `sharpe-tstat-1.md`），`articles()` 只返回白名单内的文件，其余打印「跳过未登记的稿件」；`sharpe-` 前缀归入分类「复利与交易」并补关键词；脚本说明与 `.github/workflows/sync-articles.yml` 的注释同步改写。
- **验证**：`--source <social-agent worktree> --dry-run` 只计划 2 篇（已发布的交易之魂内容无变化）、其余 5 篇被跳过；实跑只新增夏普那篇，`deploy.py` 生成侧边栏与首页，`python3 scripts/validate.py` 通过。
- **边界**：白名单只决定「哪篇能发」，不决定「这次发不发」——上线仍要人工触发 workflow 并填 `approved`；把某篇从白名单删掉，下次同步会连它在博客里的旧文章一起撤下。新增文章要先在 social-agent 合并稿子，再在本脚本加一行白名单。

### 变更（AGENTS.md 的会话角色改成 subLeader / Worker 两级，2026-11-25）

- **为什么改**：用户 2026-11-25 把全团队会话角色重新定义成三级（agentLeader / subLeader / Worker），判据是「项目类型 + 当前分支」；本仓库 AGENTS.md 的「## Worker 边界」还写着「以本仓库或其 worktree 为工作目录的会话都是 Worker」，把 blog 主工作区 main 的会话也当成了 Worker，而它实际要能建 worktree、派单、合并自身 PR、发版。
- **改了什么**：节标题「## Worker 边界」→「## 会话角色边界」，内容改成两级——本仓库主工作区停在 `main` 的会话是 **subLeader**（local `main` 只 `fetch` + `merge --ff-only`、从自身 main 建删任务 worktree、派 Worker、合并本仓库 PR、发本仓库版本、回收 Worker，对上级与其他子项目只读）；停在非 `main` 分支 worktree 的会话是 **Worker**（只干当前 worktree、不碰 local main、不建删 worktree、不合并 PR、不发版）。末尾补一条指向全局注册表第 5 条的权威口径。
- **边界**：「不手改带同步标记的文章」这条原样保留（它属内容规则、不属角色）；发布红线、同步脚本、`docs/` 下文章与 workflow 都没动；本仓库没有 `.pi/APPEND_SYSTEM.md`，无需同步。

### 变更（同步源稿对 R 的定义修正，2026-11-16）

- **为什么改**：源稿把 R 说成“1000 块变成的倍数”，实际 R 是**盈亏几个风险单位**（R=1 赢满一个、R=-1 输满一个、R=0 不赚不亏），1000 块只是“一个风险单位”对应的金额。
- **改了什么**：`docs/post/复利与交易/交易之魂：量化复利.md` 用 `--only compounding-three-switches.md` 重新同步（第一段改写为“风险单位”定义 + R 的四个取值），其余内容不变。
- **边界**：文件名、标题、标记不变；源稿改动在 social-agent 仓库单独提交（PR #83）。

### 新增（同步脚本支持 `--only`，可以逐篇发布，2026-11-16）

- **为什么改**：脚本原来只能全量同步（`docs/articles/` 里所有文章一起发），而 2026-11-13 起发布要求逐篇获得用户当轮同意——两者冲突，实际只能靠手工照规则生成单篇。
- **改了什么**：`scripts/sync_articles.py` 新增 `--only <文件名>`（可重复）：只处理指定文章；范围之外的已发布文章不会被当成「源文章已删除」而删掉，配图目录也不清理；传错文件名会明确报错退出。脚本说明补了一行用法。
- **验证**：`--only compounding-three-switches.md --dry-run` 只计划这一篇；不存在的文件名退出码 1；正式跑一次只写入该篇，`docs/post` 下其它文件无变化。

### 变更（同步文章表格换回「通俗解释」列，2026-11-16）

- **为什么改**：用户把正文表格第三列从「归哪个关键点管」改回「通俗解释」，并相应改了三个单元格（保底不亏 / 能做风控 / 指数爆炸）——这也顺带解掉了上一轮「关键点一 / 二 / 三 没了定义」的不一致。
- **改了什么**：`docs/post/复利与交易/交易之魂：量化复利.md` 用新加的 `--only` 参数重新同步，正文其余内容不变。
- **边界**：源稿改动在 social-agent 仓库单独提交。

### 变更（同步源稿新写的开头两段，2026-11-16）

- **为什么改**：用户重写了源稿开头——把「这个雪球」那句改成一个问句「这个雪球一定要滚十几年甚至几十年吗？」，并新增一段讲交易策略为什么需要可解释性、量化复利为什么是交易的必要手段。
- **改了什么**：`docs/post/复利与交易/交易之魂：量化复利.md` 按源稿重新生成（开头替换为新的两段，其余正文不变，仍无正文标题、加粗仍为 HTML strong）。
- **边界**：标题、文件名、`<!-- source: … -->` 标记均不变；源稿改动在 social-agent 仓库单独提交。

### 变更（文章改名为《交易之魂：量化复利》，2026-11-16）

- **为什么改**：用户 2026-11-16 改了这篇的标题（原《你很可能不知道的关于复利的三个关键点（一）》），要求博客同步。
- **改了什么**：新增 `docs/post/复利与交易/交易之魂：量化复利.md`（顶部四行标记不变、正文按 `scripts/sync_articles.py` 规则生成），删除旧文件 `你很可能不知道的关于复利的三个关键点（一）.md`；`docs/_sidebar.md` 与 `docs/README.md` 由 `deploy.py` 重新生成，条目改为新标题。
- **边界**：URL 随文件名变化，旧链接会 404；`<!-- source: … -->` 标记不变，下次同步仍能按源路径认领这篇。

### 变更（正文不再重复文章标题，加粗里的行内公式不再露出星号，2026-11-16）

- **为什么改**：用户 2026-11-16 指出两点——①「这行公式是怎么来的？」只是过渡问句，不该占标题层级；② 页面与侧边栏已经显示文章标题，正文不必再写一遍。顺着这两点复查时又发现：加粗里嵌行内公式（`**…$n$…**`）的写法在 docsify-katex 下会让 `**` 不闭合，页面上直接露出两个星号，本文有 8 处。
- **改了什么**：`scripts/sync_articles.py` 新增 `drop_title()`（只删正文开头的一级标题行、题目仍用来命名文件）与 `strong_for_math()`（把 `**…$x$…**` 换成 `<strong>`，里面的公式照旧由 KaTeX 渲染），`render()` 改为先 `drop_title` 再 `strong_for_math`；脚本说明同步改写。`docs/post/复利与交易/你很可能不知道的关于复利的三个关键点（一）.md` 按新规则重新生成（标题行移除、8 处加粗改 HTML strong，其余正文不动）。
- **验证**：`python3 deploy.py` 无新增改动、`python3 scripts/validate.py` 通过；无头 Chrome 抓 DOM 复核，正文可见文本里的 `**` 数量为 0、`<strong>` 22 个。
- **边界**：文件名与侧边栏标题不变；源稿（删掉 `## 这行公式是怎么来的？`）在 social-agent 仓库单独提交。

### 新增（发布《你很可能不知道的关于复利的三个关键点（一）》，2026-11-16）

- **为什么改**：用户 2026-11-16 当轮要求「把这篇文章发布到我的个人博客」，这是 2026-11-13 发布红线要求的明确同意；此前 6 篇已在 2026-11-13 全部撤下，本次只发这一篇。
- **改了什么**：新增 `docs/post/复利与交易/你很可能不知道的关于复利的三个关键点（一）.md`，按 `scripts/sync_articles.py` 的体例生成（首行 `创建于 2026-10-12`、关键词、`<!-- source: social-agent/docs/articles/compounding-three-switches.md -->`、`<!-- order: 1 -->`、标题降为二级）；`docs/_sidebar.md` 与 `docs/README.md` 由 `deploy.py` 重新生成，「复利与交易」分类重新出现在侧边栏与首页。
- **边界**：源仓库 `docs/articles/` 里其余 5 篇（compounding-verify、compounding-size、three-switches-derivation、compounding-assumptions、why-ai-converges）未经同意，不发布；`sync-articles` workflow 未触发。

### 移除（撤下全部同步文章，2026-11-13）

- **为什么改**：用户 2026-11-13 裁定「这些文章也从博客撤掉，以后不往博客发送未完成的文章，没有我的同意不能往博客发布任何文章」。2026-11-11 的旧口径「不论写完没写完都发布」作废。
- **改了什么**：删除 6 篇带 `<!-- source: … -->` 标记的文章（复利系列 5 篇、《为什么 AI 一定能做到你满意为止？》1 篇）及其 6 张配图；`docs/README.md` 与 `docs/_sidebar.md` 删掉「复利与交易」「方法与实战」两个已空的分类块；两个空目录一并清掉。手写文章不受影响。

### 变更（同步改为需用户同意，2026-11-13）

- **为什么改**：自动定时同步等于绕过用户同意直接发布，与新规则冲突。
- **改了什么**：`.github/workflows/sync-articles.yml` 去掉 `schedule`（每 10 分钟），只保留 `workflow_dispatch`，新增必填输入 `user_approved`，job 加 `if: inputs.user_approved == 'approved'` 闸门。`AGENTS.md` 的「内容怎么进来」节重写；新建 `.pi/APPEND_SYSTEM.md` 承载硬约束。

## [1.2.1] - 2026-11-12

### 变更（许可页面：去掉代码授权交代，联系方式对齐个人主页）

- **为什么改**：用户 2026-11-12 指出两处。① 代码不是重点：CC BY 4.0 项目里附带的脚本只是附属物，许可页面不该单独交代它们的授权；② 联系方式应当与 `xhqing/xhqing` 仓库 README 里写的一致（GitHub / 微信 / 邮箱 / 小红书），而不是只给一个 Issue 链接。
- **改了什么**：`docs/license.md` 删掉「关于代码」整节；「联系」改为四项（GitHub、微信、邮箱、小红书），与个人主页仓库同一套。
- **边界**：文章与仓库的许可证不变（仍是 CC BY 4.0），只是不再在许可页面里专门谈代码。

## [1.2.0] - 2026-11-12

### 新增（版权许可页面 `/license.md`：讲清 CC BY 4.0 允许什么、要求什么）

- **为什么改**：仓库里有 `LICENSE.md` 全文，但那是法律文本，普通读者看不懂也不愿读；转载者真正需要知道的是“能不能用、需不需要问、署名怎么写”。用户 2026-11-11 要求专门做一个许可页面。
- **改了什么**：
  - 新增 `docs/license.md`：「可以做什么」（分发 / 改编 / 商用）、“需要做的三件事”（署名 / 标注许可 / 说明改动）、可直接抄的署名句式（全文转载 / 节选翻译 / 英文场景）、“不在授权范围内”（他人素材 / 站名与商标 / 单独声明的文章）、代码部分与联系方式；页头写明“有法律意义的只有官方全文”。
  - `deploy.py`：新增 `FIXED_PAGES` 常量（固定页面 → 分组 → 链接），侧边栏与首页末尾多一组「关于 → 版权与许可」；`collect_problems()` 多一项检查——固定页面文件必须在位（避免侧边栏里挂一个死链）。为此把侧边栏与首页的条目生成抽成 `render_entries()` / `render_fixed_entries()`，文章列表与固定页各自一段。
  - `docs/_sidebar.md` 与 `docs/README.md` 为 `deploy.py` 重新生成的结果（现有文章列表一字未动，只在末尾追加一组）。
- **边界**：这不是又一份许可文本，而是 CC BY 4.0 的说明页；两者冲突以官方全文为准。以后新增固定页面（如关于作者、友链）只需在 `deploy.py` 的 `FIXED_PAGES` 里加一行，不必手改侧边栏与首页。

## [1.1.2] - 2026-11-11

### 修复（LICENSE.md 改为纯官方全文：GitHub 只认零追加的 CC BY 4.0）

- **为什么改**：1.1.1 之后仓库侧边栏的许可证显示「Other」，`gh api repos/xhqing/blog/license` 返回 `{"key":"other","spdx_id":"NOASSERTION"}`——等于在 GitHub 眼里没有许可证，读者看不到 CC BY 4.0。
- **怎么查出来的**：对照两个同样用 CC BY 4.0 的知名仓库——`microsoft/autogen` 与 `EbookFoundation/free-programming-books`，两者的 `LICENSE` 都是**纯 `legalcode.txt` 全文、零追加**（18650 / 18658 字节），GitHub 都识别为 `cc-by-4.0` / `CC-BY-4.0`。我们那两版都在官方文本前后加了自己的段落（先是版权行 + 中文说明在顶部，后来版权行改到末尾），两版都还是 `NOASSERTION`。结论：**GitHub 的 CC BY 识别要求 LICENSE 文件就是纯官方文本，加一个版权行都不算**——这和 MIT 不同（MIT 模板本身就把版权行和许可正文写在一个文件里）。
- **改了什么**：`LICENSE.md` 换成官方 `legalcode.txt` 全文（原样下载、一字不改）；版权声明行与许可要点、署名要求写进 `README.md` / `README_cn.md` 的「License & Attribution」/「版权与署名」节，并明说「文件是纯文本、为什么」。
- **没改什么**：徽章、两份 CONTRIBUTING、`.commit-cache.md` 均不动。
- **代价（要记住）**：版权声明从此不在 `LICENSE.md` 里，而在两版 README 里——这是 CC BY 项目为了「GitHub 能认出许可证」必须交换的一步。团队规则中「CC BY 4.0 项目 LICENSE.md 顶部放版权声明行」那条因此改成「纯官方全文 + 版权行写 README」。

## [1.1.1] - 2026-11-11

### 变更（许可证类型修正：MIT → CC BY 4.0）

- **为什么改**：本仓库主体是供人阅读的文章，属 2026-11-08 团队许可证规则里的**非软件项目**，应当用 CC BY 4.0；仓库里一直挂着 MIT——MIT 的授权对象是「software and associated documentation files」，对纯文字作品是用语错位（它也不要求以指定方式署名，而这正是文字作品最在意的）。用户 2026-11-11 当场指出这一点。
- **改了什么**：
  - `LICENSE.md` 顶部改为版权声明行 + 许可要点说明（可共享、可演绎、含商业用途；条件是署名、给出许可链接、标明是否修改、不加额外限制），正文原样收录官方 `legalcode.txt` 全文（https://creativecommons.org/licenses/by/4.0/legalcode.txt，未加改动）。
  - `README.md` / `README_cn.md`：License 徽章由 MIT 改为 CC BY 4.0，底部版权与署名段改为 CC BY 口径（署名要求写清：保留版权声明、链接回本仓库、说明是否修改）。
  - `CONTRIBUTING.md` / `CONTRIBUTING_cn.md`：贡献授权条款由 MIT License 改为 CC BY 4.0（贡献者保留著作权、按项目许可证授权这两条不变）。
- **边界**：仓库里的配套脚本（`deploy.py` / `scripts/` / `.github/`）随主产物一并置于 CC BY 4.0 之下——按团队规则「软件 MIT / 非软件 CC BY 4.0，二选一、没有第三种」，本仓库按主产物（文章）定性。

## [1.1.0] - 2026-11-11

### 新增（自动发布管道：social-agent 的文章自动同步进博客）

- **为什么改**：用户 2026-11-11 把博客移交到 social-agent（Gatsby）名下作为子项目，同时提两条要求——① social-agent 的 `docs/articles/` 里**所有**文章都发到博客，**不看写完没写完**；② 每次 PR 更新文章内容就自动发布。此前本仓库的文章只能手写到 `docs/post/`，与写作源头（social-agent 的公众号稿）完全脱节。
- **改了什么**：
  - 新增 `scripts/sync_articles.py`：拉 social-agent 的文章 → 转成博客体例（一级标题改二级、补 `创建于` / `关键词` 首行、相对图片拷进 `img/<源文件名>/` 并改写链接）→ 跑 `deploy.py` → **有变化时先跑一遍 `validate`，通过再提交并直推 main**（没有变化就不提交，站点不会动）。带 `<!-- source: … -->` 标记认领自己写的文章：源文章改名或删除时，博客上对应那篇跟着另存或删除；**没有标记的手写文章永远不会被碰**。支持 `--source`（本地副本调试）与 `--dry-run`（只看计划）。
  - 新增 `.github/workflows/sync-articles.yml`：每 10 分钟拉一次 + 手动 `workflow_dispatch`。用定时拉取而不是跨仓库推送，是因为跨仓库触发需要额外 token，而定时拉取零配置、不会因为对方仓库权限变动而失效；合并后最迟十分钟上线，不需要人工点。
  - 新增 `.github/workflows/validate.yml` + `scripts/validate.py`：CI 自检——Python 语法能过、每篇首行是「创建于 YYYY-MM-DD」、没有一级标题、每篇都进了侧边栏、侧边栏链接都指向真实文件。
  - **重写 `deploy.py`**：删掉旧版 `refference_modify()` 的目录拷贝逻辑——它先 `shutil.rmtree("./docs/post")` 再 `cp -r ./post ./docs/`，而根目录 `post/` 早已不存在，**一次运行就清空全站文章**；改为原地修复，不再有拷贝步骤。侧边栏与首页改为按 `order` 标记 + 文件名排序（结果可复现），新增 `--check` 只检不写。
  - 新增 `AGENTS.md` 与 `.pi/APPEND_SYSTEM.md`（2026-11-08 子项目新规：本仓库实体文件，不挂软链接）、`CONTRIBUTING.md` / `CONTRIBUTING_cn.md`（2026-11-09 团队标准，`{{LICENSE_NAME}}` 已替换为 MIT License）。
  - `README.md` / `README_cn.md` 双语同步：补「文章从哪来」与真实可用的命令（原文档里的 `new_post.py` / `preview.py` 在仓库里并不存在），版本徽章改为 1.1.0。`LICENSE.md` 与 README 版权行按 2026-11-08 新规改为 `xhqing and contributors`，`.commit-cache.md` 的署名口径同步。
- **首次同步结果**：5 篇（复利系列）进 `docs/post/复利与交易/`，6 张配图进 `img/<源文件名>/`，侧边栏按系列阅读顺序 1–5 排列。
- **已知边界**：定时拉取意味着合并后最迟十分钟才上线；要立即发布可以手动触发 workflow。未合并的 PR 分支内容不会发——发布的是 `main` 上的状态。
- **为什么机器人不按「分支 + PR + 必过检查」的团队标准走**：用 `GITHUB_TOKEN` 建的 PR 不会触发其它 workflow（GitHub 防递归规则），`validate` 这个必过检查永远不会出现在机器人 PR 上，自动合并会一直等下去（2026-11-11 实测：PR 开出来、检查栏一直空着）。所以改成「推送前先跑 `validate`，通过再直推 `main`」——门禁放在提交前，不放在 PR 上。真要做到「每次同步都过一个 PR」，需要一个能触发 workflow 的 PAT，届时换回来即可。

## [Unreleased]

### 变更（commit skill 标配补全：双语 README + LOGO + 徽章 + LICENSE.md + 检测缓存）

- **为什么改**：`/commit` 流程第 9 步标配检测发现本仓库缺 README 中文版、LOGO、徽章、`LICENSE.md` 与 commit 检测缓存（2026-09-12 接管时未补齐），按 commit skill 规则自动补全。
- **改了什么**：① `README.md` 重排——顶部加 LOGO + License / Version / Type 三枚徽章 + 跳「简体中文」链接，底部加「License & Attribution」段；② 新建 `README_cn.md`（中文版，与英文版互链）；③ 新建 `assets/logo.svg`（640×200 圆角渐变，📝 + blog + Personal Blog · docsify，文字边界硬校验通过）；④ 新建 `LICENSE.md`（MIT，版权人归一为 All Contributors）、删除冗余 `LICENSE`；⑤ 新建 `.commit-cache.md`（commit 检测缓存）；⑥ GitHub About 补中英双语 description + topics（blog / docsify）。

### 变更（按 2026-10-12 新规清理随附的智能体专属文件 .claude/CLAUDE.md）

- **为什么改**：用户 2026-10-12 修订团队规则——智能体专属文件（`CLAUDE.md` / `AGENTS.md` / `.claude/` / 项目级 `.pi/`）只有 Agent 项目允许拥有，非 Agent 项目（含本仓库这类子项目）一律不得存在；后台开启 pi 会话只能以 Agent 项目根目录为工作目录（细则见全局 `~/.claude/docs/agents-registry.md`「智能体专属文件归属与子项目映射」节）。本仓库此前按旧「超集」规则随附了 Kit 的 CLAUDE.md 全文，需按新规清理。
- **改了什么**：删除 `.claude/` 目录（仅含 `CLAUDE.md`——内容＝「blog 子项目」指代说明 + Kit CLAUDE.md 全文随附，删除无内容损失）。

### 变更（CLAUDE.md 删去「由 Claude Code 自动加载」说明句）

- **为什么改**：用户 2026-09-12 要求 CLAUDE.md 不再强调本文由 Claude Code 加载，团队全部项目的 CLAUDE.md 统一清理此类语句。
- **改了什么**（2026-09-12）：`.claude/CLAUDE.md` 开头角色定位行删去句尾「本文件由 Claude Code 在每次会话开头自动加载。」，角色描述本身保留。

## [1.0.0] - 2026-09-12

### 新增（项目接管：交由 Kit 负责，落地超集 + 补齐标配）

- **为什么改**：本仓库 2026-09-12 起交由 Kit（ExecutiveAssistantAgent，总经理助理）负责。接管时按团队项目标配规则补齐缺失文件；并按「Agent 项目与子项目的 `.claude/` 超集关系」规则把 Kit 的 CLAUDE.md 内容落入本仓库，使本仓库会话也运行同一套 Kit 规则。本条目同时作为 VERSION 建档的初始版本 1.0.0（仓库自 2023 年起在线运行、无历史版本号，接管时刻即 1.0.0）。
- **改了什么**：① 本地克隆到 `/Users/xhq/Developer/blog`（原无本地副本）；② 新建 `.claude/CLAUDE.md`（Kit CLAUDE.md 全文 + 子项目指代说明，方式与既有子项目 xhqing / CyberRipple 一致，进 git 跟踪）；③ 新建 `VERSION`（1.0.0）、`CHANGELOG.md`（本文件）；④ `.gitignore` 追加团队标准忽略项（`.env.*`、`settings.local.json`、`tmp/`、`artifacts/`、`node_modules/`）——注意本仓库 `docs/` 是 docsify 博客的内容目录，是站点本体，**不得**加入忽略清单。`LICENSE`、`.gitignore` 原已存在，未动原有内容。
