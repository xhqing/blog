# TODO

活跃待办。做完移入 `TODO-archive.md`，编号不复用。紧急度：🔴 不修会直接出错 / 🟠 边界情况出错 / 🟡 文档与卫生 / 🟢 计划类功能。

## 🟡 黄色

- [ ] **T1**（记录：2026-12-09 14:48）恢复同步自动化。现在 `.github/workflows/sync-articles.yml` 只能 dry-run，发布得人工走 PR——原因是 main 有强保护，Actions bot 用 GITHUB_TOKEN 既不能直推，它建的 PR 也不触发 `validate`。两条路：① 在仓库 secret 里配 PAT / GitHub App token，让 bot 的 PR 能触发 CI 并自动合并；② 调整 main 规则给 Actions 例外。两条都涉及凭证或保护强度，等用户定。
