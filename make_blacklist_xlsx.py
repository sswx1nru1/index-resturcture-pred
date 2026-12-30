"""Build blacklist_combined.xlsx — CSI 300 + CSI 500 + SSE 50 + STAR 50
qualitative blacklists in one sheet.

Mirrors the format of csi300/blacklist.xlsx (Code, Name, Times excluded,
Periods, Verdict, News/support) but adds an `Index` column so all four indices'
entries live side by side.

Verdicts:
  * "Blacklist (confirmed)" — active in selection.py::BLACKLIST (gate applied).
  * "Potential blacklist"   — recurring false-positive NEVER officially added or
                              reserved (any period) → candidate for news verification.
  * "Likely / associated"   — strong indirect signal, not yet in the gate.
  * "Unknown"               — single false-positive, no violation pinned yet.
  * "Not a blacklist"       — official admits it (timing) or reserves it (sorting).
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent

# (index, code, name, times_excluded, periods, verdict, news)
ROWS: list[tuple[str, str, str, int, str, str, str]] = [
    # ----------------------- CSI 300 confirmed -----------------------
    ("CSI 300", "600522", "中天科技", 5,
     "2023-06, 2023-12, 2024-06, 2024-12, 2025-06",
     "Blacklist (confirmed)",
     "隋田力专网通信 financing-trade fraud, ~¥3.754bn exposure, blew up 2021-07"),
    ("CSI 300", "600256", "广汇能源", 4,
     "2023-06, 2023-12, 2024-06, 2024-12",
     "Blacklist (confirmed)",
     "Controlling shareholder 新疆广汇实业投资 (Xinjiang Guanghui) — filing 2022-10, administrative penalty 2023-04"),
    ("CSI 300", "601727", "上海电气", 3,
     "2023-12, 2024-12, 2025-12",
     "Blacklist (confirmed)",
     "First to blow (2021-05), ¥11.272bn exposure, CSRC administrative penalty 2022-12"),

    # ----------------------- CSI 500 confirmed -----------------------
    # NOTE: 601198 (东兴证券) and 600079 (人福医药) were previously listed here
    # as confirmed blacklist, but that was a DATA BUG, not a real violation gate.
    # The backward-chained prior-member list (csi500_old_members.csv) omitted the
    # temporary (off-cycle) adjustments, so these long-standing members were absent
    # from ALL prior lists and looked like "new adds the official list rejects".
    # With the official prior snapshots (000905.SH_old_members.csv) they are now
    # correctly 留任 — moved to "Not a blacklist" below. Only 002555 is a genuine
    # hard-reject (never a member, False×6 in the official list).
    ("CSI 500", "002555", "三七互娱", 4,
     "2025-06, 2025-12, 2026-06, 2026-12",
     "Blacklist (confirmed)",
     "Company + actual controller disclosure violations, filing 2023-06-28"),

    # ----------------------- CSI 300 potential blacklist -----------------------
    ("CSI 300", "600673", "东阳光", 2,
     "2026-06, 2026-12",
     "Potential blacklist",
     "Never officially added/reserved; company-level violation record exists, exact penalty not yet pinned"),
    ("CSI 300", "600702", "舍得酒业", 2,
     "2023-06, 2023-12",
     "Potential blacklist", ""),
    ("CSI 300", "603198", "迎驾贡酒", 2,
     "2024-06, 2024-12",
     "Potential blacklist", ""),
    ("CSI 300", "600487", "亨通光电", 2,
     "2026-06, 2026-12",
     "Likely / associated",
     "Named in 隋田力 network; never officially added/reserved in CSI 300"),

    # ----------------------- CSI 300 single-occurrence (watch) -----------------------
    ("CSI 300", "300475", "香农芯创", 1,
     "2026-12",
     "Unknown", "Restructuring / abnormal volatility"),

    # ----------------------- CSI 300 not a blacklist (timing / sorting) -----------------------
    ("CSI 300", "601825", "沪农商行", 2,
     "2024-06, 2024-12",
     "Not a blacklist",
     "Officially added 2025-06 → timing (predicted 1–2 periods early)"),
    ("CSI 300", "601136", "首创证券", 1,
     "2024-06",
     "Not a blacklist",
     "Officially added 2024-12 → timing"),
    ("CSI 300", "002625", "光启技术", 1,
     "2025-06",
     "Not a blacklist",
     "Officially added 2025-12 → timing; restructuring / abnormal volatility"),
    ("CSI 300", "603268", "恒力重工 (松发股份)", 1,
     "2026-06",
     "Not a blacklist",
     "Deferred one period — predicted 2026-06, officially admitted 2026-12"),
    ("CSI 300", "000988", "华工科技", 1,
     "2025-12",
     "Not a blacklist",
     "In official reserve 2025-12 (rank 1) then added 2026-06 → sorting"),
    ("CSI 300", "601916", "浙商银行", 1,
     "2023-06",
     "Not a blacklist",
     "In official reserve 2023-06 (rank 1) then added 2023-12 → sorting"),

    # ----------------------- CSI 500 potential blacklist -----------------------
    ("CSI 500", "600779", "水井坊", 6,
     "2023-06, 2023-12, 2024-06, 2024-12, 2025-06, 2025-12",
     "Potential blacklist", ""),
    ("CSI 500", "600559", "老白干酒", 3,
     "2023-06, 2023-12, 2024-06",
     "Potential blacklist", ""),
    ("CSI 500", "600702", "舍得酒业", 3,
     "2024-06, 2024-12, 2025-06",
     "Potential blacklist", ""),
    ("CSI 500", "000799", "酒鬼酒", 2,
     "2023-12, 2024-06",
     "Potential blacklist", ""),
    ("CSI 500", "002602", "世纪华通", 2,
     "2023-12, 2024-12",
     "Potential blacklist", "ST 2025-06"),
    ("CSI 500", "600705", "中航产融", 2,
     "2024-06, 2024-12",
     "Potential blacklist", ""),
    ("CSI 500", "603198", "迎驾贡酒", 2,
     "2025-12, 2026-06",
     "Potential blacklist", ""),
    ("CSI 500", "300779", "惠城环保", 2,
     "2025-12, 2026-06",
     "Potential blacklist", ""),
    ("CSI 500", "300347", "泰格医药", 2,
     "2026-06, 2026-12",
     "Potential blacklist", ""),
    ("CSI 500", "688585", "上纬新材", 2,
     "2026-06, 2026-12",
     "Potential blacklist", ""),

    # ----------------------- CSI 500 likely / associated -----------------------
    ("CSI 500", "600256", "广汇能源", 1,
     "2025-12",
     "Likely / associated",
     "Already CSI 300 blacklist (controlling shareholder administrative penalty 2023-04). CSI 500 FP 2025-12 #43 was officially added 2026-06 (timing), but as a confirmed violator it is still a candidate to extend the blacklist to CSI 500."),

    # ----------------------- CSI 500 single-occurrence (watch) -----------------------
    ("CSI 500", "000596", "古井贡酒", 1,
     "2026-12",
     "Unknown", ""),
    ("CSI 500", "002176", "江特电机", 1,
     "2023-06",
     "Unknown", ""),
    ("CSI 500", "300413", "芒果超媒", 1,
     "2026-12",
     "Unknown", ""),
    ("CSI 500", "600383", "金地集团", 1,
     "2023-12",
     "Unknown", ""),
    ("CSI 500", "600839", "四川长虹", 1,
     "2026-06",
     "Unknown", ""),
    ("CSI 500", "603369", "今世缘", 1,
     "2026-12",
     "Unknown", ""),

    # ----------------------- CSI 500 not a blacklist (timing / sorting) -----------------------
    ("CSI 500", "601198", "东兴证券", 7,
     "2023-06, 2023-12, 2024-06, 2024-12, 2025-06, 2025-12, 2026-06",
     "Not a blacklist",
     "DATA BUG (fixed): long-standing CSI 500 member, missing from the backward-chained prior list → looked like a recurring FP-add. Now 留任 for 2023-06..2025-12; the real off-cycle removal (~2026-10) is caught by the model in 2026-12."),
    ("CSI 500", "600079", "人福医药", 6,
     "2023-06, 2023-12, 2024-06, 2024-12, 2025-06, 2025-12",
     "Not a blacklist",
     "DATA BUG (fixed): long-standing CSI 500 member, missing from the backward-chained prior list → looked like a recurring FP-add. Now 留任 for 2023-06..2025-12; the ST removal (2025→ST, temp-removed 2026-01) is correctly caught by the ST gate in 2026-06."),
    ("CSI 500", "600363", "联创光电 (ST联光)", 2,
     "2025-12, 2026-06",
     "Not a blacklist",
     "Officially added 2025-06 then ST (ST联光) — we keep re-adding an ST name (ST data gap)"),
    ("CSI 500", "600872", "中炬高新", 2,
     "2023-06, 2023-12",
     "Not a blacklist",
     "Officially added 2024-06 → timing (predicted 2 periods early)"),
    ("CSI 500", "600487", "亨通光电", 1,
     "2024-06",
     "Not a blacklist",
     "Officially added 2024-12 → timing"),
    ("CSI 500", "600763", "通策医疗", 1,
     "2023-12",
     "Not a blacklist",
     "Officially added 2024-06 → timing"),
    ("CSI 500", "002271", "东方雨虹", 1,
     "2025-06",
     "Not a blacklist",
     "Officially added 2025-12 → timing"),
    ("CSI 500", "002583", "海能达", 1,
     "2025-06",
     "Not a blacklist",
     "Officially added 2025-12 → timing"),
    ("CSI 500", "601099", "太平洋", 1,
     "2024-06",
     "Not a blacklist",
     "Officially added 2024-12 → timing"),
    ("CSI 500", "603613", "国联股份", 2,
     "2023-12, 2024-06",
     "Not a blacklist",
     "In official reserve 2025-06/12 → sorting error, NOT blacklist"),
    ("CSI 500", "688110", "东芯股份", 2,
     "2026-06, 2026-12",
     "Not a blacklist",
     "In official reserve 2025-12 → sorting error, NOT blacklist"),
    ("CSI 500", "601777", "千里科技", 1,
     "2026-12",
     "Not a blacklist",
     "In official reserve 2024-12 → sorting error, NOT blacklist"),

    # ----------------------- SSE 50 potential blacklist -----------------------
    # NOTE: no news-verified (confirmed) blacklist exists for SSE 50. The two
    # recurring hard-reject names below are mega-cap blue chips — recurring
    # FP-adds driven by the SSE 180 prior-membership sample-space proxy, NOT by
    # any violation. Verify before ever promoting them to the gate.
    ("SSE 50", "601138", "工业富联", 5,
     "2023-12, 2024-06, 2024-12, 2025-06, 2025-12",
     "Potential blacklist",
     "Never officially added/reserved. No violation known — recurring FP-add is a sample-space proxy artifact (low free-float), not a news exclusion; verify."),
    ("SSE 50", "600919", "江苏银行", 4,
     "2024-06, 2024-12, 2025-06, 2025-12",
     "Potential blacklist",
     "Never officially added/reserved. No violation known — recurring FP-add is a sample-space proxy artifact; verify."),

    # ----------------------- SSE 50 single-occurrence (watch) -----------------------
    ("SSE 50", "601688", "华泰证券", 1,
     "2024-06",
     "Unknown",
     "Single FP-add, never officially added/reserved"),

    # ----------------------- SSE 50 not a blacklist (timing) -----------------------
    ("SSE 50", "600104", "上汽集团", 1,
     "2025-06",
     "Not a blacklist",
     "Officially added 2025-12 → timing"),
    ("SSE 50", "603019", "中科曙光", 1,
     "2025-06",
     "Not a blacklist",
     "Officially added 2025-12 → timing"),

    # ----------------------- STAR 50 -----------------------
    # No blacklist entries. After the §3.1 listing-age-floor fix ("> 6 months"
    # through 2024-06, "> 12 months" from 2024-12) STAR 50 reproduces add / remove
    # / reserve at 100% in all six periods, so it has zero false-positive adds and
    # nothing to watch. The former single-hit "Unknown" FP-adds (华秦科技 688281,
    # 厦钨新能 688778 in 2023-06) were artifacts of the old uniform "> 12 months"
    # gate — it blocked the correct sub-12-month adds and backfilled wrongly — not
    # real blacklist candidates, so they are dropped.

    # The seven former "Not a blacklist (sorting)" rows (拓荆科技, 奥特维, 神州细胞-U,
    # 孚能科技, 唯捷创芯, 信科移动, 惠泰医疗) were pre-fix reserve-order artefacts: the old
    # "> 12 months" gate wrongly ADDed them while official only RESERVEd them. After the fix
    # they are predicted correctly (in our reserve AND the official reserve, never added), so
    # they are no longer false positives at all and are dropped — STAR 50 contributes no rows.
]

VERDICT_ORDER = {
    "Blacklist (confirmed)": 0,
    "Potential blacklist": 1,
    "Likely / associated": 2,
    "Unknown": 3,
    "Not a blacklist": 4,
}


def build() -> pd.DataFrame:
    rows = sorted(ROWS, key=lambda r: (VERDICT_ORDER[r[5]], -r[3], r[1]))
    df = pd.DataFrame(rows, columns=[
        "Index", "Code", "Name", "Times excluded", "Periods", "Verdict", "News / support",
    ])
    return df


def main() -> None:
    df = build()
    out = ROOT / "blacklist_combined.xlsx"
    df.to_excel(out, sheet_name="blacklist", index=False)

    n_conf = (df["Verdict"] == "Blacklist (confirmed)").sum()
    print(df.groupby(["Index", "Verdict"]).size().to_string())
    print(f"\nconfirmed blacklist entries: {n_conf}")
    print(f"written {out} ({len(df)} rows)")


if __name__ == "__main__":
    main()
