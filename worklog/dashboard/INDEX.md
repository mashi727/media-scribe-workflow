---
type: worklog-theme-index
theme: dashboard
---

# WORKLOG dashboard — 索引

レオケ会員ダッシュボード（dash-platform / Cloudflare Workers + D1 + R2 + PWA）のアプリUI・運用。
配管（収録→転写→公開）は [transcription](../transcription/) を参照。

- [2026-12-07](2026-12-07.md) — **SoT 一元化**: ダッシュボード立ち上げ手順の正準を dash-platform へ集約。別リポジトリ `ensemble-dashboard-workflow` を dash-platform `docs/`（新規 `ensemble-dashboard.md` 通し SOP＋`pad/concept.*`、README リンク）へ**追加統合**し `bd792dc`（push `49f7e6b..bd792dc`）、旧リポジトリは **tombstone 化 `1b44e8a`＋GitHub archive**（read-only・可逆）で退役。統合は named 4 ファイルのみ・dash-platform の既存 WIP は未コミットのまま温存。旧 `ensembles/*.yaml` は退役リポジトリ履歴に残置（ユーザー選択）。force push せず rebase 取り込み。meg リポジトリの git は sandbox 無効が必要（`~/.ssh` read-deny・`.git` write-allow 外）
- [2026-12-05](2026-12-05.md) — 全体像マップ改修（日付列=練習会の統合記録／曲名非クリック・番号バッジ(1-1)=曲ジャンプ）、予定・資料バグ修正（資料が出ない）。**永続YouTubeプレイヤー（インライン→自動フロート）を実装したがユーザー判断で撤回**し、時刻▶を `youtu.be?t=` リンク化。**曲ビューのR01等が2回表示される重複を根本修正**（`build_leok.py` の章抽出が入れ子見出しを二重計上→`covered_until` でスキップ、全マニフェスト再発行、ミスティ12→6章）。LEOKビルドツールをリポジトリに追加。会員のPCログイン問い合わせ（LINE新端末通知）対応。commits `1578a80`/`fde738b`/`2afdb46`/`49f7e6b`・現行Worker `f42c5545`
- [2026-12-01](2026-12-01.md) — 配布資料PDFをアプリ内PDFビューアに作り替え。standalone PWA で戻れない問題を全画面オーバーレイ＋`history` 連携で解消／iOS の iframe 埋め込みPDF制約を回避するため **pdf.js を自己ホスト（遅延読込）で canvas 描画**し拡大対応／ピンチの拡大中心を**重心固定**に／ヘッダを記録リーダー（`--leok-navy` オレンジ＋「閉じる ✕」）に統一。本番 deploy×4（現行 `a7d0e546`）・`main` push（`65d301e..b49c584`）
