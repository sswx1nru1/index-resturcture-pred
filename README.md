# index-restructure-pred

A-share index periodic-rebalancing predictor for **CSI 300 (沪深300)** and
**CSI 500 (中证500)**. For each semi-annual review (June / December) it
reproduces the official constituent changes from the index methodology:
sample-space gates → buffer selection → reserve list.

## Layout

```
.
├── shared/            index-agnostic gates (universe cut, suspension, loss,
│                      blacklist, liquidity, cap-ranking, seat-filling, reserve)
│   ├── gates.py
│   └── prepare_inputs.py      # builds predictions/<period>/inputs.csv from data/
│
├── csi300/            CSI 300 (沪深300) selection + tooling
│   ├── selection.py           # constants (N=300, buffer 240/360, 30 swaps, 15 reserve)
│   ├── source_historical.py   # run 2023-06 .. 2025-12
│   ├── source_2026-06.py      # single-period runners
│   ├── source_2026-12.py
│   ├── compare_official.py    # precision/recall vs official adjustments
│   ├── make_comparison_xlsx.py# pred_vs_official.xlsx diagnosis workbook
│   └── differences_report.md  # §0–§7 accuracy write-up (incl. blacklist §7)
│
├── csi500/            CSI 500 (中证500) selection + tooling
│   ├── selection.py           # N=500, buffer 400/600, 50 swaps, 25 reserve,
│   │                          #   + exclude CSI 300 & top-300 (§2.1)
│   ├── source_historical.py   # run all 8 periods
│   ├── fetch_official.py      # download + parse official rebalance data from
│   │                          #   csindex.com.cn -> official/csi500/*.csv
│   └── compare_official.py    # precision/recall vs official adjustments
│
├── data/<period>/     raw inputs (instrument_reference, market_base,
│                      financial_profit, old_members, st_status, …,
│                      csi500_old_members)
├── predictions/<period>/      generated: inputs.csv, output.csv, reserve.csv,
│                              csi500_output.csv, csi500_reserve.csv
├── official/<period>_adjustment.csv        parsed official changes (CSI 300)
├── official/csi500/<period>_adjustment.csv parsed official changes (CSI 500)
└── rules/             methodology PDFs (股票指数样本调整规则, 沪深300, 中证200/500/700/800)
```

## Running

All scripts are run from the repo root (they compute the root path from their
own location, so the working directory does not matter).

```bash
# (once per period) build the merged input table from raw data/
.venv/bin/python shared/prepare_inputs.py data/2023-06 predictions/2023-06/inputs.csv

# CSI 300 — historical six periods + the 2026 periods
.venv/bin/python csi300/source_historical.py
.venv/bin/python csi300/source_2026-06.py
.venv/bin/python csi300/source_2026-12.py

# CSI 500 — all eight periods
.venv/bin/python csi500/source_historical.py

# (re)build official CSI 500 seed data from csindex.com.cn (needs network)
.venv/bin/python csi500/fetch_official.py

# compare / diagnose
.venv/bin/python csi300/compare_official.py
.venv/bin/python csi500/compare_official.py
.venv/bin/python csi300/make_comparison_xlsx.py
```

Outputs land in `predictions/<period>/`:
- CSI 300 → `output.csv`, `reserve.csv`
- CSI 500 → `csi500_output.csv`, `csi500_reserve.csv`

## Key methodology notes

- **Shared gates** (`shared/gates.py`) are identical for both indices; each
  index's `selection.py` only supplies constants and index-specific steps
  (CSI 500 additionally removes CSI 300 members and the top-300 by market cap).
- **CSI 300** uses buffer 240/360, ≤30 swaps, 15-name reserve; a qualitative
  (违法违规) blacklist keeps three confirmed violators out of the candidate pool
  (see `csi300/selection.py` and `differences_report.md` §7).
- **CSI 500** uses buffer 400/600, ≤50 swaps, 25-name reserve, and excludes the
  CSI 300 sample + top-300-by-cap (§2.1 of the 中证200/500/700/800 methodology).

## CSI 500 official seed data

`csi500/fetch_official.py` downloads and parses the **real** official CSI 500
rebalance data from csindex.com.cn (the 8 semi-annual rebalance PDFs plus the
current 500-name constituent list), reconstructs each period's prior membership
by chaining backwards, and writes:

- `official/csi500/<period>_adjustment.csv` — 调出 50 / 调入 50 / 备选 25 per period
- `data/<period>/csi500_old_members.csv` — the 500 members as of the previous rebalance

`csi500/source_historical.py` reads these seeds via `load_prior_csi500`, so every
period uses the official prior list instead of the chained bootstrap.

> **Note on temporary adjustments.** The semi-annual PDFs do not list
> *temporary* (临时) adjustments made between regular rebalances. Two stocks
> (`300114 中航电测`, `600363 联创光电`) were 调入 at a regular rebalance and then
> temporarily removed, so a handful of reconstructed prior lists contain 501–502
> names instead of exactly 500. This ≤0.4% drift is immaterial for the buffer /
> universe / liquidity relaxation these sets feed into.
