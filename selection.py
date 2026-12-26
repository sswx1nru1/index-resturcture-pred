"""CSI 300 periodic rebalancing — selection logic (function version).

The duplicated logic from source_2026-06.py / source_2026-12.py is extracted
into functions; only the observation-date cutoffs differ between the two
periods, so they are passed in as arguments:

  - §2.3  sample space (listing time, delisting, ST, financial report)
  - §6.3  replacement count generally <= 10% (<= 30 of 300)
  - §6.4  liquidity buffer (old members kept if in the top 60% by turnover)
  - §6.5  buffer (soft priority: new <= 240 enter first, old <= 360 retained first;
           remaining seats filled by best-ranked leftover candidates)
  - §6.7  long suspension
  - §6.8  financial-loss screen (loss-making new candidates excluded, except 科创板)
  - §8    reserve list (15 = 5% of 300)
"""
import pandas as pd

N = 300
BUFFER_NEW = 240
BUFFER_OLD = 360
MAX_SWAPS = 30

CHINEXT_STAR_PREFS = ("688", "689", "300", "301", "302")
OTHER_PREFS = ("600", "601", "603", "605", "000", "001", "002", "003")
STAR_PREFS = ("688", "689")  # 科创板 (financial-loss exemption in §6.8)

# §附录一 §1 qualitative screen: names with 违法违规/行政处罚/立案调查 are
# ineligible as NEW candidates while the violation stands.
#
# LOOK-AHEAD-FREE DESIGN: every violation here was public BEFORE our first
# observation period (2023-06), so each window opens at 2023-06 and is closed at
# the end of the sample. We intentionally do NOT set a per-name "cleared" end
# date: that date is not recoverable from pre-rebalance information alone, and
# picking it from the official re-admission would leak the answer key. This is
# the conservative choice — it keeps confirmed violators out for the whole
# sample and so cannot over-fit the later re-entries (中天科技 2025-12, 上海电气
# 2026-06).
#   code -> (first_period, last_period) inclusive
BLACKLIST = {
    "600522": ("2023-06", "2026-12"),  # 中天科技 — 专网通信 fraud (~37.5亿)
    "601727": ("2023-06", "2026-12"),  # 上海电气 — 112.72亿 fraud, CSRC 行政处罚 2022-12
    "600256": ("2023-06", "2026-12"),  # 广汇能源 — 控股股东 CSRC 行政处罚 2023-04
}

RESERVE_COLUMNS = [
    "code", "symbol", "rank", "avg_market_cap", "avg_turnover",
    "listed_date", "type",
]


def _is_true(series):
    return series.astype(str).str.upper().eq("TRUE")


def load(path):
    df = pd.read_csv(path, dtype={"code": "string"})
    df["listed_date"] = pd.to_datetime(df["listed_date"], format="%Y-%m-%d")
    return df


def universe_cut(df, chinext_star_cutoff, other_cutoff):
    df = df.copy()
    codes = df["code"].astype(str)
    is_cs = codes.str.startswith(CHINEXT_STAR_PREFS)
    is_other = codes.str.startswith(OTHER_PREFS)

    # Other boards: keep the exception if their avg market cap is already in the
    # top 30 market-wide, even if the listing time is insufficient.
    top30 = df.loc[is_other].sort_values("avg_market_cap", ascending=False).head(30)
    in_top30 = df.index.isin(top30.index)

    cut_cs = is_cs & (df["listed_date"] > pd.to_datetime(chinext_star_cutoff))
    cut_other = (
        is_other
        & (df["listed_date"] > pd.to_datetime(other_cutoff))
        & (~in_top30)
    )
    cut_exited = _is_true(df["is_exited"])
    cut_st = _is_true(df["is_st"]) | _is_true(df["is_st_rqdata"])
    cut_late = df["profit_available"].astype(str).str.upper().eq("FALSE")

    cut = cut_cs | cut_other | cut_exited | cut_st | cut_late
    return df[~cut].reset_index(drop=True)


def suspension_flags(df, resume_threshold):
    """§6.7 long-suspension flags."""
    df = df.copy()
    susp_now = _is_true(df["currently_suspended"])
    resume_after_long = pd.to_datetime(
        df["latest_resume_after_over_25_days"], errors="coerce"
    )
    recent = resume_after_long > pd.to_datetime(resume_threshold)

    # New samples: suspended now, or resumed < 3 months ago after a long halt -> cannot enter.
    df["exclude_new_susp"] = (~df["is_old_member"]) & (susp_now | recent)
    # Old samples: suspended > 25 trading days and still not resumed -> priority removal.
    long_ongoing = (
        susp_now
        & (df["max_consecutive_suspension_days"].fillna(0) > 25)
        & resume_after_long.isna()
    )
    df["priority_remove"] = df["is_old_member"] & long_ongoing
    return df


def financial_loss_screen(df):
    df = df.copy()
    loss = df["profit"] < 0
    is_star = df["code"].str.startswith(STAR_PREFS)
    df["exclude_loss"] = (~df["is_old_member"]) & loss & (~is_star)
    return df


