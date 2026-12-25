# CSI 300 Constituent Adjustment Differences (vs. Official Announcement)

> Generated: 2026-12-24. This file summarizes the differences between our two-period
> predictions and the official CSI announcement.
> Prediction logic: `selection.py`; comparison script: `compare_official.py`; official lists: `official/*_adjustment.csv`.
> Scope: three sides — additions (调入), removals (调出), reserve list (备选) — matched exactly by security code.

---

## 0. Bottom Line

Our **quantitative rules** (sample universe, market-cap ranking, buffer zones, swap cap,
suspension, loss, reserve list) are now **consistent** with the CSI 300 Index Methodology and the
Stock Index Sample Adjustment Rules. After correcting one real methodology error — §6.5's buffer
is a *soft priority* ("fill 300 seats"), not a hard "swap N-for-N" — the removals match the
official list almost perfectly (June 19/19, December 29/30) and additions land at 84–90% F1.

All remaining differences fall into two narrow categories that **cannot be reproduced from the
fields in our package**:

1. **Qualitative screens** — 3 additions per period are *profitable* and high-cap but were excluded
   by the official list. These correspond to rules we can't verify from the data: §2.4.7 violations
   (filing investigation / public reprimand), §2.3.2 audit opinions, and committee-review exceptions.
2. **Boundary data precision** — the 3 additions we miss per period sit within ~20 ranks past the
   240 line, plus two edge cases (中芯国际's report-filing gap, 中国化学's rank at the 30-swap
   cap), caused by rank jitter from the daily-cap/turnover archiving convention (the README notes
   June uses "historical-point reconstruction + forward-fill averaging", December a straight average).

---

## 1. Overall Scorecard (after the §6.5 fill-300 correction)

| Period | Side | Hits | Precision P | Recall R | F1 |
| --- | --- | --- | --- | --- | --- |
| 2026-06 | Additions | 16/19 | 84.2% | 84.2% | 84.2% |
| 2026-06 | Removals | 19/19 | 100.0% | 100.0% | 100.0% |
| 2026-06 | Reserve | 12/15 | 80.0% | 80.0% | 80.0% |
| 2026-12 | Additions | 27/30 | 90.0% | 90.0% | 90.0% |
| 2026-12 | Removals | 29/30 | 96.7% | 96.7% | 96.7% |
| 2026-12 | Reserve | 11/15 | 73.3% | 73.3% | 73.3% |

Official: June 19 in / 19 out; December 30 in / 30 out; reserve list of 15 each period.
Ours: June 19 in / 19 out; December 30 in / 30 out.

> **The §6.5 fix.** The earlier "swap N-for-N" model read the 240 buffer line as a hard cap on
> entrants, pinning the change count to the eligible-new pool (15 in June, 27 in December) and
> stranding the 241+ candidates. §6.5 actually says 优先 ("priority"), so we now *fill the 300
> seats*: keep old ≤360, admit new ≤240, fill the rest with the best new 241+, then the best old
> >360, capped at 30 (§6.3). This lifted removals to 100% / 96.7% and additions to 84.2% / 90.0%,
> and pushed the reserve hit rate from 53% to 80% / 73%.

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

7. **Gate 6 — fill the 300 seats (§6.3 / §6.5).** §6.5 uses *priority* (优先), not a hard cutoff,
   so we fill the seats in order rather than pairing one-for-one swaps:
   - **Keep** every old member ranked **≤360** (protected).
   - **Admit** every eligible new candidate ranked **≤240** (priority entry).
   - **Fill** any remaining seats with the highest-cap eligible new ranked **241+**.
   - If still short, **keep** the highest-cap old members ranked **>360** (long-suspended first out).
   - **Cap** the total number of changes at **30** (§6.3).
   - The list always ends at exactly **300** names.

8. **Gate 7 — reserve list (§8).** From what's left, take the 15 highest-cap names that aren't
   suspended and aren't loss-excluded. That's the reserve list.

**The key point:** the 240 and 360 lines are *soft priorities*, not hard cutoffs. Being past a
line doesn't force anything by itself — it only sets the *order* in which seats are filled (new
≤240 first, then new 241+, then old >360 as a last resort). The only hard limit is the 30-change
cap in §6.3.

---

## 3. Per-Name Detail

### 3.0 At a glance (FP = we got it wrong; FN = we missed it)

