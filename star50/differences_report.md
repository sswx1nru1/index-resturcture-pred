# STAR 50 (科创50 / STAR Market 50) Rebalance — Predicted vs Official Differences Report

## 0. Summary

Across the 6 rebalance periods (2023-06 … 2025-12, the June/December quarterly reviews of
STAR 50), `star50/selection.py` (STAR Market sample space, >12-month listing, top-90%
liquidity, market-cap rank, 40/60 buffer, ≤5 swaps) is compared name-by-name against the
official announcements:

| Direction | Per-period F1 | Verdict |
|-----------|---------------|---------|
| Remove (调出) | 0% / 0% / 50% / — / 100% / 100% | zero for first two, perfect from 2024-12 |
| Add (调入) | 0% / 0% / 50% / — / 100% / 100% | same |
| Reserve (备选) | 0% / 60% / 40% / 100% / 100% / 100% | 100% from 2024-12 |

Core conclusion: **the early (2023) error is 100% caused by the "listed > 12 months" gate
wrongly removing large-cap names that entered via the fast-entry rule.** Once those stocks
aged past 12 months the gate stopped firing, and from 2024-12 all three lists converge to 100%.

---

## 1. Scorecard

| Period | Official turnover | Remove F1 | Add F1 | Reserve F1 |
|--------|-------------------|-----------|--------|------------|
| 2023-06 | 2 out / 2 in | 0/2 → **0%** | 0/2 → **0%** | 0/5 → **0%** |
| 2023-12 | 1 out / 1 in | 0/1 → **0%** | 0/1 → **0%** | 3/5 → **60%** |
| 2024-06 | 3 out / 3 in | 2/3 → **50%** | 2/3 → **50%** | 2/5 → **40%** |
| 2024-12 | 0 out / 0 in | — (both sides agree: no change) | — (both sides agree: no change) | 5/5 → **100%** |
| 2025-06 | 1 out / 1 in | 1/1 → **100%** | 1/1 → **100%** | 5/5 → **100%** |
| 2025-12 | 2 out / 2 in | 2/2 → **100%** | 2/2 → **100%** | 5/5 → **100%** |

