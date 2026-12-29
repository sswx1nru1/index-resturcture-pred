"""STAR 50 (科创50 / 000688.SH) periodic rebalancing — selection logic.

Rules follow 《上证科创板50成份指数编制方案》 (STAR 50 Index Methodology, V1.1,
2020-12):

  - §3.1 sample space = securities listed on the STAR Market (incl. depositary
    receipts) that have been listed for more than 6 months, moving to more than
    12 months once 100–150 STAR securities have >12 months listing. Empirically
    the official index kept the "> 6 months" floor through the 2024-06 review
    and applied "> 12 months" from 2024-12 — see the runner for the per-period
    `listing_cutoff`. Excludes names under delisting risk warning / with major
    legal violations, major operating problems, or severely abnormal market
    behaviour.
  - §3.2(1) liquidity: rank by the previous year's daily-average turnover and
    drop the bottom 10% (keep the top 90%).
  - §3.2(2) rank the remaining securities by the previous year's daily-average
    total market cap and take the top 50.
  - §5.1 buffer: candidate new samples ranked in the top 40 enter first, and
    existing samples ranked in the top 60 are kept first; the number of changes
    per review is in principle ≤ 10% (≤ 5 of 50). A reserve list is maintained
    at each periodic review.

Differences from CSI 300/500 (the shared `gates` helpers are reused, but the
pipeline is deliberately trimmed):

  - NO financial-loss screen — STAR Market loss-makers (-U names) stay eligible.
  - NO comprehensive rank — STAR 50 is pure market-cap selection after a single
    turnover cut.
  - NO long-suspension gate (not in the published methodology).

The §3.1.ii/iii fast-entry exceptions (top-5 by since-listing daily-average
total market cap with > 3 months listing, or top-3 with > 1 month) are NOT
implemented: across the 6 modelled reviews no official add came through them —
every sub-12-month add (华大智造, 中无人机, 百利天恒, 芯联集成) ranks far
outside the top-5 (19th, 39th, 45th, 27th respectively) and so entered via the
ordinary "> 6 months" floor instead. The ordinary floor is fully sufficient to
reproduce the official adds.
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from shared import gates

N = 50
BUFFER_NEW = 40
BUFFER_OLD = 60
MAX_SWAPS = 5
RESERVE_N = 5  # 10% of 50; the detailed rules do not state a size — TBD
LIQUIDITY_KEEP = 0.9  # §三.2(1): drop the bottom 10% by turnover

# §3.1 qualitative screen (major legal violations / delisting risk warning).
# Populated after news verification; empty for the first run.
#   code -> (first_period, last_period) inclusive
BLACKLIST = {}


def _true(s):
    return s.astype(str).str.upper().eq("TRUE")


def run(input_path, output_path, reserve_path, listing_cutoff,
        period=None, blacklist=BLACKLIST):
    """Run one STAR 50 period: read -> sample space -> select -> write.

    Returns (constituents, reserve, n_added, n_removed).

    listing_cutoff : listing date must be <= this date (§3.1.i, "> 12 months"
                     at the data-review cutoff). The runner passes
                     data-review-cutoff minus 12 months.
    """
    df = gates.load(input_path)
    original_old = set(df.loc[df["is_old_member"], "code"])

    # §3.1 sample space: STAR Market only.
    df = df[_true(df["is_star"])].reset_index(drop=True)

    # §3.1 exclusions: delisting risk warning (ST) / delisted.
    df = df[~_true(df["is_st"]) & ~_true(df["is_st_rqdata"]) & ~_true(df["is_exited"])]

    # Listing age (§3.1.i): the floor ("> 6 months" early, "> 12 months" from
    # 2024-12) is encoded in the runner's `listing_cutoff`. The gate constrains
    # NEW candidates only — sitting members (is_old_member) are exempt.
    cutoff = pd.to_datetime(listing_cutoff)
    df = df[(df["is_old_member"]) | (df["listed_date"] <= cutoff)].reset_index(drop=True)

    # STAR 50 has no suspension / loss gates — supply safe defaults so the
    # shared seat-filler has the columns it expects.
    df["exclude_new_susp"] = False
    df["priority_remove"] = False
    df["exclude_loss"] = False
    if blacklist and period is not None:
        df = gates.blacklist_screen(df, blacklist, period)
    else:
        df["exclude_blacklist"] = False

    df = gates.liquidity_filter(df, new_frac=LIQUIDITY_KEEP, old_frac=LIQUIDITY_KEEP)
    df = gates.rank_by_cap(df)

    constituents = gates.select(df, N, BUFFER_NEW, BUFFER_OLD, MAX_SWAPS)

    # STAR 50's liquidity rule (single 10% cut, no old-member relaxation) can drop
    # sitting members. Those vacancies are involuntary — they must be refilled so
    # the index keeps exactly 50 names, even when the voluntary swap cap (5) has
    # already been hit.
    if len(constituents) < N:
        is_old = df["is_old_member"]
        eligible = (~is_old) & ~df["exclude_new_susp"] & ~df["exclude_loss"] & ~df["exclude_blacklist"]
        selected = set(constituents["code"])
        extra = df[eligible & ~df["code"].isin(selected)].sort_values("rank").head(N - len(constituents))
        constituents = pd.concat([constituents, extra])
        constituents = constituents.sort_values("avg_market_cap", ascending=False).reset_index(drop=True)

    reserve = gates.reserve_list(df, constituents, n=RESERVE_N)

    out = constituents.drop(
        columns=["rank", "exclude_new_susp", "priority_remove",
                 "exclude_loss", "exclude_blacklist"],
        errors="ignore",
    )
    out.to_csv(output_path, index=False)
    reserve[gates.RESERVE_COLUMNS].to_csv(reserve_path, index=False)

    added = set(constituents["code"]) - original_old
    removed = original_old - set(constituents["code"])
    return constituents, reserve, len(added), len(removed)
