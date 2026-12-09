# 話者識別バイクオフ 設計書（凍結）

> **状態: FROZEN（2026-12-09 凍結）**。本書は話者識別（speaker diarization）システムを
> **自分の素材で比較し採用を決める**ための評価設計である。評価は結果が出る前に設計を固定することで
> 妥当性を担保する（pre-registration）。したがって **§0 の判定ルール・§2 の指標・§3 の golden set 設計は
> 走らせる前に凍結**し、以後の変更は本文を遡及改変せず **文末「改訂履歴」に日付つきで追記**する。
>
> 関連: `docs/workflow-rehearsal-to-dashboard.md`（収録→記録の配管）、
> `~/.claude/skills/rehearsal/`（`audio_features.py` / `segments.json` を本評価の種に流用可）、
> CLAUDE.md「文字起こしの一次資料ポリシー」「未実装タスク: golden set と WER/取りこぼし率の実測」。

---

## 0. 目的と判定ルール（走らせる前に確定＝事後チェリーピック防止）

**目的**: 単一チャンネル波形から、本プロジェクトの素材（オーケストラ/吹奏楽のリハ音源＝日本語・
指揮者発話が支配的、および会議/講演＝英語・複数話者）に対して **話者識別の精度が最も高い構成**を、
自分の素材での実測で選ぶ。

本プロジェクトの実問題は「未知話者の who-spoke-when」ではなく「**指揮者か否かを取りこぼさない**」で
あるため、グローバル DER を単独の主指標にしない。

> ### 判定ルール（事前登録・凍結）
> 層化 golden set（§3）上で、次を満たす構成を採用する。
> 1. **主指標**: 「指揮者 vs その他」の **WDER が最小**（同点は §2 の補助指標 missed-speech 率で割る）。
> 2. **制約**: **RTX3080（Zeus/WSL2）でローカル完走**する（音声の外部送信を要しない）。
> 3. **安全条件**: **稀な非指揮者ターンの recall ≥ 0.80**（取りこぼしが本プロジェクトの最大の害のため）。
> 4. **有意性**: 優劣は §5 の bootstrap CI と IAA のノイズ床を満たす差のみ有効。床未満の差は「引き分け」。
>
> 商用 API（pyannoteAI Precision-2 等）は到達可能な**上限の参照値**として評価に含めてよいが、
> 制約2（ローカル・非送信）を満たさないため、本番採用の既定候補にはしない。

---

## 1. 出場者（contestants）と因子（factors）

### 1.1 システム（検証したい仮説）

| id | 構成 | 検証する仮説 |
|---|---|---|
| A | pyannote Community-1 / 3.1（native VAD） | 言語非依存の OSS 基準線 |
| B | NVIDIA NeMo Sortformer | 独立評価で日本語 OSS 最良（ETH, arXiv 2509.26177）の再現 |
| C | A または B ＋ **指揮者エンロール → target-speaker 後処理** | 本プロジェクトの素材ではこれが本命 |
| ref-D | pyannoteAI Precision-2（API・**評価時のみ**送信を許す場合） | 到達可能な上限の参照。本番採用前提ではない |

Sortformer は ≤4 話者に最適化（それを超えると話者混同が増える）。本プロジェクトは話者数が少なく有利。

### 1.2 因子（ablation・全システムに同条件で適用）

- **F1 music 抑制フロントエンド: off / on** — リハ音源で最大のレバー。system と並ぶ主因子。
- **F2 話者数: oracle（真値付与）/ estimated** — 話者数推定の弱さを定量化。
- **F3 VAD: native / oracle-VAD** — 診断用。missed speech が最頻誤りのため「誤り源は VAD か clustering か」を切り分ける。

全格子は爆発するので、**主格子＝{A, B, C} × F1 のみ**。F2 / F3 は主格子の勝者に対する診断 ablation に限定する。

---

## 2. 指標（time と word の両輪＋ドメイン指標）

| 層 | 指標 | 採用理由 |
|---|---|---|
| 主1（ドメイン） | **指揮者 F1 ＋ 非指揮者ターン recall** | 実害は「稀な他者発話の取りこぼし」。ここを直接測る |
| 主2（文字起こし帰属） | **cpWER / WDER** | 最終成果物は「誰が何を」。時間でなく語で評価 |
| 補助 | **DER ＋ 内訳（miss / false alarm / confusion）** | どこを直すかが分かる。ETH 実測で miss が最頻 → 内訳必須 |
| 補助 | **JER（Jaccard Error Rate）** | ターン長に鈍感な別角度 |

