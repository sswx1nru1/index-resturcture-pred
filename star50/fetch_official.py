"""Download + parse OFFICIAL STAR 50 (科创50 / 000688.SH) rebalance data.

STAR 50 is rebalanced **quarterly** (March / June / September / December). Our
dataset covers the June and December rebalances; the June and December STAR 50
adjustment lists are published in the SAME attachment as SSE 50 / SSE 180 /
SSE 380:

    《关于上证50、上证180、上证380等指数定期调整结果的公告》
        -> 附件：部分指数样本调整名单.pdf

Each PDF contains, for STAR 50:

    STAR 50 sample-adjustment list:  removal list | addition list
    STAR 50 reserve list:            rank code name   (5 names, ranked)

(For March / September the STAR 50 quarterly changes are in separate
《关于科创50等指数一季度/三季度定期调整结果的公告》 announcements, which are out
of scope here because our data periods are June / December only.)

The raw PDFs are downloaded to `official/sse/_raw/` (shared with
`sse50/fetch_official.py`); if that script already fetched them this script
reuses the files.

Writes:  official/star50/<period>_adjustment.csv  (direction, rank, code, symbol)

Run:  .venv/bin/python -m star50.fetch_official
"""
from __future__ import annotations

import json
import re
import sys
import urllib.request
from pathlib import Path
from urllib.parse import quote

import pandas as pd
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

RAW = ROOT / "official" / "sse" / "_raw"

PERIODS = ("2023-06", "2023-12", "2024-06", "2024-12", "2025-06", "2025-12")

ANNOUNCEMENTS = {
    "2023-06": 14799,
    "2023-12": 15046,
    "2024-06": 15269,
    "2024-12": 15468,
    "2025-06": 15688,
    "2025-12": 3005998,
}

BASE = "https://www.csindex.com.cn/csindex-home"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
REFERER = "https://www.csindex.com.cn/"


def norm(code) -> str:
    return str(code).split(".")[0].strip().zfill(6)


def _fetch(url: str) -> bytes:
    url = quote(url, safe=":/?&=%#")
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": REFERER})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def _download(url: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 0:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(_fetch(url))


def _enclosure_url(ann_id: int) -> str:
    meta = json.loads(
        _fetch(f"{BASE}/announcement/queryAnnouncementById?id={ann_id}").decode("utf-8")
    )
    return meta["data"]["enclosureList"][0]["fileUrl"]


def _section(flat: str, start_re: str, end_re: str | None) -> str | None:
    m = re.search(start_re, flat)
    if not m:
        return None
    tail = flat[m.end():]
    if end_re is None:
        return tail
    e = re.search(end_re, tail)
    return tail[: e.start()] if e else tail


def parse_star50(pdf_path: Path) -> dict:
    """Return {'removed', 'added', 'reserve'} for a STAR 50 rebalance PDF.

    removed / added -> list[(code, symbol)] (equal length, interleaved columns)
    reserve         -> list[(rank, code, symbol)] (5, sorted by rank)
    """
    reader = PdfReader(str(pdf_path))
    flat = re.sub(r"\s+", " ", "\n".join((pg.extract_text() or "") for pg in reader.pages))

    sec = _section(flat, r"科创\s*50\s*指数样本调整名单", r"科创\s*50\s*指数备选名单")
    pairs = re.findall(r"(\d{6})\s+([^\d]+?)(?=\s+\d{6}\b|\s*$)", sec or "")
    codes = [c for c, _ in pairs]
    names = [n.strip() for _, n in pairs]
    removed = list(zip(codes[0::2], names[0::2]))
    added = list(zip(codes[1::2], names[1::2]))

    rsec = _section(flat, r"科创\s*50\s*指数备选名单", None)
    trips = re.findall(
        r"(\d{1,2})\s+(\d{6})\s+([^\d]+?)(?=\s+\d{1,2}\s+\d{6}\b|\s*$)", rsec or ""
    )
    reserve = sorted((int(rk), c, n.strip()) for rk, c, n in trips)

    return {"removed": removed, "added": added, "reserve": reserve}


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    out_dir = ROOT / "official" / "star50"
    out_dir.mkdir(parents=True, exist_ok=True)

    for period in PERIODS:
        pdf = RAW / f"adjust_{period}.pdf"
        _download(_enclosure_url(ANNOUNCEMENTS[period]), pdf)
        parsed = parse_star50(pdf)
        r, a, v = parsed["removed"], parsed["added"], parsed["reserve"]
        assert len(r) == len(a) and len(r) <= 3, (period, len(r), len(a))
        assert len(v) == 5, (period, len(v))
        assert not (set(c for c, _ in r) & set(c for c, _ in a)), f"{period} overlap"

        rows = [(("调出", "", norm(c), s)) for c, s in r]
        rows += [(("调入", "", norm(c), s)) for c, s in a]
        rows += [(("备选", rk, norm(c), s)) for rk, c, s in v]
        adj = pd.DataFrame(rows, columns=["direction", "rank", "code", "symbol"])
        adj.to_csv(out_dir / f"{period}_adjustment.csv", index=False)
        print(f"{period}: 调出 {len(r)} / 调入 {len(a)} / 备选 {len(v)} -> "
              f"official/star50/{period}_adjustment.csv")


if __name__ == "__main__":
    main()
