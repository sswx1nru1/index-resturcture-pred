"""STAR 50 periodic rebalancing runner — 6 periods (2023-06 .. 2025-12).

Inputs:  data/<period>/000688.SH_inputs.csv  (whole-market table, is_old_member
         already marks STAR 50's prior members; the sample space is cut down to
         the STAR Market in selection.run()).

The listing-age gate (§3.1.i) is "> 12 months" at the data-review cutoff, so
listing_cutoff = data-review cutoff minus 12 months (same derivation as the
CSI 300/500 `chinext_star_cutoff`).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from star50 import selection

# period -> listing_cutoff (data-review cutoff minus 12 months)
PERIODS = {
    "2023-06": "2022-04-30",
    "2023-12": "2022-10-31",
    "2024-06": "2023-04-30",
    "2024-12": "2023-10-31",
    "2025-06": "2024-04-30",
    "2025-12": "2024-10-31",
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
