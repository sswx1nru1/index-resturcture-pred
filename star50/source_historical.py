"""STAR 50 periodic rebalancing runner — 6 periods (2023-06 .. 2025-12).

Inputs:  data/<period>/000688.SH_inputs.csv  (whole-market table, is_old_member
         already marks STAR 50's prior members; the sample space is cut down to
         the STAR Market in selection.run()).

The listing-age floor (§3.1.i) starts at "> 6 months" and moves to
"> 12 months" once 100–150 STAR securities have been listed > 12 months. The
official index empirically kept the "> 6 months" floor through the 2024-06
review: the 2023-06 / 2023-12 / 2024-06 reviews all admitted sub-12-month names
(华大智造 7.6mo, 中无人机 10.0mo, 百利天恒 9.8mo, 芯联集成 11.7mo), none of
which rank top-5/top-3 by since-listing market cap — so they entered through the
ordinary floor, NOT the §3.1.ii/iii fast-entry exceptions. From the 2024-12
review the "> 12 months" floor applies (from 2025-06 a 10.6-month name that
ranked inside the top 50, 达梦数据, was no longer admitted).

listing_cutoff is therefore the data-review cutoff minus 6 months for
2023-06..2024-06 and minus 12 months for 2024-12..2025-12.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from star50 import selection

# period -> listing_cutoff (data-review cutoff minus the §3.1.i listing floor)
PERIODS = {
    "2023-06": "2022-10-31",   # > 6 months  (2023-04-30 − 6mo)
    "2023-12": "2023-04-30",   # > 6 months  (2023-10-31 − 6mo)
    "2024-06": "2023-10-31",   # > 6 months  (2024-04-30 − 6mo)
    "2024-12": "2023-10-31",   # > 12 months (2024-10-31 − 12mo); transition — no adds either way
    "2025-06": "2024-04-30",   # > 12 months (2025-04-30 − 12mo)
    "2025-12": "2024-10-31",   # > 12 months (2025-10-31 − 12mo)
}

for period, listing_cutoff in PERIODS.items():
    constituents, reserve, n_added, n_removed = selection.run(
        ROOT / f"data/{period}/000688.SH_inputs.csv",
        ROOT / f"predictions/{period}/star50_output.csv",
        ROOT / f"predictions/{period}/star50_reserve.csv",
        listing_cutoff=listing_cutoff,
        period=period,
    )
    print(
        f"{period}: {len(constituents)} members, reserve {len(reserve)} | "
        f"added {n_added}, removed {n_removed} | listed<={listing_cutoff}"
    )