**スコアラは1つに固定し版まで記録する**。DER / JER は `pyannote.metrics`（または `dscore` = NIST md-eval 系）、
cpWER は `meeteval`。**collar = 0.25s、overlap は採点に含める**を既定とし、**collar/overlap の扱いを明記せずに
比較しない**（扱いが違うと数値は非可換）。

データ交換形式は **RTTM**（参照・各系出力とも）。cpWER 用参照は話者付き transcript（SegLST / CTM）。

---

## 3. golden set（参照データ）— 設計の中心

ここが雑だと評価全体が無効になる。「10分の人手正解」は **DER 評価には薄すぎ**、かつ
**ランダム10分のリハ音源は全部指揮者発話で話者混同を測れない**という致命的欠陥を持つ。

### 3.1 層化サンプリング（ランダム禁止）

測りたい現象を**意図的に過剰抽出**する。母集団比ではなく、以下が各々十分量入るように選ぶ。

- 稀な**非指揮者発話**区間（主指標の分母）
- **重なり発話**区間
- **合奏音が乗った上の発話**区間（music 抑制の効果測定用）
- 両言語（**日本語リハ ＋ 英語 会議/講演**）、可能なら複数ホール/マイク

### 3.2 規模

単一10分でなく **3〜4 セッション × 各 5〜10 分 ＝ 計 45〜60 分**。DER の安定度は「分」でなく
**話者ターン数・稀少事象数**で決まるので、足りているかはそれらを数えて判定する。

### 3.3 アノテーション規約（固有名詞・境界を読みから補完しない）

- 話者ターン = start / end ＋ 話者id（指揮者 = enrolled id、他 = `spk_01` …。役割ラベルは別列）。
- **重なりは2ラベルで必ず付与**（付けないと overlap 性能を測れず、システム差が消える）。
- 非発話（music-only・拍手・沈黙）を明示ラベル。
- 境界精度 ~50–100ms。ツールは Audacity labels / ELAN / Label Studio → RTTM 変換器を同梱。
- **二重アノテーション（部分でよい）で IAA（inter-annotator agreement）を算出** = **ノイズ床**。
  これ未満の差は「勝った」と言わない。
- **エンロール音声は別取り**: 指揮者クリーン ~30–60s / セッションを**評価区間の外から**採る（リーク防止）。

---

## 4. プロトコル（リーク・バイアス封じ）

- **同一前処理を全系へ**: 16kHz mono・同一 loudnorm。music 抑制は「因子」として全系に同条件で適用。
- **リーク禁止**: エンロール音声・（将来の）fine-tune 用データは評価 golden set と完全分離。
- **VAD 2条件**: native（本番相当）と oracle-VAD（診断）。miss が最頻のため誤り源切り分けに必須。
- **話者数 2条件**: oracle / estimated。差が話者数推定の弱さを示す。
- **seed 固定**。確率的なら分散も報告。

---

## 5. 統計的妥当性（過小サンプルで断定しない）

- 集計は総時間で micro-average（DER 慣例）。ただし**ファイル別分布も必ず出す**。
- 系は同一ファイルで採点 = **対応あり**。ファイル単位の **bootstrap で CI**、ペア差の符号検定。
  少数ファイルの点推定だけで優劣を主張しない。
- 結論には必ず **IAA（ノイズ床）を併記**。差がノイズ床未満なら引き分けと記す。

---

## 6. ハーネス設計（陶器と配管・再現性）

```
eval/diar/
├── manifest.yaml            # どのファイル・条件・エンロール参照（下記スキーマ）
├── ref/<clip>.rttm          # 人手正解（RTTM）
├── ref/<clip>.seglst.json   # cpWER 用（話者付き参照 transcript）
├── enroll/<session>_cond.wav# 指揮者エンロール（評価区間外）
├── hyp/<system>/<clip>.rttm # 各系の出力（再現のため保存）
├── runs/<system>.meta.json  # model版/hash・collar・scorer版・seed・実行時間
└── results/                 # system×condition×metric 表＋内訳＋ファイル別
```

