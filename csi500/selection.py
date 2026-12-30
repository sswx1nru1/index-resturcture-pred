"""CSI 500 periodic rebalancing — selection logic.

Index-specific constants and the CSI 500 pipeline. The shared universe gates
live in `shared.gates`; this module adds the CSI-500-only steps from
《中证200、中证500、中证700和中证800指数编制方案》(Methodology for the CSI 200/500/700/800
Indices, V1.2, 2022-05):

  - §(2.1) drop CSI 300 members + securities ranked top 300 by past-year
            daily-average total market cap.
  - §(2.2) liquidity: drop securities in the bottom 20% by daily-average
            turnover (keep top 80%); old members in the top 90% by turnover may
            take part in the cap ranking (keep top 90%).
  - §(2.3) rank the remaining securities by past-year daily-average total
            market cap and take the top 500.
  - Buffer: new members ranked top 400 by cap enter first; old members ranked
            top 600 are retained first.
  - Each adjustment replaces no more than ~10% of members (<= 50 of 500).
  - Reserve list = 5% of 500 = 25.

Key difference from CSI 300: the `is_old_member` column in inputs.csv marks
*CSI 300* old members, so `run()` overrides it. The caller must supply:

  - csi300_codes     : CSI 300 members at THIS rebalance (excluded by §2.1).
  - csi500_old_codes : CSI 500 members at the PRIOR rebalance (the buffer /
                       "old member" set). Bootstrap note: for the first
                       available period, no prior list exists — pass an empty
                       set, which treats everyone as new (no old protection).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from shared import gates

N = 500
BUFFER_NEW = 400
BUFFER_OLD = 600
MAX_SWAPS = 50
RESERVE_N = 25
TOP_EXCLUDE = 300  # drop top-300 by avg market cap (CSI 500 rule §2.1)

# Appendix 1 (附录一) §1 qualitative screen: names with violations / regulatory
# filings / administrative penalties (违法违规/立案调查/行政处罚) are ineligible as
# NEW candidates while the violation stands.
#
# These are CSI-500-specific: recurring FALSE-POSITIVE additions — profitable,
# high-cap, liquid names our quantitative gates admit (deep inside the top-500
# by cap) but the official list refuses period after period.  Each resolves to a
# documented event that was public BEFORE the opening period below.
#
# LOOK-AHEAD-FREE DESIGN (mirrors csi300/selection.py): every window opens at or
# before the name's FIRST false-positive period, and we do NOT close it at a
# per-name "cleared" date — that date is not recoverable from pre-rebalance data
# and would leak the answer key.  The screen applies only to NEW candidates
# (~is_old_member): a past violation blocks entry, not continued membership.
#
#   code -> (first_period, last_period) inclusive
# NOTE (2026-12): 601198 东兴证券 and 600079 人福医药 were previously tabled here
# as "official-rejected" names.  That diagnosis was wrong: they are real, long-term
# CSI 500 members who left only via TEMPORARY (off-cycle) adjustments — 601198 in
# 2026-10, 600079 in 2026-01 (ST).  The old prior-membership file
# (csi500_old_members.csv) dropped them because it is backward-chained from the
# semi-annual PDFs, which omit temporary adjustments, so the pipeline treated them
# as NEW add candidates and wrongly "调入"-ed them every period.  With the official
# prior snapshot (000905.SH_old_members.csv) they are correctly 留任 (retained),
# so no blacklist is needed for them.
BLACKLIST = {
    # 三七互娱 (37 Interactive Entertainment) — company + actual controller disclosure
    # violations, filing 2023-06-28. Disclosed AFTER the 2023-06 rebalance decision,
    # so exclusion starts from the first observable period 2023-12 (the FP actually
    # begins 2025-06 x4, but 2023-12..2024-12 were never added anyway, so excluding
    # early is harmless).  This name is a genuine false positive: it is NOT in the
    # official prior membership and never entered official 调入/备选.
    "002555": ("2023-12", "2026-12"),
}


def norm(code):
    """Normalise a code to its 6-digit form, e.g. '000905.SZ' -> '000905'."""
    return str(code).split(".")[0].strip().zfill(6)


def exclude_csi300_and_top300(df, csi300_codes):
    """CSI 500 §(2.1): drop CSI 300 members AND top-300 by avg market cap.

    The two sets overlap but are NOT identical — the CSI 300 buffer rule can
    leave a top-300-by-cap name OUT of CSI 300, yet §2.1 still excludes it by
    its market-cap rank. Both must be removed.
    """
    df = df.copy()
    c6 = df["code"].map(norm)
    ranked = df.sort_values("avg_market_cap", ascending=False)
    top300 = {norm(c) for c in ranked["code"].head(TOP_EXCLUDE)}
    csi300 = {norm(c) for c in csi300_codes}
    drop = c6.isin(csi300) | c6.isin(top300)
    return df[~drop].reset_index(drop=True)


def run(input_path, output_path, reserve_path,
        chinext_star_cutoff, other_cutoff, resume_threshold,
        csi300_codes, csi500_old_codes,
        period=None, blacklist=BLACKLIST):
    """Run one CSI 500 period: read -> select -> write constituents + reserve.

    Returns (constituents, reserve, n_added, n_removed).

    csi300_codes     : iterable of codes in the CSI 300 at this rebalance
                       (excluded per §(2.1)).
    csi500_old_codes : iterable of codes in the CSI 500 at the PRIOR rebalance
                       (buffer / "old member" set; empty => no old protection).
    """
    df = gates.load(input_path)

    # "Old member" for CSI 500 = prior CSI 500 members, NOT the CSI 300 flag
    # baked into inputs.csv.
    csi500_old = {norm(c) for c in csi500_old_codes}
    df["is_old_member"] = df["code"].map(norm).isin(csi500_old)
    original_old = {norm(c) for c in df.loc[df["is_old_member"], "code"]}

    df = gates.universe_cut(df, chinext_star_cutoff, other_cutoff)
    df = gates.suspension_flags(df, resume_threshold)
    df = gates.financial_loss_screen(df)
    if blacklist and period is not None:
        df = gates.blacklist_screen(df, blacklist, period)
    df = exclude_csi300_and_top300(df, csi300_codes)
    df = gates.liquidity_filter(df, new_frac=0.8, old_frac=0.9)
    df = gates.rank_by_cap(df)

    constituents = gates.select(df, N, BUFFER_NEW, BUFFER_OLD, MAX_SWAPS)
    reserve = gates.reserve_list(df, constituents, n=RESERVE_N)

    out = constituents.drop(
        columns=["rank", "exclude_new_susp", "priority_remove",
                 "exclude_loss", "exclude_blacklist"],
        errors="ignore",
    )
    out.to_csv(output_path, index=False)
    reserve[gates.RESERVE_COLUMNS].to_csv(reserve_path, index=False)

    added = {norm(c) for c in constituents["code"]} - original_old
    removed = original_old - {norm(c) for c in constituents["code"]}
    return constituents, reserve, len(added), len(removed)
