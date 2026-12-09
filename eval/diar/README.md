# eval/diar — 話者識別バイクオフ ハーネス（雛形）

設計・判定ルールは **[docs/diarization-bakeoff.md](../../docs/diarization-bakeoff.md)（FROZEN）** が正準。
本ディレクトリはその §6 のハーネス実体（雛形）。

## 構成

```
eval/diar/
├── diarlib.py              # 共有ライブラリ（I/O ＋ スコアラ配線 ＋ ドメイン指標）
├── manifest.example.yaml   # manifest スキーマ例（出場者・因子・clip）
├── fixtures/               # モデル不要のスモーク一式
│   ├── ref/smoke.rttm
│   └── manifest.smoke.yaml
└── README.md               # これ

bin/advanced/
├── diar-bakeoff            # 配管ランナー（manifest → 各系×因子 → 採点 → 表／meta）
└── rttm-convert            # Audacity labels ↔ RTTM ／ words.json → SegLST
```

## まず配管が通ることを確認（モデル不要）

```bash
bin/advanced/diar-bakeoff --selftest
# → ✓ selftest OK（配管は健全）  oracle F1≈1.0 / single noncond_recall=0

bin/advanced/diar-bakeoff eval/diar/fixtures/manifest.smoke.yaml --out /tmp/bake_smoke
cat /tmp/bake_smoke/results.tsv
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

## まだ無いもの（雛形の範囲外・docs §7 本番で足す）

- 実モデルラッパ（pyannote / Sortformer / target-speaker）
- bootstrap CI ・ IAA（ノイズ床）集計、層化タグ別の集約表
- music 抑制フロントエンド（`audio-features` / `segments-detect` の流用）
