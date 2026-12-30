"""CSI 500 periodic rebalancing runner — all 8 periods (2023-06 .. 2026-12).

For each period P it computes the two code sets `selection.run()` needs:

  - csi300_codes     = the OFFICIAL CSI 300 membership at P, reconstructed as
        data/<P>/old_members.csv  −  removed  +  added
        (from official/<P>_adjustment.csv). §2.1 excludes these from the
        CSI 500 sample space.
  - csi500_old_codes = the CSI 500 membership at the PREVIOUS rebalance
        (the buffer / "old member" set), read from the official pre-rebalance
        snapshot data/<P>/000905.SH_old_members.csv (from the archive data
        package; 500 names, .SH/.SZ suffix).

Every period with a snapshot therefore uses the official prior list.  The 2026
periods have no snapshot, so their prior is forward-chained from official data:
`after(P) = before(P) − 调出(P) + 调入(P)` using
`official/csi500/<P>_adjustment.csv` (which exists for all 8 periods).  This is
derived entirely from official data, NOT from our predicted output, so our own
prediction errors do not leak into the prior.

Date parameters follow the same data-review cutoff (数据考察截止日) derivation as
CSI 300 (see csi300/source_historical.py).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd

from csi500 import selection


# cutoff date -> (chinext_star_cutoff, other_cutoff, resume_threshold)
PERIODS = {
    "2023-06": ("2022-04-30", "2023-01-30", "2023-01-30"),
    "2023-12": ("2022-10-31", "2023-07-31", "2023-07-31"),
    "2024-06": ("2023-04-30", "2024-01-30", "2024-01-30"),
    "2024-12": ("2023-10-31", "2024-07-31", "2024-07-31"),
    "2025-06": ("2024-04-30", "2025-01-30", "2025-01-30"),
    "2025-12": ("2024-10-31", "2025-07-31", "2025-07-31"),
    "2026-06": ("2025-04-30", "2026-01-30", "2026-01-30"),
    "2026-12": ("2025-10-31", "2026-07-31", "2026-07-31"),
}


def norm(code):
    return str(code).split(".")[0].strip().zfill(6)


def official_csi300_final(period):
    """Official CSI 300 membership at `period` = old − 调出 + 调入."""
    old = pd.read_csv(ROOT / f"data/{period}/old_members.csv", dtype={"code": "string"})
    olds = {norm(c) for c in old["code"]}

    adj = pd.read_csv(
        ROOT / f"official/{period}_adjustment.csv", dtype={"code": "string"}
    )
    removed = {norm(c) for c in adj.loc[adj["direction"] == "调出", "code"]}
    added = {norm(c) for c in adj.loc[adj["direction"] == "调入", "code"]}
    return (olds - removed) | added


def official_csi500_adjustment(period):
    """Official CSI 500 调出 / 调入 code sets at `period`."""
    adj = pd.read_csv(
        ROOT / f"official/csi500/{period}_adjustment.csv", dtype={"code": "string"}
    )
    removed = {norm(c) for c in adj.loc[adj["direction"] == "调出", "code"]}
    added = {norm(c) for c in adj.loc[adj["direction"] == "调入", "code"]}
    return removed, added


def load_prior_csi500(period):
    """Official seed for the prior CSI 500 members, else None.

    Reads the pre-rebalance snapshot 000905.SH_old_members.csv (the official
    prior membership).  We deliberately do NOT use csi500_old_members.csv:
    that file is backward-chained from the semi-annual PDFs, which omit
    temporary (临时) adjustments, so it silently drops names that moved via
    an off-cycle removal (e.g. 601198 东兴证券, 600079 人福医药).
    """
    seed = ROOT / f"data/{period}/000905.SH_old_members.csv"
    if not seed.exists():
        return None
    old = pd.read_csv(seed, dtype={"code": "string"})
    return {norm(c) for c in old["code"]}


def main():
    chained = set()  # bootstrap: no official 2022-12 CSI 500 list in the repo
    for period, (cs, other, resume) in PERIODS.items():
        prior = load_prior_csi500(period)
        if prior is None:
            prior = chained

        constituents, reserve, n_added, n_removed = selection.run(
            ROOT / f"predictions/{period}/inputs.csv",
            ROOT / f"predictions/{period}/csi500_output.csv",
            ROOT / f"predictions/{period}/csi500_reserve.csv",
            chinext_star_cutoff=cs,
            other_cutoff=other,
            resume_threshold=resume,
            csi300_codes=official_csi300_final(period),
            csi500_old_codes=prior,
            period=period,
        )
        # advance the OFFICIAL chain (not our output): after = before − 调出 + 调入
        removed, added = official_csi500_adjustment(period)
        chained = (prior - removed) | added

        source = "seed" if load_prior_csi500(period) is not None else "derived"
        print(
            f"{period}: {len(constituents)} members, reserve {len(reserve)} | "
            f"added {n_added}, removed {n_removed} | prior={source}({len(prior)})"
        )


if __name__ == "__main__":
    main()