`bin/advanced/diar-bakeoff`（配管）= manifest を読み、各系を回し → RTTM → スコアラ → 表。
各系ラッパ（pyannote / Sortformer / target-speaker）は単機能の陶器。**meta に model hash・collar・
scorer 版・入力 sha256 を残す** = 既存の `.meta.json` / 来歴ポリシーと同じ作法で、結果を後から監査可能に。

### manifest スキーマ（案）

```yaml
clips:
  - id: 20261129_ja_01
    media: .../OK3.m4a
    lang: ja
    strata: [non-conductor, overlap]   # 層化タグ
    enroll: enroll/20261129_cond.wav
systems: [pyannote, sortformer, sortformer+ts]
factors:
  music_suppress: [off, on]
  num_speakers: [oracle, est]
  vad: [native, oracle]
scoring:
  scorer: pyannote.metrics
  collar: 0.25
  score_overlap: true
```

---

## 7. 段階（小さく始めて限界を自覚する）

- **MVP**: 1 日本語セッション ×（A, B）× F1、DER 内訳 ＋ 指揮者 F1 のみ。
  「Sortformer > pyannote（日本語）」と「music 抑制の効き」を自分の素材で一次確認。
  **ただし CI は出せない = 暫定**と明記する。
- **本番**: §3 の層化 45–60 分 ＋ IAA ＋ C（エンロール）＋ cpWER ＋ bootstrap。
  ここで初めて §0 の判定ルールに従い採用を決定する。

---

## 付録 A. 用語・外部参照

- **DER**（Diarization Error Rate）= missed speech + false alarm + speaker confusion（時間比）。
- **JER**（Jaccard Error Rate, DIHARD II 由来）= 話者ごとの Jaccard を平均。ターン長に鈍感。
- **cpWER**（concatenated minimum-permutation WER）/ **WDER**（word diarization error rate）
  = 文字起こしの話者帰属誤り。最終成果物の評価軸。
- **collar** = 境界前後で採点から除外する緩衝（NIST 慣例 0.25s）。
- **RTTM** = NIST の話者区間交換形式。**SegLST** = 話者付き転写の交換形式（meeteval）。
- **target-speaker / TS-VAD**（Medennikov 2020, CHiME-6）= 話者プロファイルを先に与え「その人がどこで
  喋ったか」を当てる方式。重なりに強く、M2MeT / DIHARD III / VoxSRC 2022 を制覇。本書 C の根拠。
- 独立ベンチマーク: **ETH Zurich「Benchmarking Diarization Models」arXiv 2509.26177**（2025-09）。
  総合は pyannoteAI 11.2% DER、**日本語は Sortformer 12.7% DER が OSS 最良**、英語は pyannoteAI 最良。
- スコアラ: `pyannote.metrics` / `dscore`（NIST md-eval）/ `meeteval`（cpWER）。

## 付録 B. 既存資産との接続

- rehearsal スキルの `audio_features.py` / `segments.json` を、**music 抑制**と **oracle-VAD** の
  種（speech/music 判定・発話区間）に流用する。
- 出力ラベルは **観測でなく解釈**。confidence 付きで `words.json` / `meta.json`（または speakers.json）
  に持ち、**SRT には焼かない**（CLAUDE.md 文字起こし一次資料ポリシー）。

---

## 改訂履歴

- 2026-12-09: 初版・凍結（FROZEN）。§0 判定ルール／§2 指標／§3 golden set を事前登録。
- 2026-12-09: §7 本番フェーズに着手。統計・集約層を実装（`bin/advanced/diar-aggregate`）＝
  §5（micro-average・ファイル単位 bootstrap CI・対応あり符号検定）と §3.3/§5 の IAA ノイズ床、
  §0 判定ルールの暫定 verdict。`diar-bakeoff` は素点を `results.jsonl` に出すよう拡張し、
  clip に `ref2`（第2アノテーション）があれば IAA を算出する。設計本文（§0/§2/§3）は不変。
  未着手: 実モデルラッパ（pyannote/Sortformer/target-speaker・Zeus 実行）、music 抑制
  フロントエンド、層化 golden set の人手アノテーション。
