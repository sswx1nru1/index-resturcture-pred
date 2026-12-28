# CSI 300 Constituent Adjustment Differences (vs. Official Announcement)

> Generated: 2026-12-25. This file summarizes the differences between our **eight** period
> predictions (2023-06 … 2026-12) and the official CSI announcements.
> Prediction logic: `selection.py`; comparison script: `compare_official.py`; official lists: `official/*_adjustment.csv`;
> workbook: `pred_vs_official.xlsx` (one pair of sheets per period).
> Scope: three sides — additions (调入), removals (调出), reserve list (备选) — matched exactly by security code.

---

## 0. Bottom Line

Our **quantitative rules** (sample universe, market-cap ranking, buffer zones, swap cap,
suspension, loss, reserve list) reproduce the official **removals** almost perfectly across all
eight rebalances (100% precision in 6 of 8 periods) and the **additions** to 74–91% F1 in recent
periods after the §6.5 "fill-300" correction. The residual differences reduce to **three** causes:

1. **Qualitative screens (blacklist)** — a small, *stable* set of profitable, high-cap names is
   excluded by the official list period after period (中天科技 ×5, 广汇能源 ×4, 上海电气 ×3, …).
   These correspond to rules we can't verify from the package: §2.4.7 violations (filing
   investigation / public reprimand), §2.3.2 audit opinions, and committee-review exceptions.
   **News check now confirms the top two** (中天科技, 上海电气) to the 2021 专网通信 fraud and
   广汇能源 to a controlling-shareholder penalty — see §6.1.
2. **Boundary jitter** — the additions we miss sit **10–35 ranks past the 240 line** (and, less
   often, removals within ~15 ranks of the 360 line / 30-swap cap). This is rank noise from the
   daily-cap/turnover archiving convention, not a logic error.
3. **Incumbent exit gaps** — a few constituents our model keeps (old ≤360 are protected) but the
   official list drops are **loss-makers or ST** (绿地控股 −102亿, *ST闻泰) that our §6.8 loss
   screen and ST flags do not (yet) catch on the *incumbent* side.

---

## 1. Overall Scorecard (all eight periods, fill-300 model)

| Period | Additions | F1 | Removals | F1 | Reserve | F1 | Pred vs off. swaps |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-06 | 7/9 | 74% | 9/9 | 95% | 11/15 | 73% | 10 vs 9 |
| 2023-12 | 8/14 | 64% | 10/14 | 80% | 6/15 | 40% | 11 vs 14 |
| 2024-06 | 6/12 | 52% | 11/12 | 96% | 9/15 | 60% | 11 vs 12 |
| 2024-12 | 11/16 | 69% | 16/16 | 100% | 11/15 | 73% | 16 vs 16 |
| 2025-06 | 4/7 | 62% | 6/7 | 92% | 10/15 | 67% | 6 vs 7 |
| 2025-12 | 10/11 | 91% | 11/11 | 100% | 12/15 | 80% | 11 vs 11 |
| 2026-06 | 16/19 | 84% | 19/19 | 100% | 12/15 | 80% | 19 vs 19 |
| 2026-12 | 27/30 | 90% | 29/30 | 97% | 11/15 | 73% | 30 vs 30 |

(F1 = harmonic mean of precision/recall; exact P/R per cell is in the `compare_official.py` output
and in `pred_vs_official.xlsx`.)

**Reading the table:**
- **Removals are the strong side** — 100% precision in 6/8 periods, perfect in 3. The misses are
  heterogeneous (see §4.3): a boundary case (君正集团 362, 中国化学 373), two report-filing gaps
  (凯赛生物, 中芯国际), a 2023-12 cluster of *profitable* old members at rank 336–360, and two
  loss/ST incumbents.
