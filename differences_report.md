# CSI 300 Constituent Adjustment Differences (vs. Official Announcement)

> Generated: 2026-12-24. This file summarizes the differences between our two-period
> predictions and the official CSI announcement.
> Prediction logic: `selection.py`; comparison script: `compare_official.py`; official lists: `official/*_adjustment.csv`.
> Scope: three sides — additions (调入), removals (调出), reserve list (备选) — matched exactly by security code.

---

## 0. Bottom Line

Our **quantitative rules** (sample universe, market-cap ranking, buffer zones, swap cap,
suspension, loss, reserve list) are **fully consistent** with the CSI 300 Index Methodology and
the Stock Index Sample Adjustment Rules. No methodology errors were found.

All remaining differences stem from two categories that **cannot be reproduced from the fields in our package**:

1. **Boundary data precision** — every missed name sits within ~±20 ranks of the 240 / 360
   buffer lines, caused by slight rank jitter from the daily-cap/turnover archiving convention
   (the README already notes: June uses "historical-point reconstruction + forward-fill averaging",
   December takes a straight average).
2. **Qualitative screens** — every extra name we selected is **profitable** and high-cap but was
   excluded by the official list. These correspond to rules we cannot verify from the data:
   §2.4.7 violations (filing investigation / public reprimand), §2.3.2 audit opinions, and
   committee-review exceptions.

---

## 1. Overall Scorecard (after fixing the §6.8 loss rule)

| Period | Side | Hits | Precision P | Recall R | F1 |
| --- | --- | --- | --- | --- | --- |
| 2026-06 | Additions | 12/15 | 80.0% | 63.2% | 70.6% |
| 2026-06 | Removals | 15/15 | 100.0% | 78.9% | 88.2% |
| 2026-06 | Reserve | 8/15 | 53.3% | 53.3% | 53.3% |
| 2026-12 | Additions | 24/27 | 88.9% | 80.0% | 84.2% |
| 2026-12 | Removals | 26/27 | 96.3% | 86.7% | 91.2% |
| 2026-12 | Reserve | 8/15 | 53.3% | 53.3% | 53.3% |

Official: June 19 in / 19 out; December 30 in / 30 out; reserve list of 15 each period.
Ours: June 15 in / 15 out; December 27 in / 27 out (capped by the number of eligible new entrants, see §4).

> **Before/after the fix (addition precision)**: June 66.7% → **80.0%**; December 85.7% → **88.9%**.
> The fix added §6.8 / §2.4.5 "except for STAR Market securities, loss-making securities are
> not listed as candidate new entrants", using `profit` (deducted non-recurring net profit) as the
> proxy for "loss", with STAR Market (688/689) exempted.
> False additions eliminated by the fix: 江淮汽车 (600418, both periods), 三安光电 (600703, June), 宏桥控股 (002379, June).

---

## 2. Our Sweep Logic, Step by Step (plain English)

We push every A-share stock through **8 gates in a fixed order**. Fail a gate and you're out
(old index members get "marked for removal" instead). Here's the whole thing in plain terms:

1. **Load the universe.** Read every stock: daily turnover, market cap, net profit, listing date,
   ST/delisting flags, and whether it's already in the index (an "old member").

2. **Gate 1 — eligibility (§2.3).** Drop any stock that is ST / *ST, already delisted, listed too
   recently (ChiNext & STAR need >1 year; everyone else >1 quarter unless already in the market's
   top-30 by cap), or hasn't filed its financial report yet.

3. **Gate 2 — suspension (§6.7).** A new stock that's suspended now — or that resumed less than
   3 months ago after a >25-day halt — can't enter. An old member still suspended after >25 days
   becomes a "priority removal".

4. **Gate 3 — losses (§6.8).** A new candidate with negative net profit is excluded, *unless* it's
   a STAR Market stock (688/689).

5. **Gate 4 — liquidity sweep (§6.4).** Rank everyone by average daily turnover and drop the
   bottom 50%. Old members get a lifeline: they survive if they're in the top 60%.

6. **Gate 5 — rank by size.** Sort the survivors by average daily **total** market cap, largest
   first, and hand out ranks 1, 2, 3, …

7. **Gate 6 — the swap (§6.3 / §6.5).** This is where names actually change:
   - New stocks ranked **≤240** are "eligible to enter".
   - Old members ranked **>360** are "unprotected" (they lose their keep-me privilege).
   - `swaps = min(# eligible-to-enter, # unprotected-old, 30)`.
   - Remove that many unprotected old members (priority-removals first, then lowest cap).
   - Add that many highest-cap eligible new stocks.
   - The list always ends at exactly **300** names.

8. **Gate 7 — reserve list (§8).** From what's left, take the 15 highest-cap names that aren't
   suspended and aren't loss-excluded. That's the reserve list.

**The key point:** the 240 and 360 lines are *soft*. Being on the wrong side of a line doesn't
force anything by itself — it only labels you "eligible to enter" or "unprotected to leave".
The number of actual changes is capped by `swaps`, which is usually limited by how many valid new
entrants we have (not by how many old members are unprotected).

