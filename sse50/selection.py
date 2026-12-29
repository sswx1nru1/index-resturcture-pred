"""SSE 50 (上证50 / 000016.SH) periodic rebalancing — selection logic.

Rules follow 《上证50指数编制方案》:

  - §三.1 样本空间 = 上证180指数样本股.
  - §三.2 对样本空间内股票按最近一年总市值、成交金额综合排名, 取前 50;
           市场表现异常并经专家委员会认定不宜作为样本的除外.
  - §五.1 缓冲区: 综合排名前 40 的候选新样本优先进入, 前 60 的老样本优先保留;
           每次调整数量一般不超过 10% (≤ 5 of 50).

综合排名 = 日均总市值排名 + 日均成交金额排名 (两排名相加, 小者优先) — 这是
上证180/50 的标准口径; 最终以《上证180指数编制方案》/ 计算与维护细则为准.

Sample-space note: the input package ships 000010.SH_old_members.csv (上证180
的 PRIOR membership) but not the current 上证180 constituents at each rebalance,
and the 上证180 methodology is not included in rules/. v1 therefore uses the
上证180 prior membership as the sample-space proxy; the 上证180's own rebalance
turnover is not modelled (see runner docstring).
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
RESERVE_N = 5  # 10% of 50; 上证50 编制方案未注明备选规模, 待确认

# §三.2 专家认定"不宜作为样本" qualitative screen — empty until news verification.
#   code -> (first_period, last_period) inclusive
BLACKLIST = {}


def norm(code):
    return str(code).split(".")[0].strip().zfill(6)


def _true(s):
    return s.astype(str).str.upper().eq("TRUE")


def comprehensive_rank(df):
    """综合排名 = cap rank + turnover rank (lower `rank` = better)."""
    df = df.copy()
    cap_rank = df["avg_market_cap"].rank(ascending=False, method="first")
    turn_rank = df["avg_turnover"].rank(ascending=False, method="first")
    df["rank"] = (cap_rank + turn_rank).rank(method="first").astype(int)
    return df


def select_by_rank(df, n, buffer_new, buffer_old, max_swaps):
    """Fill `n` seats ordered by ascending `rank` (1 = best).

    Same buffer/swap logic as `gates.select`, but the ordering key is the
    综合排名 (`rank`) rather than raw market cap.
    """
    df = df.copy()
    is_old = df["is_old_member"]
    eligible_new = ~is_old
    if "exclude_blacklist" in df.columns:
        eligible_new = eligible_new & ~df["exclude_blacklist"]

    new_priority = eligible_new & (df["rank"] <= buffer_new)
    new_fill = eligible_new & (df["rank"] > buffer_new)
    old_protected = is_old & (df["rank"] <= buffer_old)
    old_unprotected = is_old & (df["rank"] > buffer_old)

    add = df[new_priority]
    keep = df[old_protected]

    if len(keep) + len(add) > n:
        keep = keep.sort_values("rank").head(n - len(add))
    else:
        slots = n - len(keep) - len(add)
        add_fill = df[new_fill].sort_values("rank").head(slots)
        slots = n - len(keep) - len(add) - len(add_fill)
        if slots > 0:
            keep_fill = df[old_unprotected].sort_values("rank").head(slots)
        else:
            keep_fill = df[old_unprotected].iloc[0:0]
        add = pd.concat([add, add_fill])
        keep = pd.concat([keep, keep_fill])

    if is_old.any() and len(add) > max_swaps:
        add = add.sort_values("rank").head(max_swaps)
        keep = df[is_old].sort_values("rank").head(n - len(add))

    return pd.concat([keep, add]).sort_values("rank").reset_index(drop=True)


def run(input_path, output_path, reserve_path, sse180_codes,
        period=None, blacklist=BLACKLIST):
    """Run one SSE 50 period. Returns (constituents, reserve, n_added, n_removed).

    sse180_codes : iterable of 上证180 members forming the §三.1 sample space.
    """
    df = gates.load(input_path)

    # §三.1 sample space = 上证180 members.
    sse180 = {norm(c) for c in sse180_codes}
    df = df[df["code"].map(norm).isin(sse180)].reset_index(drop=True)

    original_old = set(df.loc[df["is_old_member"], "code"])

    # 退市 / ST exclusions (§五.2: 暂停上市或退市时剔除样本).
    df = df[~_true(df["is_st"]) & ~_true(df["is_st_rqdata"]) & ~_true(df["is_exited"])]

    if blacklist and period is not None:
        df = gates.blacklist_screen(df, blacklist, period)
    else:
        df["exclude_blacklist"] = False

    df = comprehensive_rank(df)
    constituents = select_by_rank(df, N, BUFFER_NEW, BUFFER_OLD, MAX_SWAPS)

    # reserve: next-highest 综合排名 within the sample space.
    selected = set(constituents["code"])
    reserve = df[~df["code"].isin(selected)].sort_values("rank").head(RESERVE_N)

    out = constituents.drop(columns=["rank", "exclude_blacklist"], errors="ignore")
    out.to_csv(output_path, index=False)
    reserve[gates.RESERVE_COLUMNS].to_csv(reserve_path, index=False)

    added = set(constituents["code"]) - original_old
    removed = original_old - set(constituents["code"])
    return constituents, reserve, len(added), len(removed)