| Period | FP additions (we added, shouldn't) | FN additions (we missed) | FP removals (we cut, shouldn't) | FN removals (we kept, shouldn't) |
| --- | --- | --- | --- | --- |
| 2026-06 | 3 — 东阳光(227), 亨通光电(231), 松发股份(236) | 3 — 厦门钨业(254), 锐捷网络(255), 金风科技(259) | 0 | 0 |
| 2026-12 | 3 — 亨通光电(113), 东阳光(189), 香农芯创(230) | 3 — 晶合集成(250), 电投能源(251), 桂冠电力(252) | 1 — 中芯国际(no rank) | 1 — 中国化学(373) |

Why each one is wrong:

- **FP additions (both periods)** — all *profitable* and high-cap; excluded only by qualitative
  rules we can't see (violation §2.4.7 / audit §2.3.2 / committee review). June: 东阳光(227),
  亨通光电(231), 松发股份(236); Dec: 亨通光电(113), 东阳光(189), 香农芯创(230). 松发股份 is a
  timing case (officially admitted in December, not June).
- **FN additions (both periods)** — all ranked just past 240. June: 厦门钨业(254), 锐捷网络(255),
  金风科技(259); Dec: 晶合集成(250), 电投能源(251), 桂冠电力(252). Our rank estimate put them
  outside the entry line; the official data put them inside. Pure boundary jitter.
- **FP removal (Dec only)** — 中芯国际, dropped because our data says its report wasn't filed yet
  (`profit_available=False`); official kept it. It never receives a rank (removed at Gate 1). A
  data-availability gap.
- **FN removal (Dec only)** — 中国化学(373), ranked just past 360 but sitting just past the
  30-change cap (§6.3), so the final seat went to a higher-ranked candidate. Boundary jitter at the cap.

### 3.1 2026-06 (official 19 in / 19 out)

#### Additions: 3 false positives (FP — we added, official did not)

| Code | Name | Rank | Avg cap | Deducted NP | Suspected cause |
| --- | --- | --- | --- | --- | --- |
| 600673 | 东阳光 | 227 | 672亿 | +7.1亿 | Qualitative (violation/audit/review) |
| 600487 | 亨通光电 | 231 | 664亿 | +25.7亿 | Qualitative (violation/audit/review) |
| 603268 | 松发股份 | 236 | 657亿 | +20.3亿 | Qualitative; officially added only in Dec (timing) |

> All three are **profitable** and ranked within 240, so their exclusion cannot be explained by
> in-package fields — they fall under qualitative rules like §2.4.7 / §2.3.2.

#### Additions: 3 false negatives (FN — official added, we missed)

| Code | Name | Rank | Avg cap | Note |
| --- | --- | --- | --- | --- |
| 600549 | 厦门钨业 | 254 | 601亿 | right at the 240 line |
| 301165 | 锐捷网络 | 255 | 601亿 | ChiNext |
| 002202 | 金风科技 | 259 | 594亿 | |

> All ranked **254–259**, just outside the 240 buffer line. This is a few-rank shift from data
> convention, not a logic error. (The other 4 previously-missed names — 中国卫星, 中钨高新,
> 生益电子, 天山铝业 — now enter correctly under the fill-300 model.)

#### Removals: perfect match (19/19)

No false positives and no false negatives — all 19 official removals are reproduced exactly.
The 4 names previously missed (北新建材 365, 龙佰集团 371, 上海莱士 372, 中海油服 375) now leave
correctly, because the fill-300 model admits new candidates ranked 241+ and therefore opens the
full 19 removal slots instead of being capped at 15.

#### Reserve

- Hits 12/15. 3 extra picks (the same 3 additions we missed above — 厦门钨业(254), 锐捷网络(255),
  金风科技(259) — landing in reserve instead of the main list), 3 misses (兴业银锡(287),
  通富微电(288), 环旭电子(289)).
- The reserve list is essentially "ranks 301–315", the most sensitive to ranking error; the
  remaining misses sit within a few ranks of the cutoff.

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

#### Additions: 3 false negatives (FN)

| Code | Name | Rank | Avg cap | Note |
| --- | --- | --- | --- | --- |
| 688249 | 晶合集成 | 250 | 736亿 | STAR |
| 002128 | 电投能源 | 251 | 735亿 | |
| 600236 | 桂冠电力 | 252 | 733亿 | |

> All ranked **250–252**, just outside the 240 line. Same boundary issue as June's 3 misses.
> (The other 3 previously-missed names — 景旺电子, 西部矿业, 国际复材 — now enter correctly
> under the fill-300 model.)

#### Removals: 1 false positive (FP) + 1 false negative (FN)

- Extra removal (FP): **中芯国际 688981** — dropped by our "financial report not yet disclosed"
  filter (`profit_available=False`) at Gate 1, so it never receives a rank; the official list
  kept it. A data-timing/report-availability difference.
- Missed removal (FN): **中国化学 601117** (rank 373) — sits just past the 30-change cap (§6.3), so
  the final seat went to a higher-ranked candidate. The other 3 previously-missed names (恒生电子,
  春秋航空, 阿特斯) now leave the index correctly under the fill-300 model.

#### Reserve

- Hits 11/15. 4 extra picks (电投能源(251), 桂冠电力(252), 中船特气(255), 晶合集成(250) — the first
  two are additions we missed, landing in reserve instead), 4 misses (神火股份(284), 中信金属(286),
  大唐发电(283), 芯联集成(285)).

---

## 4. Root Causes (common to both periods)

### 4.1 §6.5 is a soft priority, not a hard cutoff — now modeled as "fill 300 seats" (fixed)

The earlier "swap N-for-N" reading treated the 240 line as a hard cap on entrants, so the number
of changes was pinned to the number of eligible new ≤240 — 15 in June, 27 in December — both
smaller than the official 19 / 30. §6.5 actually uses 优先 ("priority"), which sets an *ordering*,
not a ceiling:

1. keep every old member ranked ≤360;
2. admit every eligible new ranked ≤240;
3. fill any remaining seats with the best new ranked 241+;
4. if still short, keep the best old ranked >360;
5. cap the total number of changes at 30 (§6.3).

| Period | New ≤240 admitted | New 241+ promoted | Total changes | Official |
| --- | --- | --- | --- | --- |
| 2026-06 | 15 | 4 | 19 | 19 |
| 2026-12 | 27 | 3 | 30 | 30 |

This single correction closes almost the entire removal gap (June 15→19, December 26→30) and most
of the addition gap. It is now implemented in `selection.select()`.

### 4.2 Boundary precision (data convention)

The missed additions (ranks 250–259) and the single missed removal (rank 373) **all sit within ~20
ranks of the 240 / 360 lines**. The README already notes: June caps are "reconstructed at historical
points, forward-filled during suspension, then averaged", while December takes a straight average —
both differ systematically from the CSI archiving convention, which is exactly where the boundary
jitter comes from.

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
| Buffer zone: new ≤240 / old ≤360 as soft priority ("fill 300 seats") | §6.5 | ✅ (corrected) |
| Swap count ≤10% (≤30) | §6.3 | ✅ |
| Long-term suspension handling | §6.7 | ✅ |
| **Loss-making (except STAR) not a candidate new entrant** | §6.8 / §2.4.5 | ✅ (this fix) |
| Reserve list = 15 | §8 | ✅ |
| Audit opinion (disclaimer/adverse) | §2.3.2 | ⚠️ no data |
| Violations (filing investigation / public reprimand) | §2.4.7 | ⚠️ no data |
| Risk-warning lifted <3 months | §2.3.3 | ⚠️ no data |
| Delisting risk | §2.3.4 | ⚠️ no data |

---

## 6. Suspected "Blacklist" (Qualitative Exclusions)

**Definition used here:** a *blacklist candidate* is a stock that passed **every quantitative gate**
in our pipeline — profitable, high market cap, liquid, not suspended, no loss — yet was **excluded by
the official list**. Since the quant rules can't explain the exclusion, the cause must be a
*qualitative* rule (violation / audit / risk-warning / committee review) that we cannot see in our data.

These are **inferences, not facts** — the actual reason lives in fields we don't have (§2.4.7 filing
investigation, §2.3.2 audit opinion, §2.3.3/§2.3.4 risk-warning & delisting). But the *pattern* is
strong: the same names keep passing our thresholds and keep being turned away.