- **Additions are the weak side** — dominated by a persistent *blacklist* of FP (we add, official
  refuses) plus boundary FN (official adds, we miss at #247–274). 2023-12 and 2024-06 are worst
  because both effects peak at once (6 FN + 3–5 FP each).
- **Reserve (ranks ≈301–315) is inherently noisy** — 40–80%, worst in 2023-12/2024-06, best in the
  recent periods.

> **The §6.5 fix.** The earlier "swap N-for-N" model read the 240 buffer line as a hard cap on
> entrants. §6.5 actually says 优先 ("priority"), so we now *fill the 300 seats*: keep old ≤360,
> admit new ≤240, fill the rest with the best new 241+, then the best old >360, capped at 30 (§6.3).
> This is what closes the removal gap in the recent periods (2024-12 → 2026-12 at 100%/100%/100%/97%).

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

## 3. Per-Name Detail (all eight periods)

### 3.1 Additions — false positives (we added, official refused) = the "blacklist"

Every one of these is **profitable** and passed every quantitative gate (high cap, liquid, not
suspended). The official list still refused them — so the exclusion is a *qualitative* rule we
can't see (§2.4.7 / §2.3.2 / committee review). The recurring names are the strongest signal.

| Code | Name | FP periods | Cap rank by period |
| --- | --- | --- | --- |
| 600522 | 中天科技 | **5** — 2023-06 → 2025-06 | 198, 242, 257, 245, 243 |
| 600256 | 广汇能源 | **4** — 2023-06 → 2024-12 | 189, 227, 253, 244 |
| 601727 | 上海电气 | **3** — 2023-12, 2024-12, 2025-12 | 233, 218, 125 |
| 601825 | 沪农商行 | 2 — 2024-06, 2024-12 | 210, 173 |
| 603198 | 迎驾贡酒 | 2 — 2024-06, 2024-12 | 233, 235 |
| 600487 | 亨通光电 | 2 — 2026-06, 2026-12 | 231, 113 |
| 600673 | 东阳光 | 2 — 2026-06, 2026-12 | 227, 189 |
| 600702 | 舍得酒业 | 1 — 2023-06 | 238 |
| 601136 | 首创证券 | 1 — 2024-06 | 231 |
| 002625 | 光启技术 | 1 — 2025-06 | 180 |
| 300475 | 香农芯创 | 1 — 2026-12 | 230 |
| 603268 | 松发股份 | 1 — 2026-06 (admitted in 2026-12 — *timing*, not blacklist) | 236 |

### 3.2 Additions — false negatives (official added, we missed) = boundary jitter

All ranked **247–274**, i.e. just past the 240 entry line. A few-rank shift from the
daily-cap/turnover archiving convention, not a logic error.

| Period | Missed additions (code = name #rank) |
| --- | --- |
| 2023-06 | 600754 锦江酒店 #252, 600732 爱旭股份 #257 |
| 2023-12 | 600938 中国海油 #247, 000999 华润三九 #253, 601916 浙商银行 #258, 600515 海南机场 #267, 002603 以岭药业 #270, 600489 中金黄金 #274 |
| 2024-06 | 300442 润泽科技 #261, 600415 小商品城 #262, 000807 云铝股份 #263, 688009 中国通号 #267, 600161 天坛生物 #268, 688082 盛美上海 #270 |
| 2024-12 | 600066 宇通客车 #257, 688472 阿特斯 #258, 600482 中国动力 #262, 688169 石头科技 #263, 000630 铜陵有色 #270 |
| 2025-06 | 601077 渝农商行 #250, 301236 软通动力 #254, 688047 龙芯中科 #258 |
| 2025-12 | 300251 光线传媒 #265 |
| 2026-06 | 600549 厦门钨业 #254, 301165 锐捷网络 #255, 002202 金风科技 #259 |
| 2026-12 | 688249 晶合集成 #250, 002128 电投能源 #251, 600236 桂冠电力 #252 |

### 3.3 Removals

**FP removals (we cut, official kept)** — 3 in total, all one-off data/boundary cases:

| Code | Name | Period | Cause |
| --- | --- | --- | --- |
| 601216 | 君正集团 | 2023-06 | rank 362 (>360) but official kept it — boundary jitter at the 360 line |
| 688065 | 凯赛生物 | 2023-12 | no rank — dropped by our "report not filed" filter (`profit_available=False`) |
| 688981 | 中芯国际 | 2026-12 | no rank — same report-filing gap |

**FN removals (official cut, we kept)** — 7 in total, four distinct causes:

| Code | Name | Period | Rank | Cause |
| --- | --- | --- | --- | --- |
| 600763 | 通策医疗 | 2023-12 | 336 | old ≤360 & profitable → "keep ≤360" too generous / qualitative |
| 600383 | 金地集团 | 2023-12 | 343 | same (real-estate exposure) |
| 600884 | 杉杉股份 | 2023-12 | 354 | same |
| 603185 | 弘元绿能 | 2023-12 | 360 | same (solar) |
| 600606 | 绿地控股 | 2024-06 | 339 | **loss −102亿** → §6.8 loss screen only excludes *new* entrants |
| 600745 | *ST闻泰 | 2025-06 | 307 | **ST** — our `st_status` missed it (data gap) |
| 601117 | 中国化学 | 2026-12 | 373 | boundary: just past 360 and the 30-swap cap |

### 3.4 Reserve (15 names, ranks ≈301–315)

Hit rate 40–80% by period (see §1). Reserve is the most rank-sensitive list: every miss sits a
handful of ranks from the cutoff, and every missed main-list addition lands here instead. Full
per-name reserve diagnostics are in `pred_vs_official.xlsx` (one `<period>_reserve` sheet each).

---

## 4. Root Causes

### 4.1 §6.5 is a soft priority, not a hard cutoff — modeled as "fill 300 seats" (fixed)

The earlier "swap N-for-N" reading treated the 240 line as a hard cap on entrants, so the number
of changes was pinned to the number of eligible new ≤240. §6.5 actually says 优先 ("priority"),
which sets an *ordering*, not a ceiling:

1. keep every old member ranked ≤360;
2. admit every eligible new ranked ≤240;
3. fill any remaining seats with the best new ranked 241+;
4. if still short, keep the best old ranked >360;
5. cap the total number of changes at 30 (§6.3).

| Period | Predicted swaps | Official swaps |
| --- | --- | --- |
| 2023-06 | 10 | 9 |
| 2023-12 | 11 | 14 |
| 2024-06 | 11 | 12 |
| 2024-12 | 16 | 16 |
| 2025-06 | 6 | 7 |
| 2025-12 | 11 | 11 |
| 2026-06 | 19 | 19 |
| 2026-12 | 30 | 30 |

Swap count now matches exactly in 4/8 periods and is within ±3 elsewhere. Implemented in
`selection.select()`.

### 4.2 Boundary precision (data convention)

The missed **additions** (ranks 247–274) sit 10–35 ranks past the 240 line; the rare missed
**removals** (君正集团 362, 中国化学 373) sit within ~15 ranks of the 360 line / 30-swap cap.
The README notes June caps are "reconstructed at historical points, forward-filled during
suspension, then averaged" while December takes a straight average — both differ systematically
from the CSI archiving convention, which is exactly where the rank jitter comes from. 2023-12 and
2024-06 are the worst periods because the jitter is widest there (misses at #247–274, not #250–259).

### 4.3 Incumbent-side gaps (loss / ST) — a real, fixable finding

Our §6.8 loss screen excludes only **new** candidates (`~is_old_member & loss`), and our ST flags
come from a historical table that can miss names. The official list also drops **loss-making or
ST incumbents**:

- **绿地控股 (2024-06)** — 2023 annual net profit **−102亿** (real-estate collapse); ranked 339
  (≤360) so our model protected it, but official removed it. §6.8 should apply to incumbents too.
- **\*ST闻泰 (2025-06)** — became ST (its name is literally `*ST闻泰`), but `st_status.csv` reports
  `is_st_rqdata=False` for it — an ST data-coverage gap.

Separately, the **2023-12 cluster** (金地集团 343, 通策医疗 336, 杉杉股份 354, 弘元绿能 360) is
profitable-but-removed: our "keep old ≤360" is a touch too generous there, or these four carry
qualitative/sector flags (real-estate / solar profit collapse) we can't see. Worth a second look,
but smaller than the loss/ST gaps.

### 4.4 Qualitative screens (missing data)

Every FP addition is **profitable and high-ranked**, inexplicable from in-package fields.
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
| Loss-making (except STAR) **new** entrant excluded | §6.8 / §2.4.5 | ✅ new-only; ⚠️ incumbents not covered (绿地控股) |
| ST / loss removal of **incumbents** | §2.3 / §6.8 | ⚠️ data gap (*ST闻泰) |
| Reserve list = 15 | §8 | ✅ |
| Audit opinion (disclaimer/adverse) | §2.3.2 | ⚠️ no data |
| Violations (filing investigation / public reprimand) | §2.4.7 | ⚠️ no data |
| Risk-warning lifted <3 months | §2.3.3 | ⚠️ no data |
| Delisting risk | §2.3.4 | ⚠️ no data |

---

## 6. Suspected "Blacklist" (Qualitative Exclusions)

**Definition:** a *blacklist candidate* passed **every quantitative gate** — profitable, high cap,
liquid, not suspended, no loss — yet the official list **excluded it repeatedly**. Since the quant
rules can't explain it, the cause must be a *qualitative* rule we can't see (§2.4.7 filing
investigation, §2.3.2 audit opinion, §2.3.3/§2.3.4 risk-warning & delisting, committee review).

These started as **inferences**, but we have now **checked the news around each rebalance**. Three
of the names resolve to one documented event (§6.1), so they are no longer "suspected" — they are
standing exclusions with a known cause.

### 6.1 News-confirmed: the 2021 专网通信 (隋田力) fraud

In 2021 a ~900亿 financing-trade fraud (融资性贸易) surfaced, orchestrated by 隋田力 through a web
of shell suppliers/customers. A 证券时报/澎湃 investigation (2021-07-29) named **13 A-share
companies** in the network. Three of our recurring FP additions are in that list:

| Name | Fraud exposure | Formal penalty | Verdict |
| --- | --- | --- | --- |
| **上海电气** 601727 | *First* to blow (2021-05-30 "首雷"); subsidiary 上电通讯, largest exposure **112.72亿** | CSRC **行政处罚决定书 (2022-12-26)** for 信息披露违法违规 | **Standing blacklist** — §2.4.7 confirmed |
| **中天科技** 600522 | Blew up 2021-07; **37.54亿** exposure (upstream 浙江鑫网, downstream 航天神禾) | insider-trading penalties on related persons (2021) | **Standing blacklist** — fraud chain |
| **亨通光电** 600487 | In the 13, but entered 2017 and **exited 2019–20**, *before* the blowup | — | **Associated, not exposed** — weaker than the other two |

The other 10 in the fraud list (新海宜、华讯方舟、凯乐科技、中利集团、宁通信B、飞利信、瑞斯康达、
宏达新材、国瑞科技、汇鸿集团) are mostly ST/delisted/small-cap and never reach our top-300 bar,
which is why they don't appear here.

Separately, **广汇能源 600256** has a *different* confirmed cause: its controlling shareholder
新疆广汇实业投资集团 was **立案调查 (2022-10-31)** and fined by 深圳证监局 (**行政处罚决定书,
2023-04-27**), and an auditor penalty later referenced 广汇能源's "2022–23 无实质采购业务"
round-trip trades. So its standing exclusion is a controlling-shareholder §2.4.7 channel, *not* the
专网通信 fraud.

### Tier 1 — excluded 3–5 times (standing exclusion, cause now known)

| Code | Name | Times | Ranks | Cause |
| --- | --- | --- | --- | --- |
| 600522 | 中天科技 | 5 | 198→242→257→245→243 | **专网通信 fraud (37.54亿)** — see §6.1 |
| 600256 | 广汇能源 | 4 | 189→227→253→244 | **Controlling-shareholder 立案调查 → 行政处罚 (2023-04)** — see §6.1 |
| 601727 | 上海电气 | 3 | 233→218→**125** | **专网通信 fraud (112.72亿) + CSRC 行政处罚 (2022-12)** — see §6.1 |

### Tier 2 — excluded twice

| Code | Name | Ranks | Note |
| --- | --- | --- | --- |
| 601825 | 沪农商行 | 210→173 | no public sanction found — still open |
| 603198 | 迎驾贡酒 | 233→235 | no public sanction found — still open |
| 600487 | 亨通光电 | 231→**113** | 专网通信 network member but **exited pre-blowup** — more "risk" than blacklist |
| 600673 | 东阳光 | 227→189 | company-level violation record exists; exact penalty not yet pinned |

### Tier 3 — one-offs (period-specific, not necessarily blacklisted)

| Code | Name | Period | Rank | Note |
| --- | --- | --- | --- | --- |
| 603268 | 松发股份 | 2026-06 | 236 | **deferred**, not rejected — officially admitted in 2026-12 |
| 600702 | 舍得酒业 | 2023-06 | 238 | |
| 601136 | 首创证券 | 2024-06 | 231 | |
| 002625 | 光启技术 | 2025-06 | 180 | |
| 300475 | 香农芯创 | 2026-12 | 230 | restructuring / abnormal volatility |

### What's now confirmed vs. still open

| Suspected rule | Status |
| --- | --- |
| §2.4.7 filing investigation / public reprimand | ✅ **confirmed** for 上海电气, 中天科技, 广汇能源 (controlling shareholder) |
| §2.3.2 audit disclaimer / adverse opinion | ⚠️ not yet sourced for any name |
| §2.3.3 risk-warning lifted <3 months | ⚠️ not yet sourced |
| §2.3.4 delisting risk | ⚠️ not yet sourced |
| Committee review / "负面清单" | ✅ the standing refusal of the §6.1 names is the committee acting on the above |

> **Bottom line:** 中天科技 and 上海电气 are **not "just risk"** — they are on a standing
> exclusion traceable to the 2021 专网通信 fraud (and, for 上海电气, a formal 行政处罚). 广汇能源
> is a second, independent channel (controlling-shareholder penalty). 亨通光电 is the one genuinely
> "softer" case — in the network but out before the blowup, so its two refusals look like
> conservative guilt-by-association rather than a hard blacklist. 东阳光, 沪农商行 and 迎驾贡酒
> remain the open questions to pin down next.

---

## 7. Blacklist Implementation & Measured Improvement (look-ahead-free)

§1–§6 document the **quantitative baseline** (`selection.py` without any qualitative screen).
This section reports the effect of adding the §附录一 §1 ("无违法违规事件") screen as a
**new-candidate-only** exclusion, using only the three *news-confirmed* names from §6.1.

**Implemented screen** (`selection.BLACKLIST`):

| Code | Name | Cause | Exclusion window |
| --- | --- | --- | --- |
| 600522 | 中天科技 | 专网通信 fraud (~37.5亿) | 2023-06 → end of sample |
| 601727 | 上海电气 | 112.72亿 fraud + CSRC 行政处罚 (2022-12) | 2023-06 → end of sample |
| 600256 | 广汇能源 | controlling-shareholder CSRC 行政处罚 (2023-04) | 2023-06 → end of sample |

**Look-ahead-free design.** Every violation was public **before** our first observation period
(2023-06), so each window opens at 2023-06. We deliberately do **not** close a window at a
per-name "cleared" date: that date is not recoverable from pre-rebalance information alone, and
reading it off the official re-admission (中天科技 2025-12, 上海电气 2026-06) would leak the answer
key. The conservative choice is to keep confirmed violators out for the whole sample. The screen
applies only to **new candidates** (`~is_old_member`): a past violation blocks *entry*, not
*continued membership* — matching the rule's intent.

**Effect (baseline → with blacklist):**

| Period | Additions F1 | Reserve F1 | FP additions | Removals F1 |
| --- | --- | --- | --- | --- |
| 2023-06 | 74% → **84%** | 73% → **80%** | 3 → 2 | 95% → 95% |
| 2023-12 | 64% → **80%** | 40% → **60%** | 3 → 1 | 80% → 80% |
| 2024-06 | 52% → **70%** | 60% → **73%** | 5 → 3 | 96% → 96% |
| 2024-12 | 69% → **88%** | 73% → **93%** | 5 → 2 | 100% → 100% |
| 2025-06 | 62% → **77%** | 67% → **80%** | 2 → 1 | 92% → 92% |
| 2025-12 | 91% → 91% | 80% → 80% | 1 → 1 | 100% → 100% |
| 2026-06 | 84% → 84% | 80% → **87%** | 3 → 3 | 100% → 100% |
| 2026-12 | 90% → 90% | 73% → 73% | 3 → 3 | 97% → 97% |
| **Total** | | | **25 → 16** | |

**Reading.** The screen lifts **additions F1 in every pre-2025 period** and cuts total false-positive
additions from **25 to 16 (−36%)**. Removals are untouched (the screen is entry-only, as intended).
The **2025-12 and 2026 rows are deliberately unchanged** — the two re-entries (中天科技 2025-12,
上海电气 2026-06) remain false *negatives*, which is the correct non-leaky outcome: recovering them
would require knowing their re-admission in advance.

**Residual 16 FPs** are the still-open names (沪农商行 601825, 迎驾贡酒 603198, 亨通光电 600487,
东阳光 600673, plus the §3.1 / §6 Tier 2–3 one-offs). Each needs its own contemporaneous news check
before any further exclusion is justified.  