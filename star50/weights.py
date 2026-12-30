# -*- coding: utf-8 -*-
"""
Compute constituent weights for the STAR 50 (科创50, 000688.SH) predictions.

IMPORTANT CONTEXT
-----------------
The official CSI weight = 调整市值_i / Σ 调整市值_j, where
    调整市值_i = 价格_i × 调整股本数_i × 权重因子_i
    调整股本数_i = 样本总股本_i × 加权比例_i   (加权比例 = 自由流通比例 -> 分级靠档)
    权重因子_i   enforces: single weight <= 10%, top-5 sum <= 40%   (STAR 50 rules)

The repo does NOT contain free-float (自由流通) or the official weight factor,
and csindex.com.cn does not expose *historical* rebalance weights through any
free endpoint (the `closeweight.xls` static file is latest-month only; the
`top10new` API is top-10 + latest only; Wayback Machine is network-blocked).

Therefore this script computes an APPROXIMATE weight using the only size metric
we have for every period -- `avg_market_cap` (mean total A-share market cap over
the observation window) -- and then applies the STAR 50 capping rules
(single <= 10%, top-5 <= 40%) to reproduce the weight-factor effect.

This is a market-cap-weighted approximation: it treats free-float ratio as 100%
for all names. It is NOT the official free-float-adjusted weight. Use the
official file `official/star50_weights/000688closeweight_20261130.csv` for the
single current snapshot, or a Tushare Pro token (`index_weight`) for exact
historical weights.
"""
from __future__ import annotations

import pandas as pd

PERIODS = ["2023-06", "2023-12", "2024-06", "2024-12", "2025-06", "2025-12"]
SINGLE_CAP = 0.10   # single constituent weight cap (10%)
TOP5_CAP = 0.40     # top-5 aggregate cap (40%)


def apply_star50_caps(weights: pd.Series) -> pd.Series:
    """Iteratively enforce STAR 50 single <=10% and top-5 <=40% caps."""
    w = weights.clip(lower=0.0).copy()
    if w.sum() <= 0:
        return w
    w = w / w.sum()
    for _ in range(200):
        # single cap
        w = w.where(w <= SINGLE_CAP, SINGLE_CAP)
        w = w / w.sum()
        # top-5 cap
        if len(w) >= 5:
            top = w.nlargest(5)
            if top.sum() > TOP5_CAP:
                w.loc[top.index] = top * (TOP5_CAP / top.sum())
                w = w / w.sum()
        # converged?
        if (w > SINGLE_CAP + 1e-12).sum() == 0:
            top = w.nlargest(5)
            if top.sum() <= TOP5_CAP + 1e-9:
                break
    return w


def compute_weights_for_period(period: str) -> pd.DataFrame:
    path = f"predictions/{period}/star50_output.csv"
    df = pd.read_csv(path)
    mcap = pd.to_numeric(df["avg_market_cap"], errors="coerce")
    missing = mcap.isna()
    if missing.any():
        print(f"  [{period}] WARNING: {int(missing.sum())} row(s) have NaN "
              f"avg_market_cap -> weight 0 (codes: "
              f"{df.loc[missing, 'code'].tolist()})")
    mcap = mcap.fillna(0.0)
    raw = mcap / mcap.sum() if mcap.sum() > 0 else mcap
    capped = apply_star50_caps(raw)
    df["weight_pct"] = (capped * 100.0).round(4)
    return df


def main() -> None:
    for period in PERIODS:
        df = compute_weights_for_period(period)
        path = f"predictions/{period}/star50_output.csv"
        df.to_csv(path, index=False)
        top5 = df.nlargest(5, "weight_pct")[["code", "symbol", "weight_pct"]]
        print(f"=== {period} ===")
        print(f"  sum={df['weight_pct'].sum():.4f}%  max={df['weight_pct'].max():.4f}%  "
              f"top5_sum={top5['weight_pct'].sum():.4f}%")
        print(top5.to_string(index=False))
    print("\nDone. Added `weight_pct` (%) to each star50_output.csv.")


if __name__ == "__main__":
    main()