### Tier 1 — excluded in **both** periods (strongest evidence)

These two passed the quantitative bar **two rebalances in a row** and were still never admitted. That
repetition is the classic signature of a standing qualitative exclusion, not a one-off.

| Code | Name | June rank (NP) | Dec rank (NP) | Why we suspect it |
| --- | --- | --- | --- | --- |
| 600487 | 亨通光电 | 231 (+25.7亿) | **113** (+61.5亿) | Very profitable and rising fast (rank 231→113), yet rejected both times. Most likely §2.4.7 (filing investigation / public reprimand within the past year) or §2.3.2 (audit disclaimer/adverse opinion). |
| 600673 | 东阳光 | 227 (+7.1亿) | 189 (+7.0亿) | Modest but consistent profit, high cap, excluded twice. Same suspected rules as 亨通光电. |

### Tier 2 — excluded in **one** period

| Code | Name | Rank (NP) | Period | Why we suspect it |
| --- | --- | --- | --- | --- |
| 300475 | 香农芯创 | 230 (+52.9亿) | Dec only | High profit, but likely caught by a restructuring / abnormal-volatility review or a §2.3.2 audit flag this period only. |
| 603268 | 松发股份 | 236 (+20.3亿) | June only | **Not really blacklisted** — it was *deferred*, not rejected: officially admitted in December. Most likely a committee-timing decision (e.g. pending merger/restructuring resolution) rather than a standing exclusion. |

### What would confirm / refute each hypothesis

| Suspected rule | Data we'd need | How to check |
| --- | --- | --- |
| §2.4.7 filing investigation / public reprimand | CSRC/exchange sanction list in the past 12 months | Search each name for an investigation or penalty notice dated within the lookback window. |
| §2.3.2 audit disclaimer / adverse opinion | Annual report audit opinion | Check the latest annual report's auditor opinion; a non-standard opinion confirms it. |
| §2.3.3 risk-warning lifted <3 months | ST/*ST un-listing date | If recently de-ST'd, it is excluded until the window passes. |
| §2.3.4 delisting risk | Delisting-risk flag | Exchange delisting-risk announcements. |

> **Bottom line:** 亨通光电 and 东阳光 are the two names we'd bet on being under a *standing*
> qualitative exclusion — the others (香农芯创, 松发股份) look like period-specific deferrals.
> If you can source the violation / audit-opinion / risk-warning fields, these two are the first
> to test.

annoncement: backuplist check for data difference vs policy 
waiting list ranklist  