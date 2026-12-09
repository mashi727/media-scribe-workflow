# eval/diar — 話者識別バイクオフ ハーネス（雛形）

設計・判定ルールは **[docs/diarization-bakeoff.md](../../docs/diarization-bakeoff.md)（FROZEN）** が正準。
本ディレクトリはその §6 のハーネス実体（雛形）。

## 構成

```
eval/diar/
├── diarlib.py              # 共有ライブラリ（I/O ＋ スコアラ配線 ＋ ドメイン指標 ＋ 統計）
├── manifest.example.yaml   # manifest スキーマ例（出場者・因子・clip・ref2=IAA）
├── fixtures/               # モデル不要のスモーク一式
│   ├── ref/smoke.rttm
│   └── manifest.smoke.yaml
└── README.md               # これ

bin/advanced/
├── diar-bakeoff            # 配管ランナー（manifest → 各系×因子 → 採点 → results.{tsv,jsonl}／meta）
├── diar-aggregate          # 統計集計（§5）＋ 暫定採用判定（§0）: micro-avg・bootstrap CI・符号検定・IAA 床
└── rttm-convert            # Audacity labels ↔ RTTM ／ words.json → SegLST
```

## まず配管が通ることを確認（モデル不要）

```bash
bin/advanced/diar-bakeoff --selftest
# → ✓ selftest OK（配管は健全）  oracle F1≈1.0 / single noncond_recall=0

bin/advanced/diar-bakeoff eval/diar/fixtures/manifest.smoke.yaml --out /tmp/bake_smoke
cat /tmp/bake_smoke/results.tsv

bin/advanced/diar-aggregate --selftest
# → ✓ selftest OK（統計配管は健全）  合成 2系×6clip で bootstrap/符号検定/床判定

bin/advanced/diar-aggregate /tmp/bake_smoke --baseline oracle
# → micro-avg 表・ペア差（符号検定）・§0 暫定 verdict・限界（1clip なので CI 不能＝暫定）
```

## 指標（diarlib が返すもの）

- **ドメイン指標（常時・依存なし）**: 指揮者 F1 ／ 非指揮者ターン recall ／ 指揮者 precision・recall。
  これが判定ルール（docs §0）の主指標。hyp の匿名話者は、ref の conductor と最も重なる hyp 話者を
  「hyp 側の指揮者」とみなして算出（greedy argmax）。
- **DER / JER（optional）**: `pyannote.metrics` があるときだけ。無ければ `n/a`。
- **cpWER（optional）**: `meeteval` と SegLST 参照/仮説が揃うときだけ。

> 凍結採用の**実測**には DER/JER の権威スコアラ `pyannote.metrics` が要る（docs §2）。
> ドメイン指標だけの MVP は暫定（docs §7）。

### optional 依存（本番採点時のみ）

```bash
uv pip install pyannote.metrics meeteval    # もしくは各自の環境に
```

core（PyYAML）だけで selftest とドメイン指標は動く。重い依存は house の流儀どおり遅延 import。

## 集計と判定（§5・§0）— `diar-aggregate`

`diar-bakeoff` はファイル×system×combo の**素点**を `results.jsonl` に出す。`diar-aggregate` は
それを読み、採用を決めるための統計まで畳む。

```bash
diar-aggregate <out> --baseline pyannote                      # auto 指標（cpWER→DER→指揮者F1）
diar-aggregate <out> --metric der --baseline pyannote --combo music_suppress-off
```

- **micro-average**（総時間重み・DER 慣例）: DER 内訳は秒、指揮者 F1 は tp/fp/fn、非指揮者
  recall はフレーム数から再合算する（率の単純平均ではない）。`diar-bakeoff` が生カウント／秒を
  `results.jsonl` に残すのはこのため。
- **bootstrap CI**（§5）: ファイルを resample 単位に主指標・非指揮者 recall の 95%CI。少数
  ファイルの点推定だけで優劣を主張しない。ファイル<2 は `—(n<2)` と出して CI を作らない。
- **対応ありペア差**（§5）: baseline と同一 clip で対応づけ、差の bootstrap CI ＋ **符号検定**。
- **IAA ノイズ床**（§3.3）: clip に `ref2`（第2アノテーション）があれば `diar-bakeoff` が
  clip ごとに IAA（DER）を 1 回算出 → `diar-aggregate` が平均をノイズ床にし、**床未満の差は
  「引き分け」**と記す。
- **§0 暫定 verdict**: combo ごとに主指標ベストを選び、安全条件（非指揮者 recall≥0.80）を検査。
- **cpWER は macro（ファイル平均）＋CI のみ**（語数重み micro に要る per-file 語数を未保存）。

出力: `<out>/aggregate.json`（機械可読）・`<out>/aggregate.tsv`・画面サマリ。

> ファイルが §3 の層化 45–60 分に満たない／`ref2` が無いうちは、`diar-aggregate` は自動で
> 「暫定（CI 不能・ノイズ床なし）」の限界を併記する。これを満たして初めて §0 の採用判定に使える。

## アノテーションの取り込み（人手正解 → RTTM）

```bash
# Audacity のラベルトラック（start<TAB>end<TAB>speaker）を書き出して RTTM へ
bin/advanced/rttm-convert labels2rttm ann.txt -o eval/diar/ref/clip01.rttm --file-id clip01
# cpWER 用の SegLST を words.json ＋ RTTM から
bin/advanced/rttm-convert words2seglst clip01.words.json --rttm eval/diar/ref/clip01.rttm \
    --session clip01 -o eval/diar/ref/clip01.seglst.json
```

## 実モデルの足し方（次フェーズ）

`systems:` に `cmd:` で外部ラッパを足す（契約: `{media}` を読み `{hyp}` に RTTM を書く）。

```yaml
systems:
  sortformer:    { cmd: "diar-sortformer {media} -o {hyp}" }
  sortformer+ts: { cmd: "diar-sortformer {media} --enroll {enroll} -o {hyp}" }
```

ラッパ本体（pyannote / NeMo Sortformer / target-speaker）は陶器として別途作る。本雛形は
それらが無くても I/O・採点・来歴・因子展開・層化集計の配管が回ることを保証する。

## §7 本番フェーズの進捗

- [x] **統計・集約層**（`diar-aggregate`）: micro-average・ファイル単位 bootstrap CI・対応あり
      符号検定・IAA ノイズ床・§0 暫定 verdict。採用判定の関門。合成データで selftest 済。
- [ ] **実モデルラッパ**（pyannote / Sortformer / target-speaker）＝ 陶器。Zeus(RTX3080/WSL2)
      実行前提。pyannote / NeMo の現行 API を確認してから書く。
- [ ] **music 抑制フロントエンド**（F1 因子）: rehearsal の `audio_features.py` / `segments.json`
      を speech/music 判定・oracle-VAD の種に流用（docs 付録 B）。
- [ ] **層化 golden set**（§3）: 45–60 分・二重アノテーション（IAA）・エンロール別取り。**人手**。
      層化サンプリング補助と `ref2` の受け口（IAA）は配管側に実装済み。
