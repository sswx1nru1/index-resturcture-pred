"""CSI 300 periodic rebalancing — selection logic.

Index-specific constants and the CSI 300 pipeline. The shared universe gates
(listing age, ST/delisting, financial report, suspension, loss screen,
qualitative blacklist, liquidity, cap-ranking, seat-filling, reserve list) live
in `shared.gates`.

Rules follow 《沪深300指数编制方案》:
  - §2.3  sample space (listing time, delisting, ST, financial report)
  - §6.3  replacement count generally <= 10% (<= 30 of 300)
  - §6.4  liquidity buffer (old members kept if in the top 60% by turnover)
  - §6.5  buffer (soft priority: new <= 240 enter first, old <= 360 retained first)
  - §6.7  long suspension
  - §6.8  financial-loss screen (loss-making new candidates excluded, except STAR Market 科创板)
  - §8    reserve list (15 = 5% of 300)
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from shared import gates

N = 300
BUFFER_NEW = 240
BUFFER_OLD = 360
MAX_SWAPS = 30
RESERVE_N = 15

# Appendix 1 (附录一) §1 qualitative screen: names with violations / administrative
# penalties / regulatory filings (违法违规/行政处罚/立案调查) are ineligible as NEW
# candidates while the violation stands.
#
# LOOK-AHEAD-FREE DESIGN: every violation here was public BEFORE our first
# observation period (2023-06), so each window opens at 2023-06 and is closed at
# the end of the sample. We intentionally do NOT set a per-name "cleared" end
# date: that date is not recoverable from pre-rebalance information alone, and
# picking it from the official re-admission would leak the answer key. This is
# the conservative choice — it keeps confirmed violators out for the whole
# sample and so cannot over-fit the later re-entries (Zhongtian Technology 中天科技
# 2025-12, Shanghai Electric 上海电气 2026-06).
#   code -> (first_period, last_period) inclusive
BLACKLIST = {
    "600522": ("2023-06", "2026-12"),  # 中天科技 (Zhongtian Technology) — 专网通信 fraud (~¥3.754bn)
    "601727": ("2023-06", "2026-12"),  # 上海电气 (Shanghai Electric) — ¥11.272bn fraud, CSRC administrative penalty 2022-12
    # 广汇能源 (Guanghui Energy) — controlling shareholder CSRC administrative penalty 2023-04.
    # NOTE: it IS a CSI 500 member (added 2026-06), but only AFTER its cap collapsed out
    # of the CSI 300 range (rank #191→#286 in 2023-2025, then #368→#522 from 2025-12).
    # The CSI 300 refusal (never added/reserve/member while large-cap) is real; the later
    # CSI 500 admission is a different index at a different cap. Keep blacklisted.
    "600256": ("2023-06", "2026-12"),
}

# Re-exported so the source/compare scripts can reference selection.RESERVE_COLUMNS.
RESERVE_COLUMNS = gates.RESERVE_COLUMNS


def run(input_path, output_path, reserve_path,
        chinext_star_cutoff, other_cutoff, resume_threshold,
        period=None, blacklist=BLACKLIST):
    """Run one period: read -> select -> write constituents and reserve list.
    Returns (constituents, reserve, n_added, n_removed)."""
    df = gates.load(input_path)
    original_old = set(df.loc[df["is_old_member"], "code"])

    df = gates.universe_cut(df, chinext_star_cutoff, other_cutoff)
    df = gates.suspension_flags(df, resume_threshold)
    df = gates.financial_loss_screen(df)
    if blacklist and period is not None:
        df = gates.blacklist_screen(df, blacklist, period)
    df = gates.liquidity_filter(df, new_frac=0.5, old_frac=0.6)
    df = gates.rank_by_cap(df)

    constituents = gates.select(df, N, BUFFER_NEW, BUFFER_OLD, MAX_SWAPS)
    reserve = gates.reserve_list(df, constituents, n=RESERVE_N)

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
