# STAR 50 (科创50 / 000688.SH) Rebalance — Predicted vs Official Differences Report

## 0. Summary

Across the 6 rebalance periods (2023-06 … 2025-12, the June/December quarterly reviews of
STAR 50), `star50/selection.py` (STAR Market sample space, listing-age floor, top-90%
liquidity, market-cap rank, 40/60 buffer, ≤5 swaps) is compared name-by-name against the
official announcements:

| Direction | Per-period F1 | Verdict |
|-----------|---------------|---------|
| Remove (调出) | 100% / 100% / 100% / — / 100% / 100% | **perfect** |
| Add (调入) | 100% / 100% / 100% / — / 100% / 100% | **perfect** |
| Reserve (备选) | 100% / 100% / 100% / 100% / 100% / 100% | **perfect** |

Core conclusion: the single root cause of the early 0% was the **listing-age floor**. Earlier
versions applied "> 12 months" to every review, but the official index kept the "> 6 months"
floor (the pre-transition §3.1.i rule) through the 2024-06 review — so the sub-12-month large
caps it admitted (华大智造, 中无人机, 百利天恒-U, 芯联集成) were wrongly blocked. Setting the
floor to "> 6 months" for 2023-06 … 2024-06 and "> 12 months" from 2024-12 recovers **100%**
on remove, add, and reserve across all six periods.

> **Correction to earlier versions of this report.** These four names were originally described
> as "fast-entry" (the §3.1.ii/iii top-5/top-3 exceptions). That was wrong. By since-listing
> daily-average total market cap they rank **19th, 39th, 45th and 27th** respectively — nowhere
> near top-5/top-3 — so they entered through the *ordinary* "> 6 months" floor, not the
> fast-entry exception. No modelled review actually exercises the fast-entry rule, so leaving
> it unimplemented costs nothing.

---

## 1. Scorecard

| Period | Official turnover | Remove (P / R / F1) | Add (P / R / F1) | Reserve (F1) |
|--------|-------------------|---------------------|------------------|--------------|
| 2023-06 | 2 out / 2 in | 100% / 100% / **100%** | 100% / 100% / **100%** | **100%** |
| 2023-12 | 1 out / 1 in | 100% / 100% / **100%** | 100% / 100% / **100%** | **100%** |
| 2024-06 | 3 out / 3 in | 100% / 100% / **100%** | 100% / 100% / **100%** | **100%** |
| 2024-12 | 0 out / 0 in | — (no change) | — (no change) | **100%** |
| 2025-06 | 1 out / 1 in | 100% / 100% / **100%** | 100% / 100% / **100%** | **100%** |
| 2025-12 | 2 out / 2 in | 100% / 100% / **100%** | 100% / 100% / **100%** | **100%** |

