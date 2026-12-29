"""Build blacklist_combined.xlsx — CSI 300 + CSI 500 qualitative blacklists in one sheet.

Mirrors the format of csi300/blacklist.xlsx (Code, Name, Times excluded,
Periods, Verdict, News/support) but adds an `Index` column so both indices'
entries live side by side.

Verdicts:
  * "Blacklist (confirmed)" — active in selection.py::BLACKLIST (gate applied).
  * "Likely / associated"    — strong signal, not yet in the gate.
  * "Unknown"                — recurring false-positive, no violation pinned yet.
  * "Not a blacklist"        — explicitly excluded (sorting error / deferral).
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
    ("CSI 500", "601198", "东兴证券", 7,
     "2023-06, 2023-12, 2024-06, 2024-12, 2025-06, 2025-12, 2026-06",
     "Blacklist (confirmed)",
     "Sponsor of 泽达易盛 (STAR Market's first fraudulent IPO), CSRC filing 2023-03-31"),
    ("CSI 500", "600079", "人福医药", 6,
     "2023-06, 2023-12, 2024-06, 2024-12, 2025-06, 2025-12",
     "Blacklist (confirmed)",
     "Controlling shareholder 当代集团's irregular fund occupation / guarantees; 2025 internal-control adverse opinion → ST, public reprimand"),
    ("CSI 500", "002555", "三七互娱", 4,
     "2025-06, 2025-12, 2026-06, 2026-12",
     "Blacklist (confirmed)",
     "Company + actual controller disclosure violations, filing 2023-06-28"),

    # ----------------------- CSI 300 pending / excluded -----------------------
    ("CSI 300", "600487", "亨通光电", 2,
     "2026-06, 2026-12",
     "Likely / associated",
     "Named in 隋田力 network, but exited index before the blowup"),
    ("CSI 300", "603198", "迎驾贡酒", 2,
     "2024-06, 2024-12",
     "Unknown", ""),
    ("CSI 300", "601825", "沪农商行", 2,
     "2024-06, 2024-12",
     "Unknown", ""),
    ("CSI 300", "600673", "东阳光", 2,
     "2026-06, 2026-12",
     "Unknown", "Company-level violation record exists; exact penalty not yet pinned"),
    ("CSI 300", "600702", "舍得酒业", 1,
     "2023-06",
     "Unknown", ""),
    ("CSI 300", "601136", "首创证券", 1,
     "2024-06",
     "Unknown", ""),
    ("CSI 300", "002625", "光启技术", 1,
     "2025-06",
     "Unknown", "Restructuring / abnormal volatility"),
    ("CSI 300", "300475", "香农芯创", 1,
     "2026-12",
     "Unknown", "Restructuring / abnormal volatility"),
    ("CSI 300", "603268", "恒力重工 (松发股份)", 1,
     "2026-06",
     "Not a blacklist",
     "Deferred one period — predicted 2026-06, officially admitted 2026-12"),

    # ----------------------- CSI 500 pending / excluded -----------------------
    ("CSI 500", "600256", "广汇能源", 1,
     "2025-12",
     "Likely / associated",
     "Already CSI 300 blacklist (controlling shareholder administrative penalty 2023-04); CSI 500 FP 2025-12 #43 — priority candidate"),
    ("CSI 500", "600779", "水井坊", 6,
     "2023-06, 2023-12, 2024-06, 2024-12, 2025-06, 2025-12",
     "Unknown", ""),
    ("CSI 500", "600559", "老白干酒", 3,
     "2023-06, 2023-12, 2024-06",
     "Unknown", ""),
    ("CSI 500", "600702", "舍得酒业", 3,
     "2024-06, 2024-12, 2025-06",
     "Unknown", ""),
    ("CSI 500", "000799", "酒鬼酒", 2,
     "2023-12, 2024-06",
     "Unknown", ""),
    ("CSI 500", "002602", "世纪华通", 2,
     "2023-12, 2024-12",
     "Unknown", "ST 2025-06"),
    ("CSI 500", "600872", "中炬高新", 2,
     "2023-06, 2023-12",
     "Unknown", ""),
    ("CSI 500", "600705", "中航产融", 2,
     "2024-06, 2024-12",
     "Unknown", ""),
    ("CSI 500", "603198", "迎驾贡酒", 2,
     "2025-12, 2026-06",
     "Unknown", ""),
    ("CSI 500", "600363", "联创光电 (ST联光)", 2,
     "2025-12, 2026-06",
     "Unknown", "ST (ST联光) from 2025-12"),
    ("CSI 500", "300779", "惠城环保", 2,
     "2025-12, 2026-06",
     "Unknown", ""),
    ("CSI 500", "300347", "泰格医药", 2,
     "2026-06, 2026-12",
     "Unknown", ""),
    ("CSI 500", "688585", "上纬新材", 2,
     "2026-06, 2026-12",
     "Unknown", ""),
    ("CSI 500", "603613", "国联股份", 2,
     "2023-12, 2024-06",
     "Not a blacklist",
     "In official reserve 2025-06/12 → sorting error, NOT blacklist"),
    ("CSI 500", "688110", "东芯股份", 2,
     "2026-06, 2026-12",
     "Not a blacklist",
     "In official reserve 2025-12 → sorting error, NOT blacklist"),
]

VERDICT_ORDER = {
    "Blacklist (confirmed)": 0,
    "Likely / associated": 1,
    "Unknown": 2,
    "Not a blacklist": 3,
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
