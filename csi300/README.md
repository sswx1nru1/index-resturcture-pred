# CSI 300 Periodic Rebalancing Research

Read 《沪深300指数编制方案》(CSI 300 Index Methodology) and 《股票指数样本调整规则》(Sample Adjustment Rules) in rules/, independently implement the periodic selection, run it for both historical simulation batches, then compare against the official announcements.

- **Phase 1**: the June 2026 and December 2026 periods.
- **Six historical periods**: June and December of 2023, 2024, and 2025.

## Data layout

```
data/
  2023-06/ … 2025-12/   six-period summary tables; the six periods share the data/daily/ daily source
  2026-06/ 2026-12/     two-period summary tables, each with its own daily/ window slice
  daily/                shared daily source for the six periods (2022-03 ~ 2025-10)
predictions/
  <period>/             per-period selection inputs & results: inputs.csv / output.csv / reserve.csv
```

Each period's old list has 300 names, taken from the RQData index membership at the relevant observation day. The six periods' observation windows, old-list dates and financial reference points are in `六期日期与覆盖.csv`.

## Per-period input points

### Phase 1 (2026)

| Input point | June 2026 rebalance | December 2026 rebalance |
| --- | --- | --- |
| Market observation window | 2025-05-01 to 2026-04-30 | 2025-11-01 to 2026-10-30 (last trading day of October) |
| Old members, ST, delisting & historical suspension observation day | 2026-04-30 | 2026-10-30 |
| Financial reference | FY2025 annual-report deducted non-recurring net profit, visible as of 2026-04-30 | 2026 Q3-report deducted non-recurring net profit, visible as of 2026-11-06 |

### Six historical periods (2023—2025)

Observation windows, old-list dates and financial reference points are in `六期日期与覆盖.csv`. The financial reference keeps the old predict script's report-period choice: **June uses the prior-year annual report, December uses the current-year interim report**. `profit` is deducted non-recurring net profit in CNY, `info_date` is the availability date, and the query is limited to on-or-before April 30 / October 31.

## Single-period summary tables

Each period's summary tables are joined on code, e.g. 000001.SZ. The market base table covers a broad securities pool; the old list identifies old members. Security names can be joined from the security master table.

### Phase 1 (2026) six tables

| File | Main fields |
| --- | --- |
| market_base.csv | avg_turnover daily-average turnover (CNY), avg_market_cap daily-average A-share total market cap (CNY), trading_days the number of days with non-zero turnover after the listing-day filter, turnover_observations and market_cap_observations the per-metric observation counts, listed_days_as_of the number of listed trading days as of the observation day, is_st and is_exited local-library status, columns with known indicate the status is known |
| old_members.csv | pre-rebalance constituent codes, 300 per period |
| instrument_reference.csv | security name symbol, listing date listed_date, delisting date de_listed_date, security type type |
| st_status.csv | Ricequant ST status is_st_rqdata and its known flag is_st_known (renamed to is_st_rqdata_known after the join), for cross-checking against the local ST |
| financial_profit.csv | quarter report period, info_date availability date, profit deducted non-recurring net profit (CNY), profit_available whether a value was obtained |
| suspension.csv | whether suspended on the observation day, in-window suspended days, max consecutive suspended days, resume date after the most recent long halt |

### Six historical periods tables

The data/2023-06 … data/2025-12 directories provide old_members.csv (pre-rebalance members), instrument_reference.csv (security names and listing dates), st_status.csv (historical RQData ST), financial_profit.csv (point-in-time deducted non-recurring net profit), market_base.csv (market preprocessing) and inputs_merged.csv (selection input merged by security code). You can read the merged table directly; is_old_member marks old members. The merged table is scoped to the period's historical security master and keeps that period's security universe.

Compared with phase 1: no suspension.csv (suspension continuity and resume dates must be recomputed from the daily ISSUSPEND); market_base.csv adds eligible_observations, market_cap_missing_on_eligible_days, is_star, is_sse; st_status.csv has no is_st_known.