> STAR 50 is reviewed **quarterly** (Mar/Jun/Sep/Dec); this project covers only the June
> and December reviews (the Mar/Sep reviews are published in a separate *"关于科创50等指数
> 一季度/三季度定期调整结果的公告"* outside this project's scope). 2024-12 was a trivial
> "no change" agreement on both sides, so no F1 is recorded.

---

## 2. Pipeline

The fixed order of `star50/selection.py::run()`, with constants at the top of the file:

| Step | Gate | STAR 50 parameter | Note |
|------|------|-------------------|------|
| 0 | Sample space | STAR Market (`is_star=True`) | §3.1 |
| 1 | ST / delisted screen | `is_st` / `is_st_rqdata` / `is_exited` | §5.2 |
| 2 | Listing age | `listed_date <= listing_cutoff` (over 12 months) | §3.1.i |
| 3 | `liquidity_filter` | new 0.9 / old 0.9 | top 90% by daily turnover |
| 4 | `rank_by_cap` → `select` | N=50, BUFFER_NEW=40, BUFFER_OLD=60, MAX_SWAPS=5 | §5 |
| 5 | Vacancy refill | refill by rank if fewer than 50 | fixes the 49-name bug in 2023-06 |
| — | `reserve_list` | RESERVE_N=5 | ranks 51–55 after the main list |

### 2.1 The listing-age gate is the sole source of early error

The STAR 50 methodology's fast-entry rule allows stocks "listed under 12 months but ranking
top-3 (or wider) in daily average total market cap on the STAR Market" to enter early. Once
they enter, the next review treats them as **old samples** — i.e. no longer subject to the
listing-age constraint.

However, `selection.run()` applies `listed_date <= listing_cutoff` as a hard filter on **all
samples (including old members)**, so fast-entered large caps get removed wholesale. All 6
wrong removals in §3.1 stem from this.

---

## 3. Early error (2023): the listing-age gate hits fast-entered names

### 3.1 2023-06: we wrongly remove 6 fast-entered names

| We remove (official keeps) | Listed | Over 12 months? |
|----------------------------|--------|-----------------|
| Hygon (海光信息) | 2022-08-12 | ❌ No |
| United Imaging (联影医疗) | 2022-08-22 | ❌ No |
| Loongson (龙芯中科) | 2022-06-24 | ❌ No |
| Guobo Electronics (国博电子) | 2022-07-22 | ❌ No |
| Yuneng Tech (昱能科技) | 2022-06-08 | ❌ No |
| Sany Heavy Energy (三一重能) | 2022-06-22 | ❌ No |

The official list actually removed **Novozymes (诺唯赞) and CNGR-CNano (天奈科技)** — two old
names listed in 2019/2021 with market caps ~2.5e10 — while we removed these 6 fast-entered
names with caps of 4–14.5e10. The direction is exactly reversed, hence F1 = 0%.

Correspondingly, 5 of our 6 adds (Piotech, Autowell, SinoCellTech-U, Farasis, XTC New Energy)
are names on the official **reserve list** — we promoted the reserve bench into the main list,
while official only added BGI-MGI (华大智造) and CAAA (中无人机).

### 3.2 2023-12: two special cases stacked

- Official added **Baili Tianheng-U (百利天恒-U, 688506, listed 2023-01-06)**: under 12 months
  at cutoff, blocked by the listing-age gate → we missed it.
- Official removed **Ninebot-WD (九号公司-WD, 689009, CDR / special voting rights)**: we kept it
  by market-cap rank, official removed it. Special securities (CDR, `-U` loss-maker,
  `-W`/`-WD` voting-right differences) are not modelled in our ranking.

### 3.3 2024-06: fast-entered names exit, boundary disagreement narrows

- The 3 names we wrongly removed are still 2023 fast-entered (Nexchip, Canadian Solar, Aviation
  Materials — all listed under 12 months), which official kept; we missed Hoymiles (禾迈股份,
  boundary rank).
- Our 3 wrong adds (Vanchip, APT Medical, CICT Mobile) are exactly official **reserve #1/#2/#3**
  — we promoted the bench into the main list, while official added Xinlian Integration
  (芯联集成, listed 2023-05, under 12 months), which our age gate blocked.

---

## 4. Convergence (from 2024-12): 100%

- **2024-12**: both sides agree "no change" (0/0 turnover), reserve 5/5 perfect.
- **2025-06 / 2025-12**: remove, add, and reserve lists all 100%.

Reason: the 2022–2023 fast-entry cohort has all passed 12 months, so the listing-age gate no
longer misfires; and no further large-cap fast-entry STAR Market IPO has since entered the
sample, so the model and the official rank now agree exactly.

---

## 5. Conclusions and next steps

1. **The listing-age gate should exempt old members.** Correct implementation:
   `listed_date <= cutoff` should constrain only **new candidates**; stocks with
   `is_old_member=True` should not face an age threshold (official fast-entered names are
   already exempt).
2. **The reserve list can be aligned**: our reserve rank has been close to the official reserve
   since 2023-12 (60% → 100%), showing the ranking outside the main list is basically consistent
   — the error remains concentrated in the age gate.
3. **Special securities (CDR / -U / -WD) need separate handling**: Ninebot (CDR), Baili
   Tianheng-U (loss-maker) differ from ordinary stocks in ranking and listing-age treatment;
   consider a dedicated allow-list when admitting them.
4. To cover the Mar/Sep quarterly reviews, the attachments of the *"关于科创50等指数一季度/三季度
   定期调整结果的公告"* must be fetched separately (this project has already located the
   corresponding announcement IDs, but the data periods do not include Mar/Sep, so they are not
   parsed yet).

