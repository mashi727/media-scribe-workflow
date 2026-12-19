"""アナモルフィック（SAR≠1）素材の縦横比

放送の録画は 1440x1080 を SAR 4:3 で 16:9 に見せる。表示サイズ（1920x1080）が
出力と同じなので scale が省かれ、デインターレース後の setsar=1 だけが掛かって
**1440x1080 SAR 1:1 = 4:3 に縮んだ**（2026-12、テレビ録画の書き出しで発覚）。
ユニットでは見えない経路なので、実際にエンコードして出力の比率と黒帯を測る。
"""

import json
import pathlib
import shutil
import subprocess
import sys

import pytest

VCE_ENCODE = pathlib.Path(__file__).resolve().parents[1] / "bin" / "vce-encode"

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg が無い")

# 1440x1080 SAR 4:3 を縮めた形（同じ比率）。インターレースで x264 を通すため
# フィールドの行数（H/2）も偶数にしておく
W, H = 720, 540
DISPLAY_W = 960


def _build(tmp_path, interlaced):
    src = tmp_path / "src.mp4"
    cmd = ["ffmpeg", "-y", "-v", "error",
           "-f", "lavfi", "-i", f"color=c=white:s={W}x{H}:r=30000/1001:d=2,setsar=4/3",
           "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
           "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p"]
    if interlaced:
        cmd += ["-flags", "+ilme+ildct", "-x264opts", "tff=1", "-field_order", "tt"]
    cmd += ["-c:a", "aac", str(src)]
    subprocess.run(cmd, check=True)

    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=sample_aspect_ratio,field_order", "-of", "json", str(src)],
        check=True, capture_output=True, text=True)
    s = json.loads(probe.stdout)["streams"][0]
    assert s["sample_aspect_ratio"] == "4:3", "素材が SAR 4:3 になっていない"
    if interlaced:
        assert s.get("field_order") in ("tt", "tb"), "素材がインターレースになっていない"

    project = tmp_path / "p.vce.json"
    # 先頭を少し切って can_skip（素通し）の経路を避け、extract_segment を必ず通す
    project.write_text(json.dumps({
        "version": "1.0",
        "sources": ["src.mp4"],
        "chapters": [
            {"local_time_ms": 0, "source_index": 0, "title": "--cut"},
            {"local_time_ms": 500, "source_index": 0, "title": "A"},
        ],
    }, ensure_ascii=False), encoding="utf-8")
    return project


def _probe(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height,sample_aspect_ratio", "-of", "json", str(path)],
        check=True, capture_output=True, text=True)
    return json.loads(r.stdout)["streams"][0]


def _edge_min(path, w, h):
    """左右端 4px の最小輝度（黒帯があれば 0 近くになる）"""
    import numpy as np

    raw = path.parent / "probe.gray"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-ss", "0.5", "-i", str(path),
         "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", str(raw)], check=True)
    frame = np.frombuffer(raw.read_bytes(), dtype=np.uint8).reshape(h, w)
    return int(min(frame[:, :4].min(), frame[:, -4:].min()))


@pytest.mark.parametrize("interlaced", [True, False], ids=["interlaced", "progressive"])
def test_anamorphic_source_keeps_display_aspect(tmp_path, interlaced):
    project = _build(tmp_path, interlaced)
    subprocess.run([sys.executable, str(VCE_ENCODE), str(project)],
                   check=True, capture_output=True)
    out = tmp_path / "p.vce_encoded.mp4"
    assert out.exists(), "出力が無い"

    s = _probe(out)
    w, h = s["width"], s["height"]
    sar = s.get("sample_aspect_ratio", "1:1")
    num, den = (int(x) for x in sar.split(":")) if sar not in ("N/A", "0:1") else (1, 1)
    assert (w * num / den) / h == pytest.approx(DISPLAY_W / H, rel=0.01), \
        f"表示比が崩れている（{w}x{h} SAR {sar}）"
    assert _edge_min(out, w, h) > 200, "左右に黒帯が付いている"
