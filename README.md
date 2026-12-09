# Media Scribe Workflow

メディアファイル（動画・音声）から字幕・チャプター・**LaTeX レポート PDF** を生成する CLI ツール群とレポートパイプライン。

「Gitの陶器と配管」の思想に基づき、単一目的のツールを組み合わせてワークフローを構築します。

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## 考え方

何が課題で、それをどう解いているかを PAD（問題分析図）で示します。各段の詳細は下の各節を参照してください。

<img src="docs/pad/concept.png" alt="考え方の PAD。録画を引き直せる記録にするため、音声を整え、字幕を作り、章立てを人が確定し、記録 PDF を組み立て、話題ごとに束ね直す" width="100%">

<sub>図の元は [`docs/pad/concept.spd`](docs/pad/concept.spd)。[padkit](https://github.com/mashi727/padkit) で検査・描画しています。</sub>

## 記録を、トピックで引き直せる形に

字幕と記録は 1 本ずつ作りますが、使うときは「あの話題について、誰がどこで何と言っていたか」で引きたくなります。
本リポジトリの出力（字幕・タイムスタンプ付きの記録）を下流でトピックごとに束ね直すと、動画をまたいだ索引になります。

<img src="docs/images/dashboard-overview.png" alt="ホルン奏法アーカイブの課題の全体像。13 の領域ごとに、動画から抽出した奏法上の課題がカードで並ぶ" width="100%">

<sub>例：ホルンのレッスン動画 31 本の字幕（YouTube 公開分は <code>bin/yt-srt</code>、自前の録画は <code>bin/transcribe-srt</code> で作成）から、LLM で講師ごとの言い回しを抽出・正規化し、奏法上の課題 84 件・13 領域に整理したもの。課題を選ぶと各講師の言い方が横並びになり、時刻からその場面を再生できる。</sub>

<img src="docs/images/dashboard-coverage.png" alt="講師×課題の領域の表。どの講師がどの領域の課題に何箇所触れているかを示す" width="100%">

<sub>同じ索引を講師の側から見たもの。誰がどの領域を語っているかが一覧できる（一部の講師は表示していない）。</sub>

> ダッシュボード本体は個人の学習用に非公開で運用しており、このリポジトリには含まれていません。
> 元の動画とその内容の権利は各講師・公開元に帰属し、本ツールは公開元とは関係ありません。
> ここに載せた画面は、課題の分類と件数だけを写したものです。

## このリポジトリの範囲

```
[コア]
├── bin/yt-srt              YouTube 字幕取得
├── bin/video-trim          動画トリミング
├── bin/video-chapters      チャプター結合
├── bin/ytdl                YouTube ダウンロード
└── bin/jsonl2md            JSONL → Markdown 変換

[レポートパイプライン (msw-*)]
├── bin/msw-config          VCE 設定マージ・検証
├── bin/msw-report          SRT + VCE 設定 → LaTeX
├── bin/msw-compile         LuaTeX → PDF
└── bin/msw-pipeline        SRT → LaTeX → PDF 完全自動化

[VCE プロジェクト処理]
├── bin/vce-encode          VCE → チャプター付き単一動画
└── bin/vce-split           VCE → チャプター分割動画

[文字起こし]
├── bin/transcribe-srt                動画/音声 → 複数エンジンで複数SRTをワンコマンド
├── bin/advanced/audio-transcribe     Whisper 系 (faster-whisper, 既定 large-v3)
└── bin/advanced/audio-transcribe-dg  Deepgram Nova-3 (REST)

[収録の仕上げ・同期 (別録り L/R 音声 + 映像)]
├── bin/rehearsal-sync             映像 + 別録り L/R → YAML 1枚で「同期・差し替え済み映像」
├── bin/rehearsal-finalize-audio   音声のみ: 連結→正規化→(L↔R相互同期)→ステレオ化
└── bin/performance-finalize-audio 本番録音: ピーク正規化のみ (ダイナミクス保持)

[記録ワークフロー]
├── bin/rehearsal-download  YouTube DL + Whisper 起動
└── bin/rehearsal-finalize  PDF 生成 + チャプター抽出

[ドキュメント・テンプレート]
├── profiles/               リハーサル/会議/レッスン用テンプレ (YAML)
├── examples/prompts/       Claude AI 用プロンプト例
├── docs/                   設計書 (Snakemake 移行計画ほか)
└── docs/pad/               PAD 図 (ワークフロー可視化)
```

## 関連プロジェクト（GUI）

動画チャプター編集の GUI アプリは **[Chaptr](https://github.com/mashi727/chaptr)** として独立リポジトリに分離されています。PySide6 ベース、macOS/Windows バイナリ配布。Chaptr は境界を決めて章立てを `<ソース名>.txt` に保存するところまでを受け持ち、書き出しは本リポジトリの `vce-encode` / `vce-split` が受け持ちます。

```
[本リポジトリ media-scribe-workflow]               [chaptr リポジトリ]
CLI 配管ツール + レポートパイプライン      ⇆      動画チャプター編集 GUI
                                                   章立て <ソース名>.txt  
            ↓                                              ↓
  bin/vce-encode / vce-split ← ─── 連携 ─── → Chaptr が保存する章立て .txt
```

## Features

### CLI ツール

| コマンド | 説明 |
|---------|------|
| `yt-srt` | YouTube 動画から SRT 字幕を取得 |
| `video-trim` | 動画の不要部分をカット |
| `video-chapters` | 複数動画をチャプター付きで結合 |
| `ytdl` | YouTube 動画ダウンロード |
| `jsonl2md` | JSONL → Markdown 変換 |

### 収録の仕上げ・同期（別録り音声 + 映像）

別録りした L/R 音声（例: RODE Wireless Pro の TX1/TX2 内部録音）とカメラ映像（例: Insta360 Ace Pro 2）を、**YAML 設定 1 枚で「同期・差し替え済み映像」まで全自動生成**する。L(TX1)/R(TX2) は独立レコーダーで開始時刻もクロックも別なので、先にステレオ結合すると左右が数十秒ズレ得る。そこで**各 ch を共通基準の「映像」へ個別同期してから結合**する。

| コマンド | 説明 |
|---------|------|
| `rehearsal-sync` | **映像 + 別録り L/R → 同期・差し替え済み映像をワンコマンド**。`--init` でテイクフォルダを走査して `take.yaml` を生成 → その YAML を渡すと、映像連結 → L/R 連結+正規化（loudnorm/peak・任意でドリフト補正）→ 各 ch を映像へ個別同期 → mux（映像は `-c:v copy` 無劣化）まで実行。`--dry-run` / `--keep-work` / `-v` |
| `rehearsal-finalize-audio` | **音声のみ**の仕上げ。WAV 連結 → loudnorm 正規化。`--stereo` で L↔R を相互相関同期 → ステレオ 1 本化（映像が無い素材向け）、`--drift` でクロックドリフト補正、`--archive` でピーク正規化版も追加生成 |
| `performance-finalize-audio` | 本番録音用。ピーク正規化のみ（ダイナミクス完全保持） |

設定スキーマは [`examples/take.yaml`](examples/take.yaml) を参照。

### 文字起こし（2エンジン並走）

同一素材を2エンジンで転写し、突き合わせて精度を上げるための組。**出力契約は共通**で、
`<base>.srt`（可読層）/ `<base>.words.json`（機械忠実層・語ごと confidence）/
`<base>.meta.json`（来歴・入力の sha256）を出す。

| コマンド | 説明 |
|---------|------|
| `transcribe-srt` | **動画/音声1本 → 複数エンジンで複数SRT**（wp=Zeus・kotoba・Deepgram を束ね、cap-spans→normalize-numbers→compare まで）。`--engines` で構成可変。wp は whisper-remote 経由で SRT のみ |
| `advanced/audio-transcribe` | Whisper 系（faster-whisper + stable-ts）。既定 `large-v3`。`--terms` で hotwords 注入 |
| `advanced/audio-transcribe-dg` | Deepgram Nova-3（REST・標準ライブラリのみ）。`--terms` で Keyterm Prompting、`--diarize` で話者分離 |

語彙ファイル（[examples/terms-orchestral.txt](examples/terms-orchestral.txt)）は両者で共用。
一次資料は **メディア + `.words.json` + `.meta.json`**、`.srt` はその派生（原本ではない）。
既存の出力があるときは停止する（上書きは `--force`）。

`audio-transcribe-dg` は音声を外部 API へ送信する。`DEEPGRAM_API_KEY` が必要。

### レポートパイプライン

| コマンド | 説明 |
|---------|------|
| `msw-config` | VCE 設定のマージ・検証（defaults.yaml + template + project の3層） |
| `msw-report` | SRT + VCE 設定 → LaTeX 出力 |
| `msw-compile` | LuaTeX → PDF コンパイル |
| `msw-pipeline` | SRT → LaTeX → PDF 完全自動化 |

### VCE プロジェクトツール

Chaptr が保存する章立て `.txt`（`# source:` 付き。推奨）と、旧形式の `.vce.json` の両方を読む:

| コマンド | 説明 |
|---------|------|
| `vce-encode` | VCE → チャプター付き単一動画。`--cover-image`, `--overlay-title`, `--dry-run` 等 |
| `vce-split` | VCE → チャプターごとの分割動画 |

### AI 統合

- **Whisper 高精度文字起こし** — リモート GPU サーバー経由
- **Claude AI 統合分析** — プロンプトテンプレート (`examples/prompts/`)
- **LuaTeX レポート生成** — 2段組、美麗なタイポグラフィ (`profiles/`)

## Installation

### pip

```bash
pip install -e .
```

### bin/ をパスに通す

CLI ツールは `bin/` 配下のスクリプトとして提供されます:

```bash
export PATH="$(pwd)/bin:$PATH"
```

または個別に呼び出し:

```bash
./bin/msw-pipeline project.vce.json --srt recording.srt -o report.pdf
```

## Usage

### 収録 → 同期済み映像（ワンコマンド）

別録り L/R 音声 + カメラ映像を、YAML 1 枚で同期・差し替え済みの映像に仕上げる:

```bash
# 1. テイクフォルダを走査して take.yaml を生成（必ず目を通す）
rehearsal-sync <take_dir> --init

# 2. YAML を渡すと最終映像まで一気通貫（映像連結→L/R正規化→映像へ個別同期→mux）
rehearsal-sync take.yaml --dry-run   # まず計画だけ確認
rehearsal-sync take.yaml             # 実行

# 映像が無い素材（音声のみ）は L↔R を直接同期してステレオ化
rehearsal-finalize-audio --stereo --drift
```

### リモート GPU 機（WSL2）でパイプライン全体を回す

録画と GPU が同じリモート機（例: Windows 上の WSL2 Ubuntu、`/mnt/e` に素材・NVIDIA GPU）に
ある場合は、**素材を手元へ移さずリモートで処理**する。FHD マスターだけで数十 GB になるため、
データ重力に従い、手元へは**章立て用の軽い 480p プロキシと最終成果物だけ**を取り寄せる。

**1 回だけの準備**（リモート機を `zeus` として SSH 設定済みとする）

```bash
# bin/ 一式をリモートへ（git でなく rsync＝認証不要・作業ツリーそのまま。
#   helper は SCRIPT_DIR 相対で解決されるので bin/ ツリーごと置けば PATH 設定不要）
rsync -rltp --exclude='__pycache__' --exclude='.DS_Store' bin examples zeus:media-scribe-workflow/

# Python 環境は numpy / PyYAML（同期）と faster-whisper + CUDA（転写）が要る。
#   venv の ctranslate2 が GPU を掴めるか確認（>=1 なら OK）:
ssh zeus '~/.venv/bin/python -c "import ctranslate2 as c; print(c.get_cuda_device_count())"'

# Deepgram を使うなら鍵は key-file で置く（非対話 SSH では env が載らないため）
printf '%s' "$DEEPGRAM_API_KEY" | ssh zeus 'umask 077; mkdir -p ~/.config/deepgram && cat > ~/.config/deepgram/api-key'
```

**長時間ジョブの回し方（重要）** — ジョブは **`setsid` で端末から切り離して**走らせ、tmux は
*監視専用*（`tail -f`）に使う。**tmux ペインの前面でジョブを走らせない**（attach して誤って
Ctrl-C するとジョブに直撃して死ぬ）。setsid なら SSH 切断・手元のログオフ・誤 Ctrl-C すべてに耐える。

```bash
ssh zeus 'cd <work> && setsid bash run.sh >/dev/null 2>&1 < /dev/null &'   # 本体
ssh zeus 'tmux new -d -s mon "tail -f <work>/sync.log"'                    # 監視（tmux attach -t mon）
```

**パイプライン**（リモート機の venv を activate した上で）

```bash
cd /mnt/e/<収録フォルダ>/rec          # Camera01/ L/ R/ を含む

# 1) 同期: FHD 同期マスター（-c:v copy・無劣化・ほぼ I/O）。重い工程はここだけ
rehearsal-sync <take_dir> --init      # take.yaml 生成（要確認: sync.method:tc / 先頭テスト録りの除外 等）
rehearsal-sync take.yaml              # → <name>.mp4（FHD マスター, リモートに据え置き）
#    中断したら: 不完全な中間物を消してから rehearsal-sync take.yaml --reuse-work
#    （mtime で「入力より新しい既存出力」を再利用し、済んだ工程を飛ばして再開）

# 2) 章立て用の 480p プロキシを GPU で作って手元へ（~2GB/3.5h）
ffmpeg -i <name>.mp4 -vf scale=-2:480 -c:v h264_nvenc -b:v 1.2M -c:a copy <name>_proxy.mp4
rsync -P zeus:/mnt/e/<収録フォルダ>/rec/<name>_proxy.mp4 ./

# 3) 手元（Mac）の Chaptr でプロキシを開いて章立て → <name>.txt（FHD と同一時間軸）

# 4) 章立て .txt をリモートへ戻し、FHD マスターへ GPU エンコード
rsync <name>.txt zeus:/mnt/e/<収録フォルダ>/rec/
vce-encode <name>.txt -e hevc_nvenc -q 0 --overlay-title --youtube-chapters
#    → <name>_encoded.mp4（最終）＋ <name>_youtube.txt（説明欄用の章目次）

# 5) 転写（章立てと並行で回してよい。GPU）。SRT は「カット前のマスター時間軸」で作る
ffmpeg -i <name>.mp4 -af "pan=mono|c0=c0" conductor.wav     # 指揮者マイク(L=TX1)を抜く
transcribe-srt conductor.wav --engines wl,kotoba,dg \
    --terms examples/terms-orchestral.txt --dg-key-file ~/.config/deepgram/api-key
#    wl = full whisper を *ローカル実行*（＝この機の GPU）。wp/wz は Mac から駆動する時の名前。
#    vce-encode --srt に渡すと SRT をカット後の時刻へ付け替えて焼ける/添付できる
```

**WSL2 の注意**

- **手元（Mac）はログオフ可**。SSH を切っても setsid/tmux のジョブは継続する。
- ただし **リモートの Windows 本体はサインイン維持・スリープ無効**にする。`wsl --shutdown`・
  Windows サインアウト・再起動は WSL ごと落ち、`/mnt/e` がアンマウントされてジョブが死ぬ。
- 走っているジョブがある間は WSL が起き続けるので `/mnt/e` のマウントも保たれる。
- GPU エンコードは `-e hevc_nvenc`（または `h264_nvenc`）。`*_videotoolbox` は macOS 専用。

### 基本ワークフロー

```bash
# 1. YouTube から動画 + 字幕取得
yt-srt "https://youtu.be/xxxxxxxxxxx" --video --output-base rehearsal

# 2. Chaptr GUI で動画を読み込み、チャプター編集 → <ソース名>.txt に保存
#    （vce-encode / vce-split はこの .txt を読む。msw-pipeline は現状 .vce.json を入力に取る）

# 3. SRT + VCE → PDF レポート生成
msw-pipeline rehearsal.vce.json --srt rehearsal.srt -o report.pdf
```

### プロファイル切り替え

`profiles/` に用途別テンプレート:

- `orchestral_rehearsal.yaml` — オーケストラ・吹奏楽リハーサル
- `horn_lesson.yaml` — ホルンレッスン
- `meeting_report.yaml` — 会議議事録

プロファイルは `~/.config/msw/templates/` または作業ディレクトリに配置して `msw-config` から参照されます。

## Documentation

- [`docs/workflow-rehearsal-to-dashboard.md`](docs/workflow-rehearsal-to-dashboard.md) — **収録からダッシュボードまでの全手順**（L/R 32-bit float + 映像 → 同期 → 原本の凍結 → 転写 → 記録 PDF → 取り込み）
- [`docs/snakemake-design.md`](docs/snakemake-design.md) — ワークフロー全体の Snakemake 移行設計（実装予定）
- [`docs/workflow-diagrams.md`](docs/workflow-diagrams.md) — Mermaid ワークフロー図
- [`docs/pad/`](docs/pad/) — PAD 図（ソース `.spd` + PNG）
- [`docs/DESIGN_PRINCIPLES.md`](docs/DESIGN_PRINCIPLES.md) — 設計原則
- [`docs/design/knowledge-layer-schema.md`](docs/design/knowledge-layer-schema.md) — **L3 知識層スキーマ** — 一次資料（決定論的 SoT）と解釈層を分離し、olog（型=object・射=morphism）＋豊穣＋層で知識構造を定義

## 進行中（レビュー中の PR）

> 2026-12-09 時点。相乗りしていた `vce-split-drop-excluded`（17 commits）を 4 テーマの PR に分割してレビュー中。すべて base は `main`。

| PR | ブランチ | 内容 |
|----|---------|------|
| [#1](https://github.com/mashi727/media-scribe-workflow/pull/1) | `feat/vce-geometry-nvenc` | VCE 幾何補正・タイトル焼込・NVENC/GPU デコード・`--drop-excluded`（9 commits・pytest 125 passed） |
| [#2](https://github.com/mashi727/media-scribe-workflow/pull/2) | `feat/transcribe-srt-nonja-kotoba` | `transcribe-srt` を非 ja 指定で kotoba 既定除外（2 commits） |
| [#3](https://github.com/mashi727/media-scribe-workflow/pull/3) | `feat/diarization-bakeoff` | 話者識別バイクオフ（設計凍結＋統計・集約層、3 commits・selftest OK） |
| [#4](https://github.com/mashi727/media-scribe-workflow/pull/4) | `docs/worklog-2026-12` | worklog 2026-12（3 commits・docs のみ） |

- **マージ順**: #1 → #2（両者が `CLAUDE.md` の「実装済みタスク」に別々の 1 行を追記するため、後の側のみ軽微な rebase）。#3 / #4 は任意順。
- **マージ後に削除**: `vce-split-drop-excluded` は 4 PR の統合とツリーがバイト一致（全部入り・無損失）のため、マージ完了後に削除する。

  ```bash
  git push origin --delete vce-split-drop-excluded
  ```

<sub>この節はレビュー期間中の覚書。4 PR がマージされ次第、削除してよい。</sub>

## License

MIT — see [LICENSE](LICENSE).

## Contributing

Issue / PR 歓迎します。
