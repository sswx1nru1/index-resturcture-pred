"""Download + parse OFFICIAL SSE 50 (上证50 / 000016.SH) rebalance data.

SSE 50 is rebalanced semi-annually (June / December). The adjustment lists are
published inside the SSE announcement
《关于上证50、上证180、上证380等指数定期调整结果的公告》 whose enclosure is the
PDF `附件：部分指数样本调整名单.pdf` (the SAME file also carries SSE 180,
SSE 380 and STAR 50 — see `star50/fetch_official.py`).

Each PDF contains, for SSE 50:

    SSE 50 sample-adjustment list:  removal list (code + name) | addition list (code + name)

Note: unlike the CSI series (and STAR 50), the SSE 50 announcement PDF does
**not** publish a reserve list, so only removals / additions are extracted here.

The announcement IDs for the 6 periods (2023-06 .. 2025-12) were discovered via:

    POST /csindex-home/announcement/queryAnnouncementByVo
        {"lang":"cn","classlist":["index"],"indexlist":["sse_index"],
         "page":{...,"rows":50},"related_topics":["index_rebalance"],
         "typelist":["announcement"]}

and the enclosure URL via:

    GET /csindex-home/announcement/queryAnnouncementById?id=<id>
        -> data.enclosureList[0].fileUrl

Writes:  official/sse50/<period>_adjustment.csv   (direction, rank, code, symbol)

Run:  .venv/bin/python -m sse50.fetch_official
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

# Raw PDFs are shared with star50 (both indexes live in the same attachment).
RAW = ROOT / "official" / "sse" / "_raw"

PERIODS = ("2023-06", "2023-12", "2024-06", "2024-12", "2025-06", "2025-12")

# Semi-annual adjustment announcement id -> period.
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
    url = quote(url, safe=":/?&=%#")  # percent-encode CJK in OSS file names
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


def parse_sse50(pdf_path: Path) -> dict:
    """Return {'removed': [(code, symbol), ...], 'added': [(code, symbol), ...]}.

    removed / added are equal length (a pure swap); the PDF lays out the removal
    list (left column) and addition list (right column) as interleaved rows:
        out_code out_name in_code in_name  out_code out_name in_code in_name ...
    """
    reader = PdfReader(str(pdf_path))
    flat = re.sub(r"\s+", " ", "\n".join((pg.extract_text() or "") for pg in reader.pages))

    sec = _section(flat, r"上证\s*50\s*指数样本调整名单", r"上证\s*180\s*指数样本调整名单")
    pairs = re.findall(r"(\d{6})\s+([^\d]+?)(?=\s+\d{6}\b|\s*$)", sec or "")
    codes = [c for c, _ in pairs]
    names = [n.strip() for _, n in pairs]
    removed = list(zip(codes[0::2], names[0::2]))
    added = list(zip(codes[1::2], names[1::2]))
    return {"removed": removed, "added": added}


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    out_dir = ROOT / "official" / "sse50"
    out_dir.mkdir(parents=True, exist_ok=True)

    for period in PERIODS:
        pdf = RAW / f"adjust_{period}.pdf"
        _download(_enclosure_url(ANNOUNCEMENTS[period]), pdf)
        parsed = parse_sse50(pdf)
        r, a = parsed["removed"], parsed["added"]
        assert len(r) == len(a) and len(r) in (4, 5), (period, len(r), len(a))
        assert not (set(c for c, _ in r) & set(c for c, _ in a)), f"{period} overlap"

        rows = [(("调出", "", norm(c), s)) for c, s in r]
        rows += [(("调入", "", norm(c), s)) for c, s in a]
        adj = pd.DataFrame(rows, columns=["direction", "rank", "code", "symbol"])
        adj.to_csv(out_dir / f"{period}_adjustment.csv", index=False)
        print(f"{period}: 调出 {len(r)} / 调入 {len(a)} -> "
              f"official/sse50/{period}_adjustment.csv")


if __name__ == "__main__":
    main()