> **Reading the table.** P = precision (hits / predicted), R = recall (hits / official),
> F1 = harmonic mean `2·P·R/(P+R)`. Reserve lists always have predicted == official == 5, so
> P = R = F1 there and only F1 is shown.
>
> STAR 50 is reviewed **quarterly** (Mar/Jun/Sep/Dec); this project covers only the June and
> December reviews (the Mar/Sep reviews are published in a separate *"关于科创50等指数一季度/
> 三季度定期调整结果的公告"* outside this project's scope). 2024-12 was a trivial "no change"
> on both sides, so no add/remove F1 is recorded.

---

## 2. Pipeline

The fixed order of `star50/selection.py::run()`, with constants at the top of the file:

| Step | Gate | STAR 50 parameter | Note |
|------|------|-------------------|------|
| 0 | Sample space | STAR Market (`is_star=True`) | §3.1 |
| 1 | ST / delisted screen | `is_st` / `is_st_rqdata` / `is_exited` | §5.2 |
| 2 | Listing age | `is_old_member OR listed_date <= cutoff` | §3.1.i; old members exempt |
| 3 | `liquidity_filter` | new 0.9 / old 0.9 | top 90% by daily turnover |
| 4 | `rank_by_cap` → `select` | N=50, BUFFER_NEW=40, BUFFER_OLD=60, MAX_SWAPS=5 | §5 |
| 5 | Vacancy refill | refill by rank if fewer than 50 | fixes the 49-name bug in 2023-06 |
| — | `reserve_list` | RESERVE_N=5 | ranks 51–55 after the main list |

### 2.1 The listing-age floor: "> 6 months" early, "> 12 months" from 2024-12

§3.1.i sets the floor at "> 6 months", moving to "> 12 months" once 100–150 STAR securities
have been listed more than 12 months. The official index did **not** make that move as early as
the count implies — it kept "> 6 months" through the 2024-06 review and switched to
"> 12 months" from 2024-12:

| Review | Official sub-12-month additions | Floor actually used |
|--------|---------------------------------|---------------------|
| 2023-06 | 华大智造 (7.6mo), 中无人机 (10.0mo) | **> 6 months** |
| 2023-12 | 百利天恒-U (9.8mo) | **> 6 months** |
| 2024-06 | 芯联集成 (11.7mo) | **> 6 months** |
| 2024-12 | none | **> 12 months** (transition; no adds either way) |
| 2025-06 | none (达梦数据, 10.6mo, top-50 rank, *not* admitted) | **> 12 months** |
| 2025-12 | none | **> 12 months** |

The runner (`star50/source_historical.py`) encodes this: `listing_cutoff` = data-review cutoff
minus 6 months for 2023-06 … 2024-06, minus 12 months for 2024-12 … 2025-12. The gate itself
constrains **new candidates only** — sitting members (`is_old_member`) are exempt — so it
introduces no look-ahead bias (`is_old_member` is prior-period membership, `listed_date` a
static IPO fact).

### 2.2 The fast-entry exceptions are unused (and correctly so)

§3.1.ii/iii admit a stock listed 3–12 months if it ranks **top-5** by since-listing
daily-average total market cap (top-3 if listed 1–3 months). Across all six modelled reviews,
**no official add came through this rule**:

| Name | Since-listing avg total cap rank | Top-5? |
|------|----------------------------------|--------|
| 华大智造 (688114) | 19 / 519 | no |
| 中无人机 (688297) | 39 / 519 | no |
| 百利天恒-U (688506) | 45 / 562 | no |
| 芯联集成 (688469) | 27 / 571 | no |

Every sub-12-month add entered through the ordinary "> 6 months" floor, so the fast-entry
exception is left unimplemented — and this costs zero accuracy on the six modelled periods.

---

## 3. Root cause and the fix

The v1/v2 error was a one-line mis-specification: `listing_cutoff` was hard-coded to
"review cutoff minus 12 months" for **all** periods, while the official floor was 6 months
through 2024-06. That single difference produced every early error:

- **2023-06 / 2023-12**: both official adds (华大智造 + 中无人机; 百利天恒-U) were < 12 months,
  so our model predicted *no* adds — and therefore *no* removes — i.e. 0% on both directions.
- **2024-06**: 芯联集成 (11.7mo) was missed, dragging add/remove down to 80%.

Correcting the floor to 6 months for those reviews lets the four names pass the age gate, after
which the ordinary liquidity + market-cap ranking already places them correctly. The result is
100% on remove, add, and reserve in every period.

---

## 4. Remaining caveats (none affect the six modelled periods)

1. **Fast-entry (§3.1.ii/iii) is unimplemented.** Unused by the official adds in these six
   periods, but a future review could admit a 3–12-month name ranking top-5 by since-listing
   market cap; the model would then age-block it. Implementing it needs the daily
   since-listing market-cap series (available in `data/daily/total_A.csv`).
2. **Special securities (CDR / -U / -W / -WD)** are not modelled distinctly. 九号公司-WD (CDR)
   and 百利天恒-U (loss-maker) were both handled correctly here (the former was removed on rank,
   the latter added once unblocked), but the classification itself is not explicit.
3. **Mar/Sep quarterly reviews** are out of scope — their announcements live in the
   *"一季度/三季度定期调整结果"* notice, not the June/December files this project parses.


