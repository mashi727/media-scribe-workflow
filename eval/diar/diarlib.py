"""diarlib — 話者識別バイクオフの共有ライブラリ（I/O ＋ スコアラ配線）。

設計: docs/diarization-bakeoff.md（FROZEN）。本モジュールは「配管」から呼ばれる単機能部品で、
ASR / diarization のモデルロジックは持たない。

提供するもの:
    - RTTM / SegLST / Audacity ラベルの読み書き
    - ドメイン指標（指揮者 F1 ・ 非指揮者ターン recall）＝自前実装・依存なしで常時動く
    - DER / JER ＝ pyannote.metrics（optional import。無ければ理由付きで None）
    - cpWER ＝ meeteval（optional import。無ければ理由付きで None）
    - manifest ロード・因子展開・来歴 meta（collar / scorer 版 / 入力 sha256）

凍結方針（docs §2）: DER/JER/cpWER の権威スコアラは pyannote.metrics / meeteval に固定する。
本モジュールは自前の DER を**実装しない**（二重実装が権威値と食い違う事故を避ける）。
自前で持つのはドメイン指標だけ。
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path


# ---------------------------------------------------------------------------
# データ構造
# ---------------------------------------------------------------------------
@dataclass
class Segment:
    """話者区間。start/dur は秒。"""

    start: float
    dur: float
    speaker: str

    @property
    def end(self) -> float:
        return self.start + self.dur


# ---------------------------------------------------------------------------
# RTTM（NIST 話者区間交換形式）
#   SPEAKER <file> <chan> <start> <dur> <NA> <NA> <speaker> <NA> <NA>
# ---------------------------------------------------------------------------
def read_rttm(path: str | Path) -> list[Segment]:
    segs: list[Segment] = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        f = line.split()
        if not f or f[0] != "SPEAKER":
            continue
        start, dur, spk = float(f[3]), float(f[4]), f[7]
        segs.append(Segment(start, dur, spk))
    return sorted(segs, key=lambda s: (s.start, s.end))


def write_rttm(path: str | Path, segs: list[Segment], file_id: str) -> None:
    lines = [
        f"SPEAKER {file_id} 1 {s.start:.3f} {s.dur:.3f} <NA> <NA> {s.speaker} <NA> <NA>"
        for s in sorted(segs, key=lambda s: (s.start, s.end))
    ]
    Path(path).write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


# ---------------------------------------------------------------------------
# Audacity ラベルトラック（アノテーション取り込み路）
#   <start>\t<end>\t<speaker>
# ---------------------------------------------------------------------------
def read_audacity_labels(path: str | Path) -> list[Segment]:
    segs: list[Segment] = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        f = line.split("\t")
        if len(f) < 3:
            continue
        start, end, spk = float(f[0]), float(f[1]), f[2].strip()
        segs.append(Segment(start, max(0.0, end - start), spk))
    return sorted(segs, key=lambda s: (s.start, s.end))


def write_audacity_labels(path: str | Path, segs: list[Segment]) -> None:
    lines = [
        f"{s.start:.3f}\t{s.end:.3f}\t{s.speaker}"
        for s in sorted(segs, key=lambda s: (s.start, s.end))
    ]
    Path(path).write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


# ---------------------------------------------------------------------------
# SegLST（meeteval の話者付き転写交換形式）
#   [{"session_id","start_time","end_time","speaker","words"}, ...]
# ---------------------------------------------------------------------------
def read_seglst(path: str | Path) -> list[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_seglst(path: str | Path, rows: list[dict]) -> None:
    Path(path).write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


# ---------------------------------------------------------------------------
# フレームグリッド（ドメイン指標の基盤）
# ---------------------------------------------------------------------------
def total_duration(*seg_lists: list[Segment]) -> float:
    return max((s.end for segs in seg_lists for s in segs), default=0.0)


def frame_labels(segs: list[Segment], resolution: float, n_frames: int) -> list[set[str]]:
    """各フレームで active な話者集合。resolution 秒刻み・n_frames 個。"""
    frames: list[set[str]] = [set() for _ in range(n_frames)]
    for s in segs:
        i0 = max(0, int(math.floor(s.start / resolution)))
        i1 = min(n_frames, int(math.ceil(s.end / resolution)))
        for i in range(i0, i1):
            frames[i].add(s.speaker)
    return frames


def _collar_mask(segs: list[Segment], resolution: float, n_frames: int, collar: float) -> list[bool]:
    """境界 ±collar のフレームを True（採点から除外）にするマスク。collar<=0 なら全 False。"""
    mask = [False] * n_frames
    if collar <= 0:
        return mask
    for s in segs:
        for b in (s.start, s.end):
            i0 = max(0, int(math.floor((b - collar) / resolution)))
            i1 = min(n_frames, int(math.ceil((b + collar) / resolution)))
            for i in range(i0, i1):
                mask[i] = True
    return mask


# ---------------------------------------------------------------------------
# ドメイン指標（docs §2 主1）: 指揮者 F1 ・ 非指揮者ターン recall
#   自前実装・依存なし。hyp の話者は匿名なので、ref の conductor に最も重なる
#   hyp 話者を「hyp 側の指揮者」とみなす（greedy argmax）。
# ---------------------------------------------------------------------------
def domain_metrics(
    ref: list[Segment],
    hyp: list[Segment],
    conductor_id: str,
    resolution: float = 0.01,
    collar: float = 0.25,
) -> dict:
    n = int(math.ceil(total_duration(ref, hyp) / resolution)) or 1
    rf = frame_labels(ref, resolution, n)
    hf = frame_labels(hyp, resolution, n)
    excl = _collar_mask(ref, resolution, n, collar)

    # hyp 側の指揮者を同定: ref の conductor フレームと最も重なる hyp 話者。
    cond_overlap: dict[str, int] = {}
    for i in range(n):
        if excl[i] or conductor_id not in rf[i]:
            continue
        for spk in hf[i]:
            cond_overlap[spk] = cond_overlap.get(spk, 0) + 1
    cond_hyp = max(cond_overlap, key=lambda k: cond_overlap[k]) if cond_overlap else None

    tp = fp = fn = 0  # 指揮者検出（フレーム単位）
    other_ref = other_hit = 0  # 非指揮者ターン recall
    for i in range(n):
        if excl[i]:
            continue
        rc = conductor_id in rf[i]
        hc = cond_hyp is not None and cond_hyp in hf[i]
        tp += rc and hc
        fp += (not rc) and hc
        fn += rc and (not hc)
        r_other = any(s != conductor_id for s in rf[i])
        h_other = any(s != cond_hyp for s in hf[i])
        if r_other:
            other_ref += 1
            other_hit += h_other

    prec = tp / (tp + fp) if (tp + fp) else float("nan")
    rec = tp / (tp + fn) if (tp + fn) else float("nan")
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else float("nan")
    noncond_recall = (other_hit / other_ref) if other_ref else float("nan")
    return {
        "conductor_precision": prec,
        "conductor_recall": rec,
        "conductor_f1": f1,
        "noncond_recall": noncond_recall,
        "cond_hyp_speaker": cond_hyp,
        "resolution": resolution,
        "collar": collar,
        "noncond_ref_frames": other_ref,
    }


# ---------------------------------------------------------------------------
# DER / JER（権威スコアラ = pyannote.metrics。optional import）
# ---------------------------------------------------------------------------
def der_jer(ref: list[Segment], hyp: list[Segment], collar: float = 0.25,
            skip_overlap: bool = False) -> dict:
    try:
        from pyannote.core import Annotation, Segment as PSeg
        from pyannote.metrics.diarization import DiarizationErrorRate, JaccardErrorRate
    except ImportError as e:
        return {"available": False, "reason": f"pyannote.metrics 未導入: {e}"}

    def to_ann(segs: list[Segment]) -> "Annotation":
        ann = Annotation()
        for s in segs:
            ann[PSeg(s.start, s.end)] = s.speaker
        return ann

    r, h = to_ann(ref), to_ann(hyp)
    der = DiarizationErrorRate(collar=collar, skip_overlap=skip_overlap)
    comp = der.compute_components(r, h)
    total = comp.get("total", 0.0) or 1.0
    jer = JaccardErrorRate(collar=collar, skip_overlap=skip_overlap)
    jer_val = float(jer(r, h))  # type: ignore[arg-type]
    return {
        "available": True,
        "der": float(der.compute_metric(comp)),
        "miss": comp.get("missed detection", 0.0) / total,
        "false_alarm": comp.get("false alarm", 0.0) / total,
        "confusion": comp.get("confusion", 0.0) / total,
        "jer": jer_val,
        "collar": collar,
        "skip_overlap": skip_overlap,
    }


# ---------------------------------------------------------------------------
# cpWER（meeteval。optional import）
# ---------------------------------------------------------------------------
def cpwer(ref_seglst: list[dict], hyp_seglst: list[dict]) -> dict:
    try:
        from meeteval.wer import cpwer as _cpwer  # type: ignore[import-not-found]
    except ImportError as e:
        return {"available": False, "reason": f"meeteval 未導入: {e}"}
    try:
        res = _cpwer(reference=ref_seglst, hypothesis=hyp_seglst)
        # meeteval は ErrorRate 互換オブジェクトを返す（.error_rate 等）。
        return {"available": True, "cpwer": float(getattr(res, "error_rate", float("nan")))}
    except Exception as e:  # noqa: BLE001  API 変動に備え理由を残す
        return {"available": False, "reason": f"meeteval 実行時エラー: {e}"}


# ---------------------------------------------------------------------------
# 来歴・ユーティリティ
# ---------------------------------------------------------------------------
def sha256_file(path: str | Path, limit: int | None = None) -> str | None:
    p = Path(path)
    if not p.exists():
        return None
    h = hashlib.sha256()
    read = 0
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
            read += len(chunk)
            if limit and read >= limit:
                break
    return h.hexdigest()


def load_manifest(path: str | Path) -> dict:
    import yaml  # PyYAML は core 依存

    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def expand_factors(factors: dict | None) -> list[dict]:
    """{k: [v,...]} を直積に展開して [{k: v, ...}, ...] にする。None/空は [{}]。"""
    if not factors:
        return [{}]
    import itertools

    keys = list(factors)
    combos = itertools.product(*[factors[k] for k in keys])
    return [dict(zip(keys, c)) for c in combos]


def combo_tag(combo: dict) -> str:
    """因子組合せを短い識別子に。空なら 'base'。"""
    return "_".join(f"{k}-{v}" for k, v in sorted(combo.items())) or "base"
