"""CSI 500 periodic rebalancing — selection logic.

Index-specific constants and the CSI 500 pipeline. The shared universe gates
live in `shared.gates`; this module adds the CSI-500-only steps from
《中证200、中证500、中证700和中证800指数编制方案》(V1.2, 2022-05):

  - §(2.1) 剔除沪深300指数样本 + 过去一年日均总市值排名前300的证券.
  - §(2.2) 流动性: 剔除日均成交金额排名后20%的证券 (keep top 80%);
            老样本成交金额排名前90%可参与市值排名 (keep top 90%).
  - §(2.3) 剩余证券按过去一年日均总市值排序, 选取前500名.
  - 缓冲区: 新样本市值排名前400优先进入, 老样本排名前600优先保留.
  - 每次调整的样本比例一般不超过10% (<= 50 of 500).
  - 备选名单 = 5% of 500 = 25.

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

# §附录一 §1 qualitative screen: names with 违法违规/立案调查/行政处罚 are
# ineligible as NEW candidates while the violation stands.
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
BLACKLIST = {
    # 东兴证券 — 泽达易盛(科创板首例欺诈发行)保荐机构, 证监会 立案调查 2023-03-31,
    # 2024-10 行政执法当事人承诺/整改. FP: 2023-06 .. 2026-06 (x7).
    "601198": ("2023-06", "2026-12"),
    # 人福医药 — 控股股东当代集团 违规资金占用/违规担保; 2025年报内控审计"否定意见"
    # → ST人福 (公开谴责). 资金占用曝光于 2021–2022. FP: 2023-06 .. 2025-12 (x6).
    "600079": ("2023-06", "2026-12"),
    # 三七互娱 — 公司及实控人 信息披露违法违规 立案调查 2023-06-28.
    # 事件公开于 2023-06 样本调整决策之后, 故从首个可观测期 2023-12 起排除
    # (FP 实际自 2025-06 起 x4, 但 2023-12..2024-12 本就未被调入, 提前排除无害).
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
