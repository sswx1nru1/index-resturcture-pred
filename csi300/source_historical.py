"""Historical six periods (2023—2025): set per-period date parameters and run selection.run().

Date parameters are derived from the data-review cutoff (数据考察截止日) in
《沪深300指数编制方案》(CSI 300 Index Methodology) §6.2:

  - June review   → data cutoff 04-30 (window 05-01 ~ 04-30)
  - December review → data cutoff 10-31 (window 11-01 ~ 10-31)

The three cutoffs passed to selection.run() follow §2.3.1 / §6.7:

  - chinext_star_cutoff : 科创板/创业板 must be listed > 1 year before the
    data cutoff  → data cutoff minus 1 year.
  - other_cutoff        : other boards must be listed > 1 quarter before the
    data cutoff (subject to the top-30 market-cap exception) → data cutoff
    minus 3 months.
  - resume_threshold    : a new name that had a > 25-trading-day consecutive
    halt may only enter 3 months after resuming → data cutoff minus 3 months.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from csi300 import selection

# cutoff date -> (chinext_star_cutoff, other_cutoff, resume_threshold)
PERIODS = {
    "2023-06": ("2022-04-30", "2023-01-30", "2023-01-30"),
    "2023-12": ("2022-10-31", "2023-07-31", "2023-07-31"),
    "2024-06": ("2023-04-30", "2024-01-30", "2024-01-30"),
    "2024-12": ("2023-10-31", "2024-07-31", "2024-07-31"),
    "2025-06": ("2024-04-30", "2025-01-30", "2025-01-30"),
    "2025-12": ("2024-10-31", "2025-07-31", "2025-07-31"),
}

for period, (chinext_star_cutoff, other_cutoff, resume_threshold) in PERIODS.items():
    constituents, reserve, n_added, n_removed = selection.run(
        ROOT / f"predictions/{period}/inputs.csv",
        ROOT / f"predictions/{period}/output.csv",
        ROOT / f"predictions/{period}/reserve.csv",
        chinext_star_cutoff=chinext_star_cutoff,
        other_cutoff=other_cutoff,
        resume_threshold=resume_threshold,
        period=period,
    )
    print(
        f"{period}: added {n_added}, removed {n_removed} | "
        f"chinext_star<={chinext_star_cutoff}, other<={other_cutoff}, resume<={resume_threshold}"
    )
