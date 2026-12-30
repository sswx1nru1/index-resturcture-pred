# STAR 50 (科创50) Constituent Weight Methodology

## Goal

Compute the **index weight (percentage)** for the 50 predicted constituents in `predictions/{period}/star50_output.csv`, and add a `weight_pct` column (unit: %, table sum ≈ 100).

Weights are assigned **only to companies in our prediction list**, even if our predictions differ from the official constituents.

---

## Official weight definition

The CSI index value is defined as:

$$
\text{Index} = \frac{\sum_i (\text{Price}_i \times \text{Adjusted Shares}_i \times \text{Weight Factor}_i)}{\text{Divisor}} \times 1000
$$

where:

- **Adjusted Shares** = Total Shares × Capping Ratio; the capping ratio comes from "free-float ratio → tiered capping" (i.e. the free-float share count).
- **Weight Factor** ∈ (0, 1], used to enforce the STAR 50 caps: **single constituent ≤ 10%, top-5 aggregate ≤ 40%**.

The constituent weight is:

$$
w_i = \frac{\text{Adjusted Market Cap}_i}{\sum_j \text{Adjusted Market Cap}_j}
= \frac{\text{Price}_i \times \text{Adjusted Shares}_i \times \text{Weight Factor}_i}{\sum_j (\text{Price}_j \times \text{Adjusted Shares}_j \times \text{Weight Factor}_j)}
$$

The divisor cancels out when computing percentages, so it is not needed.

---

## Data availability (the key constraint)

This repository does **not** contain the following data required for the official weight:

| Data | Available | Notes |
|---|---|---|
| Total market cap (A-share) | ✅ `avg_market_cap` | Mean total market cap over the observation window (from `data/daily/total_A.csv`) |
| Free-float shares / free-float ratio | ❌ Missing | Cannot compute the tiered-capping ratio |
| Official weight factor | ❌ Missing | Cannot directly reproduce the 10%/40% caps |
| Historical official weights (2023–2025) | ❌ Missing | csindex only exposes the latest month snapshot |

### Attempts to obtain official historical weights (unsuccessful)

The csindex.com.cn frontend was fully reverse-engineered (`app.js` + index-detail chunks), and each endpoint was verified:

| Source | Result |
|---|---|
| `closeweight/000688closeweight.xls` static file | ✅ 50 names, but **latest month only** (2026-11-30) |
| `top10new` API | ✅ top-10 only, latest date only, no date parameter |
| `sample-information` / `index-sample-information` | ❌ 500 error |
| Date-suffixed files in the OSS bucket (`…_20231231.xls`) | ❌ 404 |
| Wayback Machine / jina.ai proxy | ❌ network-blocked (HTTP 000) |

**Conclusion**: csindex free endpoints do not provide historical constituent weights for 2023–2025. Exact historical weights require **Tushare Pro `index_weight`** (a token is needed) or Wind/Choice.

---

## Method used (approximation)

Because free-float and the official weight factor are unavailable, we use a **total-market-cap weighting + STAR 50 cap constraints** approximation:

1. **Raw weights**: use `avg_market_cap` (mean total market cap) as the size proxy:

   $$
   r_i = \frac{\text{avg\_market\_cap}_i}{\sum_j \text{avg\_market\_cap}_j}
   $$

   This implicitly assumes every constituent has a 100% free-float ratio.

2. **Apply the weight-factor constraints** (iterate until convergence):
   - Single cap: $w_i \le 10\%$, excess compressed proportionally;
   - Top-5 cap: $\sum_{\text{top5}} w_i \le 40\%$, excess compressed proportionally;
   - Re-normalize after each compression so $\sum w_i = 100\%$.

3. **Output**: `weight_pct = w_i × 100` (4 decimal places).

This method reproduces the **structure** of the STAR 50 weight factor (the 10%/40% caps), but differs systematically from official weights because it **does not deduct locked-up shares** — non-free-float shares are counted toward the weight.

---

## Output

- Script: `star50/weights.py`
- Result: a new `weight_pct` column added to each of the 6 rebalance periods `predictions/{period}/star50_output.csv` (2023-06 … 2025-12).
- Official current snapshot (latest month only, for reference): `official/star50_weights/000688closeweight_20261130.csv`

### Top weights per period

| Period | Max weight | #1 name | #2 name |
|---|---|---|---|
| 2023-06 | 5.74% | 晶科能源 | 联影医疗 |
| 2023-12 | 6.35% | 金山办公 | 海光信息 |
| 2024-06 | 6.67% | 海光信息 | 金山办公 |
| 2024-12 | 8.05% | 海光信息 | 金山办公 |
| 2025-06 | 9.97% | 海光信息 | 寒武纪 |
| 2025-12 | 10.00% (at cap) | 海光信息 | 寒武纪 |

---

## Limitations and improvement paths

1. **Not the official weight**: assuming a 100% free-float ratio systematically over-weights constituents with locked-up shares.
2. **Exact fix**: integrate Tushare Pro `index_weight` (`000688.SH`) to obtain exact weights for any historical date, replacing `weight_pct`.
3. **Next-best fix**: if free-float shares become available (e.g. Tushare `daily_basic.free_share`), apply tiered capping first to get the capping ratio, then overlay the 10%/40% caps to approach the official value.