## Merging

For phase 1, run the following from the extracted directory. The script only joins on code, preserves missing values, and writes to predictions/<period>/inputs.csv.

    python prepare_inputs.py data/2026-06 predictions/2026-06/inputs.csv
    python prepare_inputs.py data/2026-12 predictions/2026-12/inputs.csv

The six historical periods already ship the merged table data/<period>/inputs_merged.csv, so no joining is needed. Selection results are written by source_*.py to predictions/<period>/output.csv and reserve.csv.

## Daily recomputation

The daily table has dates as rows and security codes as columns. S_DQ_AMOUNT is daily turnover (source unit thousand CNY; market_base's avg_turnover is already converted to CNY), total_A is A-share total market cap (CNY), ISSUSPEND is the suspension flag, LISTEDDAYS is the number of listed trading days, EXIT is the delisting flag. Blank means the source table has a missing value. You don't need to read these daily files if you use the summary tables directly.

- **Phase 1**: each period's daily directory is the raw-table slice within the observation window, with the security columns clipped to the period's historical security master; trade_dates.csv is the date axis taken from the turnover table. The daily tables come from the office-machine fetch in December 2026, already sliced to the two periods' windows; the December market cap is additionally sliced to October 29 to align with the archived cap cutoff. Historical revisions may still cause differences from the archived summaries.
- **Six historical periods**: data/daily is the shared daily source, spanning March 2022 to October 2025, with the date axis as the date column (no trade_dates.csv), plus ST.csv (local historical ST flags for cross-checking). The daily files include delisted securities — use the period's security info and status to determine the sample space, and cut strictly to each period's cutoff date.

## Market preprocessing conventions

Uniformly reuse the project's existing runtime kernel. Historical summaries use observations with more than 6 listed trading days under the archive convention.

- Six periods: daily-average metrics use valid observations with more than 6 listed trading days and not suspended; missing market caps are not forward-filled. eligible_observations is the theoretical valid-observation count, market_cap_missing_on_eligible_days is the count of missing caps among them. You may recompute from the daily data yourself, including suspension continuity and resume dates.
- Phase 1: the June market table is rebuilt at the historical point in time, filtering market cap by listing days and forward-filling after suspension before averaging; December directly averages the existing cap observations — the raw market cap runs to October 29, other market data to October 30.

When recomputing, state the conventions for the start day, suspension, missing values and filling. The code's start boundary and the rule text must be recorded in the recomputation notes.

## Financial reference and rule mapping

- Deducted non-recurring net profit is the given financial reference — explain its mapping to the rule's terminology yourself; keep nulls and missing flags, and handle the STAR Market per the rule's relevant clause.
- Selection only predicts the changes; no closing price or free-float share count is needed. Full daily-average market cap since listing, post-observation-day suspension/resumption, negative events, financial-report quality, price anomalies and expert review are qualitative exceptions that cannot be fully verified from the package fields — list them as to-be-verified.
- Use the rule version in effect for each adjustment period.

## Cross-check hints

- The symbol returned by the historical security master may reflect later renames; names are for display only. Historical eligibility should be judged from code, historical ST and delisting status.
- Across the six periods, 23 security-periods lack the financial reference for the specified report period — all non-old members, listed in `财务缺失核对.csv`. Keep the missing values with a to-be-verified flag. The market-cap ranks in that table are a broad-screen result without the full listing-eligibility condition, for data checking only.

## Deliverables

1. One predicted add/remove list and the full constituent table per period, giving code, name, add/remove reason, and the turnover and market-cap ranks that decide the boundary.
2. Code or a workbook that can re-run each period with one consistent logic, plus a short run description.
3. A one-page rule & data note: state the sample space, buffer, swap-count constraint, tie-breaking and missing-data handling, and pick a few stocks near the rebalance boundary to explain the judgement.
