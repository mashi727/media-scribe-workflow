---
type: worklog-index
---

# Worklog Index

## テーマ
- [release](release/) — 最終 2026-12-09 — リポジトリ出荷運用（git/PR）。12/9: 相乗りの `vce-split-drop-excluded`(17 commits)を**4テーマのクリーン PR へ分割**(元ブランチを触らず main から cherry-pick→4本統合がバイト一致する無損失検証)→#1(VCE)/#2(transcribe-srt)/#3(話者識別)/#4(worklog)を merge-commit で順マージ→**5ブランチ削除**で片付け。現状を HTML アーティファクトで可視化、README(main)にレビュー中覚書を一時追加→全マージ後撤去(`a39e75c`→`8a9555b`)。放置の `claude/msw-web-server`(Web 陶器雛形)に **main 取り込み**(`5eb44ea`)し **PR #5** 作成(open)。ハマり: sandbox 内 `git fetch` が SSH 不可で黙殺失敗→以後ネットワーク系は sandbox 外。main `8a9555b`
- [dashboard](dashboard/) — 最終 2026-12-07 — レオケ会員ダッシュボード（dash-platform / Cloudflare PWA）のアプリUI・運用。12/7: **SoT 一元化** — 立ち上げ手順の正準を dash-platform へ集約。`ensemble-dashboard-workflow` を dash-platform `docs/`（新規通し SOP `ensemble-dashboard.md`＋`pad/concept.*`・README リンク）へ追加統合 `bd792dc`、旧リポジトリは tombstone `1b44e8a`＋GitHub archive（可逆）で退役。named 4 ファイルのみ統合・既存 WIP 温存、旧 YAML は退役 repo 履歴に残置。12/5: 全体像マップ改修（日付列=練習会の統合記録／番号バッジ(1-1)=曲ジャンプ・曲名は非クリック）、予定・資料バグ修正、**永続YTプレイヤーを実装→ユーザー判断で撤回**し時刻▶を `youtu.be?t=` リンク化、**曲ビューの重複を根本修正**（`build_leok.py` 章抽出の入れ子二重計上→`covered_until`・全マニフェスト再発行・ミスティ12→6章）、LEOKビルドツールをコミット、会員のPCログイン問い合わせ(LINE新端末通知)対応。commits `1578a80`/`fde738b`/`2afdb46`/`49f7e6b`・現行Worker `f42c5545`。12/1: 配布資料PDFをアプリ内pdf.jsビューアへ（iframe制約回避・重心ピンチ・記録リーダー体裁）。配管は [transcription](transcription/) を参照
- [av-sync](av-sync/) — 最終 2026-09-07 — 別録りL/R音声と映像の同期ツールチェーン（相互相関・ドリフト補正・全域整合検証・rehearsal-sync）。9/7に TC 同期（`sync.method: tc`）を実装：RODE Wireless Pro の BWF `bext.TimeReference` で構造化＋相関1回でカメラの定常 skew を校正、L↔R は TC 差で確定。依存ゼロの `tc-offset` 新規。実測 skew +129.8s／L↔R 一致 0.2ms／全域 ±0.4ms（`d1ca4e3` 未push）
- [cli-encode](cli-encode/) — 最終 2026-11-30 — 2026-11-29 合同練習をリモート Zeus(WSL2/RTX3080 Laptop)で全通し。vce-encode に nvenc＋`-hwaccel cuda`。cq18 が本素材(ノイズ多いアクションカム)で16Mbps=18GBと過大→**cq28(-q3)で焼込版4.4GB**。置き場 E: が劣化USBで BSOD `0x154`(bad block/IOリトライ)→全データ内蔵 D:(NVMe)退避。SRTは dg 採用(whisper退化)。NVIDIAドライバ 580.92→621.40。push済 `7e7047d`/`cbddcc3`/`aeb0457`（9/7: CLI集約・chaptr単一ソース化・`static_ffmpeg`根因特定）
- [transcription](transcription/) — 最終 2026-12-09 — 一次収録→原本の凍結→多エンジン転写→リハーサル記録PDF→ダッシュボード公開までの配管。一次資料は words.json+meta.json、SRT は派生。12/9: **話者識別バイクオフ**を設計凍結(FROZEN/pre-registration)→配管雛形→**§7統計・集約層**(micro-avg・bootstrap CI・符号検定・IAA ノイズ床・§0 verdict)まで実装 push(`2664760`/`4b3b457`/`f164bf4`)。波形のみで「指揮者か否かを取りこぼさない」構成を自分の素材の実測で選ぶ(`docs/diarization-bakeoff.md`＋`eval/diar/`)。**実モデルラッパは Zeus 実行前提で帰国後に保留**、先に pyannote 4.x(`token=`/`output.speaker_diarization` 2-tuple/テレメトリOFF)・NeMo Sortformer(`diarize(audio=,batch_size=)`/cc-by-nc/最大4話者)の現行 API を一次 README で確認。**A/B/C は無料 HF トークンのみ**。11/30: 2026-11-29 合同練習を [3]原本凍結〜[8]公開まで全通し、ダッシュボードが Cloudflare の dash-platform へ移行済みと判明、記録3本全QA通過・events28件

## 2026
- [[2026-05-17]] — リポジトリ3分割合意（CLI/GUI/Report+Archive）、開発ログ42MBをarchive退避、git filter-repoでvideo-chapter-editor抽出（78commits/4.3MB）, Snakemake採用決定とOption B移行設計書525行作成（commit 6ac1e49）
