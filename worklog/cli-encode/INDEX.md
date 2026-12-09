---
type: worklog-theme-index
theme: cli-encode
---

# Worklog — cli-encode

エンコードを CLI（`vce-encode`/`vce-split`）へ集約し、chaptr をチャプター作成専用の
単一ソース GUI に絞る再整理。多ソース束ね（`.vce.json`）を退役し章立て `.txt` 一本化、
プロキシ廃止で総エンコードを1回に。

## 2026
- [[2026-11-30]] — 2026-11-29 合同練習をリモート Zeus(WSL2/RTX3080)で全通し(同期→proxy→章立て→転写→焼込)。vce-encode に nvenc/`-hwaccel cuda`(`9049f97`/`cbddcc3`)。置き場 E: が劣化USBで BSOD `0x154`(bad block)→全データ内蔵 D: 退避。cq18 が本素材で16Mbps=18GBと過大→**cq28(-q3)で焼込版4.4GB**。SRTは dg 採用(wl/kotoba退化)。NVIDIAドライバ 580.92→621.40(RDP)。push済 `7e7047d`/`cbddcc3`/`aeb0457`
- [[2026-09-07]] — エンコードを CLI へ集約・chaptr を単一ソース GUI へ改修。chaptr からエンコード/書き出しサブシステムと複数ソース束ねを一掃（Stage A/B・6commit・branch `refactor/cli-encode-single-source`、未merge）、`.vce.json` 退役→章立て `.txt` 一本化。`vce-encode`/`vce-split` が `.txt` 入力対応＋`--source`/`--fhd`/`--youtube-chapters` で FHD YouTube 書き出し。プロキシ廃止（FHD master 直出し＝総エンコ1回）。`static_ffmpeg`(2022 x86_64/Rosetta) 長尺 VideoToolbox 失敗の根因特定→システム ffmpeg 優先へ修正。media-scribe `61e91a2`/`5b0b142`（未push）