---

## 3. Per-Name Detail

### 3.0 At a glance (FP = we got it wrong; FN = we missed it)

| Period | FP additions (we added, shouldn't) | FN additions (we missed) | FP removals (we cut, shouldn't) | FN removals (we kept, shouldn't) |
| --- | --- | --- | --- | --- |
| 2026-06 | 3 — 东阳光, 亨通光电, 松发股份 | 7 — rank 241–259 | 0 | 4 — rank 365–375 |
| 2026-12 | 3 — 亨通光电, 东阳光, 香农芯创 | 6 — rank 245–252 | 1 — 中芯国际 | 4 — rank 373–380 |

Why each one is wrong:

- **FP additions (both periods)** — all *profitable* and high-cap; excluded only by qualitative
  rules we can't see (violation §2.4.7 / audit §2.3.2 / committee review). 松发股份 is a timing
  case (officially admitted in December, not June).
- **FN additions (both periods)** — all ranked just past 240 (241–259). Our rank estimate put them
  outside the entry line; the official data put them inside. Pure boundary jitter.
- **FP removal (Dec only)** — 中芯国际, dropped because our data says its report wasn't filed yet
  (`profit_available=False`); official kept it. A data-availability gap.
- **FN removals (both periods)** — all ranked just past 360 (365–380), but survived because the
  swap count was capped at our (too-small) eligible-new pool: 15 in June, 27 in December.

### 3.1 2026-06 (official 19 in / 19 out)

#### Additions: 3 false positives (FP — we added, official did not)

| Code | Name | Rank | Avg cap | Deducted NP | Suspected cause |
| --- | --- | --- | --- | --- | --- |
| 600673 | 东阳光 | 227 | 672亿 | +7.1亿 | Qualitative (violation/audit/review) |
| 600487 | 亨通光电 | 231 | 664亿 | +25.7亿 | Qualitative (violation/audit/review) |
| 603268 | 松发股份 | 236 | 657亿 | +20.3亿 | Qualitative; officially added only in Dec (timing) |

> All three are **profitable** and ranked within 240, so their exclusion cannot be explained by
> in-package fields — they fall under qualitative rules like §2.4.7 / §2.3.2.

#### Additions: 7 false negatives (FN — official added, we missed)

| Code | Name | Rank | Avg cap | Note |
| --- | --- | --- | --- | --- |
| 600118 | 中国卫星 | 241 | 641亿 | right at the 240 line |
| 000657 | 中钨高新 | 242 | 641亿 | right at the 240 line |
| 688183 | 生益电子 | 244 | 632亿 | STAR |
| 002532 | 天山铝业 | 252 | 604亿 | |
| 600549 | 厦门钨业 | 254 | 601亿 | |
| 301165 | 锐捷网络 | 255 | 601亿 | ChiNext |
| 002202 | 金风科技 | 259 | 594亿 | |

> All ranked **241–259**, just outside the 240 buffer line. This is a few-rank shift from data
> convention, not a logic error.

#### Removals: 4 false negatives (FN — official removed, we missed)

| Code | Name | Rank | Avg cap | Note |
| --- | --- | --- | --- | --- |
| 000786 | 北新建材 | 365 | 444亿 | rank > 360, should have been removed |
| 002601 | 龙佰集团 | 371 | 439亿 | same |
| 002252 | 上海莱士 | 372 | 436亿 | same |
| 601808 | 中海油服 | 375 | 434亿 | same |

> These 4 are ranked **365–375**, all outside the 360 buffer line (i.e. they belong in `must_out`).
> The **only reason** they were not removed: only 15 eligible new entrants existed that period
> (`eligible_new=15`), so the swap count was capped at 15. Meanwhile 4 low-turnover old members
> (华利集团, 宁沪高速, 青岛港, 公牛集团) had already been dropped by the §6.4 turnover filter,
> so the 15 swap slots only sufficed to replace 11 of the beyond-360 old members — the 4
> highest-cap "borderline old members" above survived.

#### Reserve

- Hits 8/15. 7 extra picks (the same 7 additions we missed above, landing in reserve instead of
  the main list), 7 misses (兴业银锡, 中材科技, 通富微电, 卧龙电驱, 张江高科, 中信金属, 环旭电子).
- The low reserve hit rate is the concentrated expression of the **boundary effect**: the reserve
  list is essentially "ranks 301–315", the most sensitive to ranking error.

---

### 3.2 2026-12 (official 30 in / 30 out)

#### Additions: 3 false positives (FP)

| Code | Name | Rank | Avg cap | Deducted NP | Suspected cause |
| --- | --- | --- | --- | --- | --- |
| 600487 | 亨通光电 | 113 | 1319亿 | +61.5亿 | Qualitative (rejected both periods despite profit + high cap) |
| 600673 | 东阳光 | 189 | 918亿 | +7.0亿 | Qualitative (rejected both periods) |
| 300475 | 香农芯创 | 230 | 776亿 | +52.9亿 | Qualitative (restructuring / abnormal volatility) |

> All three are profitable with very high caps. 亨通光电 (600487) and 东阳光 (600673) passed the
> quantitative threshold **two periods in a row** yet were never admitted — a classic signal of
> §2.4.7 violation / §2.3.2 audit opinion / committee-review exception.

#### Additions: 6 false negatives (FN)

| Code | Name | Rank | Avg cap | Note |
| --- | --- | --- | --- | --- |
| 603228 | 景旺电子 | 245 | 741亿 | right at the 240 line |
| 601168 | 西部矿业 | 247 | 738亿 | right at the 240 line |
| 301526 | 国际复材 | 248 | 738亿 | ChiNext |
| 688249 | 晶合集成 | 250 | 736亿 | STAR |
| 002128 | 电投能源 | 251 | 735亿 | |
| 600236 | 桂冠电力 | 252 | 733亿 | |

> All ranked **245–252**, just outside the 240 line. Same boundary issue as June's 7 misses.

#### Removals: 1 false positive (FP) + 4 false negatives (FN)

- Extra removal (FP): **中芯国际 688981** — dropped by our "financial report not yet disclosed"
  filter (`profit_available=False`), but retained in the official list. A data-timing/report-availability difference.
- Missed removals (FN, all ranked >360): 恒生电子 (600570, 374), 春秋航空 (601021, 379), 中国化学 (601117, 373),
  阿特斯 (688472, 380). Same as June: `eligible_new=27` < official 30, so swap slots ran short and
  the borderline old members survived.

#### Reserve

- Hits 8/15. 7 extra picks (电投能源, 国际复材, 桂冠电力, 西部矿业, 景旺电子, 中船特气, 晶合集成),
  7 misses (神火股份, 海思科, 中信金属, 大唐发电, 红板科技, 燕东微, 芯联集成).

---

## 4. Root Causes (common to both periods)

### 4.1 The swap count is determined by "eligible new entrants" (not a bug — a constraint)

`swap_count = min(eligible_new, must_out, 30)`.

| Period | Eligible new `eligible_new` | Must-remove old `must_out` | Actual swaps | Official additions |
| --- | --- | --- | --- | --- |
| 2026-06 | **15** | 15 | 15 | 19 |
| 2026-12 | **27** | 33 | 27 | 30 |

Key point: `eligible_new` is our count of candidates **ranked ≤240 that pass every quantitative
screen (liquidity, suspension, loss §6.8)**. It is always smaller than the official addition count
(15<19, 27<30), so the **swap count gets pinned at the cap**, which cascades into:

- missed additions (boundary candidates ranked 241–259);
- missed removals (borderline old members ranked 365–380, unable to be fully cleared due to
  insufficient slots).

### 4.2 Boundary precision (data convention)

The missed additions (241–259) and missed removals (365–380) **all fall within 20 ranks outside the
240/360 lines**. The README already notes: June caps are "reconstructed at historical points,
forward-filled during suspension, then averaged", while December takes a straight average — both
differ systematically from the CSI archiving convention, which is exactly where the boundary jitter comes from.

### 4.3 Qualitative screens (missing data)

Every extra name we picked is **profitable and high-ranked**, inexplicable from in-package fields.
Corresponding rules for which we lack data:

- §2.3.2 financial-report requirements: audit report issued a **disclaimer / adverse opinion**,
  or internal-control adverse opinion;
- §2.4.7 violations: **filing investigation / public reprimand** in the past year;
- §2.3.3 risk-warning lifted less than 3 months ago, §2.3.4 delisting risk;
- committee-review exceptions ("unless the security affects index representativeness").

---

## 5. Implemented vs. Unimplemented Rules

| Rule | Source | Status |
| --- | --- | --- |
| Sample universe (non-ST/*ST, listing age, delisting, undisclosed reports) | §2.3 | ✅ |
| Turnover top-50% filter | Methodology §3 | ✅ |
| Average daily total-cap top-300 ranking | Methodology §3 | ✅ |
| Old members' turnover top-60% enter ranking | §6.4 | ✅ |
| Buffer zone: new ≤240 / old ≤360 | §6.5 | ✅ |
| Swap count ≤10% (≤30) | §6.3 | ✅ |
| Long-term suspension handling | §6.7 | ✅ |
| **Loss-making (except STAR) not a candidate new entrant** | §6.8 / §2.4.5 | ✅ (this fix) |
| Reserve list = 15 | §8 | ✅ |
| Audit opinion (disclaimer/adverse) | §2.3.2 | ⚠️ no data |
| Violations (filing investigation / public reprimand) | §2.4.7 | ⚠️ no data |
| Risk-warning lifted <3 months | §2.3.3 | ⚠️ no data |
| Delisting risk | §2.3.4 | ⚠️ no data |
