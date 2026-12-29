"""Shared index-universe gates (CSI 300-style sample space).

These functions are identical for CSI 300 and CSI 500 because both indices
draw from the same A-share sample space (《股票指数样本调整规则》 — Sample
Adjustment Rules):

  - listing-age cutoffs (§2.3.1), ST / delisting exclusions,
  - financial-report availability and loss screens,
  - long-suspension flags (§6.7),
  - qualitative (violations 违法违规) blacklist screen (Appendix 1 附录一),
  - turnover-liquidity filter and market-cap ranking,
  - the seat-filling algorithm and reserve-list construction.

Index-specific constants (N, buffer lines, swap cap, reserve size) and the
pipeline order (e.g. CSI 500's top-300 exclusion) live in each index's own
`selection.py`; this module stays index-agnostic.
"""
import pandas as pd

CHINEXT_STAR_PREFS = ("688", "689", "300", "301", "302")
OTHER_PREFS = ("600", "601", "603", "605", "000", "001", "002", "003")
STAR_PREFS = ("688", "689")  # STAR Market 科创板 (financial-loss exemption in §6.8)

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


def liquidity_filter(df, new_frac, old_frac):
    """Keep the top `new_frac` by turnover; old members additionally kept down to
    `old_frac`. CSI 300 uses (0.5, 0.6); CSI 500 uses (0.8, 0.9)."""
    df = df.sort_values("avg_turnover", ascending=False).reset_index(drop=True)
    cut_new = int(len(df) * new_frac)
    cut_old = int(len(df) * old_frac)
    return df[(df.index < cut_new) | (df["is_old_member"] & (df.index < cut_old))]


def rank_by_cap(df):
    df = df.sort_values("avg_market_cap", ascending=False).reset_index(drop=True)
    df["rank"] = df.index + 1
    return df


def select(df, n, buffer_new, buffer_old, max_swaps):
    """Fill `n` seats: protected old + priority new, then best-ranked fill.

    - new candidates ranked <= buffer_new enter first;
    - old members ranked <= buffer_old are retained first;
    - remaining seats filled by best-ranked new candidates, then unprotected old;
    - the number of changes is capped at `max_swaps` (only when a prior list
      exists — a bootstrap run with an empty old set has nothing to swap against).
    """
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

    new_priority = eligible_new & (df["rank"] <= buffer_new)
    new_fill = eligible_new & (df["rank"] > buffer_new)

    old_protected = is_old & (df["rank"] <= buffer_old)
    old_unprotected = is_old & (df["rank"] > buffer_old)

    # Steps 1 + 2: protected old stay, priority new enter.
    add = df[new_priority]
    keep = df[old_protected]

    if len(keep) + len(add) > n:
        # Overfill: buffer_new + buffer_old overlap beyond n seats (normal for
        # CSI 500, where 400 + 600 > 500). All priority new (rank <= buffer_new)
        # enter; keep the best-ranked protected old to fill the rest, so the
        # weakest old (rank closest to buffer_old) are dropped first.
        keep = keep.sort_values("avg_market_cap", ascending=False).head(n - len(add))
    else:
        # Step 3: fill remaining seats with the best new candidates ranked > buffer_new.
        slots = n - len(keep) - len(add)
        add_fill = df[new_fill].sort_values("avg_market_cap", ascending=False).head(slots)

        # Step 4: still short? keep the best unprotected old (long-suspended last).
        slots = n - len(keep) - len(add) - len(add_fill)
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

    # Step 5: cap the number of changes at max_swaps.
    if is_old.any() and len(add) > max_swaps:
        add = add.sort_values("avg_market_cap", ascending=False).head(max_swaps)
        old_pool = df[is_old].copy()
        old_pool["_prio"] = old_pool["priority_remove"]
        keep = (
            old_pool.sort_values(["_prio", "avg_market_cap"], ascending=[True, False])
            .drop(columns="_prio")
            .head(n - len(add))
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
