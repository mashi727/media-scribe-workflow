---
type: worklog-theme-index
theme: release
---

# Worklog — release

リポジトリの出荷運用（git/PR）。相乗りブランチのテーマ別 PR 分割、マージ、ブランチ後片付け、
独立ブランチへの main 取り込みと PR 化。内容そのもの（transcription / cli-encode 等）は各テーマを参照。

## 2026
- [[2026-12-09]] — 相乗りの `vce-split-drop-excluded`（17 commits）を**4テーマのクリーン PR へ分割**（元ブランチを触らず main から cherry-pick→4本統合がバイト一致する**無損失検証**）→ #1(VCE)→#2(transcribe-srt)→#3(話者識別)→#4(worklog) を merge-commit で順にマージ→**5ブランチを origin＋ローカル削除**して片付け。現状を HTML アーティファクトで可視化、README(main) にレビュー中覚書を一時追加→全マージ後撤去（`a39e75c`→`8a9555b`）。放置の `claude/msw-web-server`（Web 陶器雛形）に **main をマージ取り込み**（`5eb44ea`・CLAUDE.md 1行競合を両立解決）し **PR #5** を作成（open）。ハマり: サンドボックス内 `git fetch` が SSH 不可で**黙殺失敗**しローカルが古いまま→以後ネットワーク系は sandbox 外。main `8a9555b`
