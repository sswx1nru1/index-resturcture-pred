# index-restructure-pred

A-share index periodic-rebalancing predictor for **CSI 300 (沪深300)**,
**CSI 500 (中证500)**, **SSE 50 (上证50)** and **STAR 50 (科创50)**. For each
review it reproduces the official constituent changes from the index
methodology: sample-space gates → buffer selection → reserve list. CSI 300/500
and SSE 50 review semi-annually (June / December); STAR 50 reviews quarterly,
of which the June / December reviews are modelled here.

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
├── sse50/             SSE 50 (上证50) selection
│   ├── selection.py           # N=50, buffer 40/60, 5 swaps, 综合排名 (cap+turnover
│   │                          #   rank-sum), sample space = 上证180 members
│   └── source_historical.py   # run 2023-06 .. 2025-12
│
├── star50/            STAR 50 (科创50) selection
│   ├── selection.py           # N=50, buffer 40/60, 5 swaps, 科创板 sample space,
│   │                          #   bottom-10% turnover cut, cap-rank top 50
│   └── source_historical.py   # run 2023-06 .. 2025-12
│
├── data/<period>/     raw inputs (instrument_reference, market_base,
│                      financial_profit, old_members, st_status, …,
│                      000905.SH_old_members — official CSI 500 prior snapshot)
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

# SSE 50 / STAR 50 — six historical periods (2023-06 .. 2025-12)
.venv/bin/python sse50/source_historical.py
.venv/bin/python star50/source_historical.py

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
- SSE 50 → `sse50_output.csv`, `sse50_reserve.csv`
- STAR 50 → `star50_output.csv`, `star50_reserve.csv`

## Key methodology notes

- **Shared gates** (`shared/gates.py`) are identical for both indices; each
  index's `selection.py` only supplies constants and index-specific steps
  (CSI 500 additionally removes CSI 300 members and the top-300 by market cap).
- **CSI 300** uses buffer 240/360, ≤30 swaps, 15-name reserve; a qualitative
  (违法违规) blacklist keeps three confirmed violators out of the candidate pool
  (see `csi300/selection.py` and `differences_report.md` §7).
- **CSI 500** uses buffer 400/600, ≤50 swaps, 25-name reserve, and excludes the
  CSI 300 sample + top-300-by-cap (§2.1 of the 中证200/500/700/800 methodology).
- **SSE 50** (《上证50指数编制方案》) selects from the 上证180 sample by 综合排名
  (日均总市值排名 + 日均成交金额排名, 两排名相加), buffer 40/60, ≤5 swaps. The
  package ships only 上证180's *prior* membership (`000010.SH_old_members.csv`),
  which is used as the sample-space proxy — 上证180's own turnover is not
  modelled (its methodology is not included; see `sse50/source_historical.py`).
- **STAR 50** (《上证科创板50成份指数编制方案》V1.1) cuts the sample to 科创板
  (listed > 12 months), drops the bottom 10% by turnover, then takes the top 50
  by market cap, buffer 40/60, ≤5 swaps. There is **no** financial-loss screen
  (科创 loss-makers stay eligible) and no long-suspension gate.

## CSI 500 official seed data

`csi500/fetch_official.py` downloads and parses the **real** official CSI 500
rebalance data from csindex.com.cn (the 8 semi-annual rebalance PDFs plus the
current 500-name constituent list) and writes:

- `official/csi500/<period>_adjustment.csv` — 调出 50 / 调入 50 / 备选 25 per period
- `data/<period>/csi500_old_members.csv` — a **backward-chained** prior list
  (before = after + 调出 − 调入). This is only a reconstruction and is **not**
  used by the prediction pipeline (see below).

The prior membership used by the pipeline is the **official pre-rebalance
snapshot** shipped in the archive data package:

- `data/<period>/000905.SH_old_members.csv` — the official 500-member prior list
  for 2023-06 .. 2025-12.

`csi500/source_historical.py` reads the official snapshot via `load_prior_csi500`
and falls back to chaining from the previous period's predicted output only for
the 2026 periods (no snapshot exists).

> **Why not the backward-chained file?** The semi-annual PDFs omit *temporary*
> (临时) adjustments made between regular rebalances. Backward chaining therefore
> drops names that left via an off-cycle removal (e.g. 601198 东兴证券 removed
> ~2026-10, 600079 人福医药 ST-removed 2026-01), which made them look like
> "rejected new adds" in every period. The official snapshot is the correct source.
