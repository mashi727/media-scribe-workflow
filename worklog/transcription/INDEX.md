---
type: worklog-theme-index
theme: transcription
---

# Worklog — transcription

一次収録から「原本の凍結 → 2エンジン転写 → リハーサル記録PDF」までの配管。
Whisper（ローカル / Zeus GPU）と Deepgram Nova-3 の併用、演奏区間の検出、
章立てに追随した無劣化カット。

一次資料の定義は **メディア + `.words.json` + `.meta.json`**。`.srt` はそこからの
派生（可読層）であり原本ではない。校正・正規化は必ず派生層で行う。

## 2026
- [[2026-12-09]] — **話者識別バイクオフ**を設計凍結→配管雛形→§7統計層まで実装 push。波形のみで「指揮者か否かを取りこぼさない」構成を自分の素材の実測で選ぶ。`docs/diarization-bakeoff.md`(FROZEN・pre-registration)＋`eval/diar/`(diarlib/diar-bakeoff/diar-aggregate/rttm-convert・fixtures)。統計層=micro-avg・ファイル単位 bootstrap CI・符号検定・IAA ノイズ床・§0暫定verdict（モデル/GPU/人手正解 不要で selftest 完走）。commits `2664760`/`4b3b457`/`f164bf4`。**実モデルラッパ(pyannote/Sortformer/target-speaker)は Zeus 実行前提で帰国後に保留**。先に pyannote 4.x / NeMo の現行 API を一次 README で確認し記録（`token=`・`output.speaker_diarization` 2-tuple・テレメトリOFF／`diarize(audio=,batch_size=)`・cc-by-nc・最大4話者）。**A/B/C は無料 HF トークンのみ・有料API不要**（ref-D pyannoteAI だけ送信課金）。別件 `transcribe-srt` 非ja で kotoba 既定除外（`d00931c`）
- [[2026-11-30]] — 2026-11-29 合同練習を [3]原本凍結→[5]**dg原本転写(3層・原本タイムラインで取り直し)**→[6]/rehearsal(3記録 6/6/10p+events28件 R25/L2/T1・全QA通過)→[8]**新 dash-platform(Cloudflare Workers+D1+R2 の PWA)** へ公開まで全通し。ダッシュボードが differance-lab から移行済みと判明、**SoT=Dropbox公演フォルダに一元化**(各回は `update_YYYYMMDD.local.sql` で D1 投入・`dlab build`→`publish --manifest-only`)。video `vGoG-YRUBW4`+28章 live。**遠距離マイクで `match_demo --scan` 過検出→L は章ラベルで確定**。原本 vs YouTube ~1s 差は許容。dg単独・文字化け大の限界を記録冒頭に明記
- [[2026-09-06]] — **初の全通し運用。** レオケ 2026-08-23 合同練習(2:25:10)を [5]転写→[6]校正(rehearsal 3段階)→events.json→[7]リンク化→[8]ダッシュボード公開まで一気通貫。3エンジン(wp/kotoba/dg、dg 788cue最多)。記録3PDF(6/6/8p・全QA合格・章帰属0件不一致・実演奏0:55:17)、events 32件、`tex-link-timestamps`(potDK1cT_bA)。differance-lab の第14回＋定禅寺 両エディションへ取り込み→push→Deploy success(`f8e89dc`)。学び=**build_events は R を `\subsection` で拾う(`\subsubsection*`だと0件)／説明文に非時刻の `\ts{}` を書くと tex-link-timestamps が停止**。wp は Zeus SSH 断で一度失敗→復帰後に後追い。`match_demo --scan` は空窓でクラッシュ(対象指定で代替)
- [[2026-08-14]] — **記法を変えて下流を壊していたのを撤回した。** `tex-link-timestamps` が本文の `\ts{}` を `\tsy{}{秒}` に書き換えていたが、団員ダッシュボードの `build_leok.py` は `\ts{}` を特別扱いして `data-sec`（ページ内YouTube再生のフック）を出していた。実測で `\tsy{00:47:07}{2827}` → `00:47:0771小節 2827 を返す`。**YouTube導線は元からあり、重複実装したうえで上流の記法を壊していた**（`build_events.py` に続き2度目・同月）。**呼び出し側を触らず定義だけ差し替える**方式へ作り直し（秒は Python で確定させ `\csname` の対応表に。LaTeX で parse すると hyperref の catcode 変更で壊れうる）。`--unlink` と挿入マーカーを追加。9本を復元→掛け直し→全QA合格（`\ts` 数と `data-sec` が 604/604・625/625・420/420）。学習事項＝**成果物の記法を変える前に、他に誰がそれを解析しているかを確かめる**。1 commit（`fec0e2c`・未push）
- [[2026-08-13]] — 実素材（レオケ合同練習 4.39h）で全工程を通した。新規7本・改修2本を6コミット。原本＝編集後と決めたことで SRT 再タイミングが不要に。distil+hotwords で出力が空になる罠、長尺VADのcue終端引き伸ばし、whisper-remote の orchestra プリセットのループ暴走を実測で潰した。L↔R が 29ms ずれていたのを聴取で発見（符号を逆に読んで32GB無駄書きも）