def blacklist_screen(df, blacklist, period):
    """§附录一 §1: exclude blacklisted names from the NEW-candidate pool only.

    Sitting constituents (is_old_member) are unaffected — a past violation is a
    candidate-eligibility screen, not a removal rule.
    """
    df = df.copy()
    codes = df["code"].astype(str).str.split(".").str[0].str.zfill(6)
    active = {
        code for code, (start, end) in blacklist.items()
        if start <= period <= end
    }
    df["exclude_blacklist"] = (~df["is_old_member"]) & codes.isin(active)
    return df


def liquidity_filter(df):
    df = df.sort_values("avg_turnover", ascending=False).reset_index(drop=True)
    cut50 = int(len(df) * 0.5)
    cut60 = int(len(df) * 0.6)
    return df[(df.index < cut50) | (df["is_old_member"] & (df.index < cut60))]


def rank_by_cap(df):
    df = df.sort_values("avg_market_cap", ascending=False).reset_index(drop=True)
    df["rank"] = df.index + 1
    return df


def select(df):

    df = df.copy()
    is_old = df["is_old_member"]

    blacklist_flag = (
        df["exclude_blacklist"] if "exclude_blacklist" in df.columns
        else pd.Series(False, index=df.index)
    )
    eligible_new = (
        (~is_old)
        & (~df["exclude_new_susp"])
        & (~df["exclude_loss"])
        & (~blacklist_flag)
    )

    new_priority = eligible_new & (df["rank"] <= BUFFER_NEW)
    new_fill = eligible_new & (df["rank"] > BUFFER_NEW)

    old_protected = is_old & (df["rank"] <= BUFFER_OLD)
    old_unprotected = is_old & (df["rank"] > BUFFER_OLD)

    # Steps 1 + 2: protected old stay, priority new enter.
    add = df[new_priority]
    keep = df[old_protected]

    # Step 3: fill remaining seats with the best new candidates ranked > 240.
    slots = N - len(keep) - len(add)
    add_fill = df[new_fill].sort_values("avg_market_cap", ascending=False).head(slots)

    # Step 4: still short? keep the best unprotected old (long-suspended last).
    slots = N - len(keep) - len(add) - len(add_fill)
    if slots > 0:
        old_fill = df[old_unprotected].copy()
        old_fill["_prio"] = old_fill["priority_remove"]
        keep_fill = (
            old_fill.sort_values(["_prio", "avg_market_cap"], ascending=[True, False])
            .drop(columns="_prio")
            .head(slots)
        )
    else:
        keep_fill = df[old_unprotected].iloc[0:0]

    add = pd.concat([add, add_fill])
    keep = pd.concat([keep, keep_fill])

    # Step 5: §6.3 — cap the number of changes at MAX_SWAPS.
    if len(add) > MAX_SWAPS:
        add = add.sort_values("avg_market_cap", ascending=False).head(MAX_SWAPS)
        old_pool = df[is_old].copy()
        old_pool["_prio"] = old_pool["priority_remove"]
        keep = (
            old_pool.sort_values(["_prio", "avg_market_cap"], ascending=[True, False])
            .drop(columns="_prio")
            .head(N - len(add))
        )

    return (
        pd.concat([keep, add])
        .sort_values("avg_market_cap", ascending=False)
        .reset_index(drop=True)
    )


def reserve_list(pool, constituents, n=15):
    """§8 reserve list: the n highest-ranked names after the constituents."""
    selected = set(constituents["code"])
    reserve = pool[~pool["code"].isin(selected)].copy()
    reserve = reserve[~reserve["exclude_new_susp"]]
    reserve = reserve[~reserve["exclude_loss"]]
    if "exclude_blacklist" in reserve.columns:
        reserve = reserve[~reserve["exclude_blacklist"]]
    reserve = reserve.sort_values("avg_market_cap", ascending=False)
    return reserve.head(n)


def run(input_path, output_path, reserve_path,
        chinext_star_cutoff, other_cutoff, resume_threshold,
        period=None, blacklist=BLACKLIST):
    """Run one period: read -> select -> write constituents and reserve list.
    Returns (constituents, reserve, n_added, n_removed)."""
    df = load(input_path)
    original_old = set(df.loc[df["is_old_member"], "code"])

    df = universe_cut(df, chinext_star_cutoff, other_cutoff)
    df = suspension_flags(df, resume_threshold)
    df = financial_loss_screen(df)
    if blacklist and period is not None:
        df = blacklist_screen(df, blacklist, period)
    df = liquidity_filter(df)
    df = rank_by_cap(df)

    constituents = select(df)
    reserve = reserve_list(df, constituents)

    out = constituents.drop(
        columns=["rank", "exclude_new_susp", "priority_remove",
                 "exclude_loss", "exclude_blacklist"],
        errors="ignore",
    )
    out.to_csv(output_path, index=False)
    reserve[RESERVE_COLUMNS].to_csv(reserve_path, index=False)

    added = set(constituents["code"]) - original_old
    removed = original_old - set(constituents["code"])
    return constituents, reserve, len(added), len(removed)
