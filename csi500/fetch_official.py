"""Download + parse OFFICIAL CSI 500 rebalance data from csindex.com.cn.

The CSI website (https://www.csindex.com.cn) is a Vue SPA whose static HTML
cannot be scraped with a plain GET (it returns an empty app shell).  The data
is nonetheless fully public behind two JSON endpoints, reachable with a normal
`User-Agent` + `Referer` header:

  1.  Announcement list  POST /csindex-home/announcement/queryAnnouncementByVo
  2.  Announcement detail GET  /csindex-home/announcement/queryAnnouncementById?id=<id>
      -> data.enclosureList[] (the "附件：部分指数样本调整名单.pdf" — Appendix:
         Sample Adjustment List — for each of the 8 semi-annual rebalances,
         2023-06 .. 2026-12).
  3.  Index related materials GET
        /csindex-home/indexInfo/index-details-data?indexCode=000905&fileLang=2
      -> data["样本列表"][0].filePath  (the current full 500-name constituent
         list, an .xls file).

This script:

  * downloads the 8 rebalance PDFs and the current constituent list,
  * parses each PDF's "中证 500 指数样本调整名单" (remove 50 / add 50) and
    "中证 500 指数备选名单" (reserve 25, ranked),
  * reconstructs the *prior* (pre-rebalance) membership of every period by
    chaining backwards from the current list:
        before(P) = after(P) + removed(P) - added(P)
        after(prev) = before(P)
  * writes:
        official/csi500/<period>_adjustment.csv   (direction,rank,code,symbol)
        data/<period>/csi500_old_members.csv      (code,symbol)

NOTE (2026-12): the `csi500_old_members.csv` files written here are a
backward-chained reconstruction and omit temporary (off-cycle) adjustments, so the
prediction pipeline does NOT read them.  `load_prior_csi500` reads the official
archive snapshot `data/<period>/000905.SH_old_members.csv` instead (2023-06 ..
2025-12) and chains from the previous period's predicted output only for 2026.

Run:  .venv/bin/python -m csi500.fetch_official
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

RAW = ROOT / "official" / "csi500" / "_raw"

# Semi-annual rebalances, oldest -> newest.  Each `pdf` is the "附件：部分指数
# 样本调整名单" (Appendix: Sample Adjustment List) enclosure of that period's
# adjustment announcement.
PERIODS = (
    "2023-06", "2023-12", "2024-06", "2024-12",
    "2025-06", "2025-12", "2026-06", "2026-12",
)

PDFS = {
    "2023-06": "https://oss-ch.csindex.com.cn/notice/20230526172747-附件：部分指数样本调整名单.pdf",
    "2023-12": "https://oss-ch.csindex.com.cn/notice/20231124170025-附件：部分指数样本调整名单.pdf",
    "2024-06": "https://oss-ch.csindex.com.cn/notice/20240531170829-附件：部分指数样本调整名单.pdf",
    "2024-12": "https://oss-ch.csindex.com.cn/notice/20241129172348-附件：部分指数样本调整名单.pdf",
    "2025-06": "https://oss-ch.csindex.com.cn/notice/20250530154409-附件：部分指数样本调整名单.pdf",
    "2025-12": "https://oss-ch.csindex.com.cn/notice/20251128165753-附件：部分指数样本调整名单.pdf",
    "2026-06": "https://oss-ch.csindex.com.cn/notice/20260529155822-附件：部分指数样本调整名单.pdf",
    "2026-12": "https://oss-ch.csindex.com.cn/notice/20261127153013-附件：部分指数样本调整名单.pdf",
}

BASE = "https://www.csindex.com.cn/csindex-home"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
REFERER = "https://www.csindex.com.cn/"


def norm(code) -> str:
    return str(code).split(".")[0].strip().zfill(6)


def _fetch(url: str) -> bytes:
    url = quote(url, safe=":/?&=%#")  # percent-encode CJK in OSS file names
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Referer": REFERER,
    })
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def _download(url: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 0:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(_fetch(url))


def _section(flat: str, start_re: str, end_re: str) -> str | None:
    m = re.search(start_re, flat)
    if not m:
        return None
    tail = flat[m.end():]
    e = re.search(end_re, tail)
    return tail[: e.start()] if e else tail


def parse_pdf(pdf_path: Path) -> dict:
    """Return {'removed', 'added', 'reserve'} for a rebalance PDF.

    removed / added  -> list[(code, symbol)] (50 each, in PDF order)
    reserve          -> list[(rank, code, symbol)] (25, sorted by rank)
    """
    reader = PdfReader(str(pdf_path))
    flat = re.sub(r"\s+", " ", "\n".join((pg.extract_text() or "") for pg in reader.pages))

    # --- 调出 / 调入 table ------------------------------------------------
    # Layout: 调出名单 (left col) | 调入名单 (right col), rows interleaved as
    #   out_code out_name in_code in_name  out_code out_name in_code in_name ...
    sec = _section(flat, r"中证\s*500\s*指数样本调整名单", r"中证\s*1000\s*指数样本调整名单")
    pairs = re.findall(r"(\d{6})\s+([^\d]+?)(?=\s+\d{6}\b|\s*$)", sec or "")
    codes = [c for c, _ in pairs]
    names = [n.strip() for _, n in pairs]
    removed = list(zip(codes[0::2], names[0::2]))
    added = list(zip(codes[1::2], names[1::2]))

    # --- 备选名单 ---------------------------------------------------------
    # Layout: rank code name (two interleaved columns), e.g. 1 x y 14 a b 2 ...
    rsec = _section(flat, r"中证\s*500\s*指数备选名单", r"中证\s*1000\s*指数备选名单")
    trips = re.findall(
        r"(\d{1,2})\s+(\d{6})\s+([^\d]+?)(?=\s+\d{1,2}\s+\d{6}\b|\s*$)", rsec or ""
    )
    reserve = sorted((int(rk), c, n.strip()) for rk, c, n in trips)

    return {"removed": removed, "added": added, "reserve": reserve}


def fetch_current_constituents() -> pd.DataFrame:
    """Current (post 2026-12) full CSI 500 list, from the 样本列表 .xls file."""
    meta = json.loads(_fetch(
        f"{BASE}/indexInfo/index-details-data?indexCode=000905&fileLang=2"
    ).decode("utf-8"))
    file_path = meta["data"]["样本列表"][0]["filePath"]
    xls = RAW / "000905cons.xls"
    _download(file_path, xls)
    df = pd.read_excel(xls, engine="calamine")
    df["code"] = df["成份券代码Constituent Code"].astype(str).str.zfill(6)
    df["symbol"] = df["成份券名称Constituent Name"]
    return df


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)

    # 1. parse every rebalance PDF ------------------------------------------
    parsed = {}
    for period in PERIODS:
        pdf = RAW / f"adjust_{period}.pdf"
        _download(PDFS[period], pdf)
        parsed[period] = parse_pdf(pdf)
        r, a, v = parsed[period]["removed"], parsed[period]["added"], parsed[period]["reserve"]
        assert len(r) == 50 and len(a) == 50 and len(v) == 25, period
        assert not (set(c for c, _ in r) & set(c for c, _ in a)), f"{period} overlap"

    # 2. current full list (membership AFTER the 2026-12 rebalance) ----------
    cur = fetch_current_constituents()
    assert len(cur) == 500, f"current list has {len(cur)} rows, expected 500"
    after = {"2026-12": {norm(c) for c in cur["code"]}}

    # 3. chain backwards: before(P) = after(P) + 调出(P) - 调入(P) -----------
    #    NOTE: the semi-annual PDFs do NOT list "temporary" (临时) adjustments
    #    that occur between regular rebalances (e.g. 600363 联创光电 was 调入 in
    #    2025-06 then temp-removed before 2025-12).  Those cause a handful of
    #    stocks (< 0.5% of 500) of drift in the reconstructed prior-membership
    #    sets.  We warn rather than fail: the drift is immaterial for the
    #    buffer / universe-relaxation / liquidity-relaxation use of this set.
    before: dict[str, set[str]] = {}
    for i in range(len(PERIODS) - 1, -1, -1):
        p = PERIODS[i]
        removed = {norm(c) for c, _ in parsed[p]["removed"]}
        added = {norm(c) for c, _ in parsed[p]["added"]}
        before[p] = (after[p] | removed) - added
        drift = len(before[p]) - 500
        if drift:
            print(f"  WARN {p}: reconstructed prior = {len(before[p])} "
                  f"(drift {drift:+d}; temporary-adjustment noise)")
        if i > 0:
            after[PERIODS[i - 1]] = before[p]

    # 4. write outputs ------------------------------------------------------
    # Full code -> symbol map: current list + every PDF 调出/调入/备选 name,
    # so symbols survive even for names that left the index in earlier periods.
    sym_map = {norm(c): s for c, s in zip(cur["code"], cur["symbol"])}
    for p in PERIODS:
        for code, sym in parsed[p]["removed"] + parsed[p]["added"]:
            sym_map[norm(code)] = sym
        for _, code, sym in parsed[p]["reserve"]:
            sym_map.setdefault(norm(code), sym)

    for p in PERIODS:
        r, a, v = parsed[p]["removed"], parsed[p]["added"], parsed[p]["reserve"]

        rows = []
        for code, sym in r:
            rows.append(("调出", "", norm(code), sym))
        for code, sym in a:
            rows.append(("调入", "", norm(code), sym))
        for rank, code, sym in v:
            rows.append(("备选", rank, norm(code), sym))
        adj = pd.DataFrame(rows, columns=["direction", "rank", "code", "symbol"])
        out_dir = ROOT / "official" / "csi500"
        out_dir.mkdir(parents=True, exist_ok=True)
        adj.to_csv(out_dir / f"{p}_adjustment.csv", index=False)

        old = pd.DataFrame(
            [{"code": norm(c), "symbol": sym_map.get(norm(c), "")}
             for c in sorted(before[p])],
            columns=["code", "symbol"],
        )
        data_dir = ROOT / "data" / p
        data_dir.mkdir(parents=True, exist_ok=True)
        old.to_csv(data_dir / "csi500_old_members.csv", index=False)

        print(
            f"{p}: 调出 {len(r)} / 调入 {len(a)} / 备选 {len(v)} | "
            f"prior members {len(before[p])}"
        )

    # 5. verify the chain is self-consistent with the current list ----------
    print("\nchain check: forward-reconstruct 2026-12 from 2023-06 prior:")
    rebuilt = before["2023-06"]
    for p in PERIODS:
        removed = {norm(c) for c, _ in parsed[p]["removed"]}
        added = {norm(c) for c, _ in parsed[p]["added"]}
        rebuilt = (rebuilt - removed) | added
        print(f"  after {p}: {len(rebuilt)}")
    diff = rebuilt ^ after["2026-12"]
    if diff:
        print(f"  WARN: {len(diff)} temporary-adjustment stocks differ from "
              f"the current list (expected, see note above): {sorted(diff)}")
    else:
        print("  OK: forward chain reproduces the current official 500-name list.")


if __name__ == "__main__":
    main()
