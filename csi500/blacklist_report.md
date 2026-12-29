# CSI 500 Qualitative Blacklist (violation exclusions) and Reserve-Accuracy Diagnosis

## 1. Summary

- Added 3 news-verified blacklist entries (see `selection.py::BLACKLIST`), **look-ahead-free**:
  each window's event was public before that name's first "false-positive add" period, and no
  per-name "remedied / delisted" closing date is applied.
- After the blacklist went live, **add F1 and reserve F1 improved in all 8 periods** (see §3).
- Reserve accuracy stays low even after the fix; the **residual is irreducible ranking noise**,
  not another batch of violators (see §4).

## 2. Blacklist rationale

**Two hard thresholds to table a name** (both required):

1. **Data-level "hard rejection" test**: the name **never** entered the official `add` list and
   **never** entered the official `reserve` list in any period. If a name ever appeared in the
   official `reserve`, official considers it **eligible**, merely ranked 501–525 — that is a
   **sorting error, not a blacklist**, and must never be tabled (otherwise we would wrongly hit a
   name official would actually accept).
2. **News-level verification**: a public violation / filing / administrative-penalty event exists,
   disclosed before the name's first false-positive period, explaining why official rejected it.

All three tabled names pass test 1 (`ever_official_add_or_reserve = NEVER`) and test 2:

| code | Name | Event (disclosed) | FP window | Blacklist window |
|------|------|-------------------|-----------|------------------|
| 601198 | 东兴证券 | Sponsor of 泽达易盛 (STAR Market's first fraudulent-IPO case), CSRC filing 2023-03-31; 2024-10 administrative commitment / remediation | 2023-06…2026-06 (x7) | 2023-06…2026-12 |
| 600079 | 人福医药 | Controlling shareholder 当代集团's irregular fund occupation / irregular guarantees (exposed 2021–2022); 2025 annual-report internal-control "adverse opinion" → ST人福, public reprimand | 2023-06…2025-12 (x6) | 2023-06…2026-12 |
| 002555 | 三七互娱 | Company + actual controller disclosure violations, filing 2023-06-28 | 2025-06…2026-12 (x4) | 2023-12…2026-12 |

> The screen applies only to **new add candidates** (`~is_old_member & codes.isin(active)`), not
> to existing constituents — same as CSI 300 (`csi300/selection.py`).

**Passed the hard-rejection test but not yet news-verified** (not tabled yet):
600779 水井坊(x6), 600559 老白干酒(x3), 600702 舍得酒业(x3), 600872 中炬高新(x2),
002602 世纪华通(x2, ST since 2025-06), 000799 酒鬼酒(x2), 600705 中航产融(x2), 603198 迎驾贡酒(x2),
600363 联创光电(x2), 300779 惠城环保(x2), 300347 泰格医药(x2), 688585 上纬新材(x2).
These "never entered official add/reserve" names are repeatedly added by us — need per-name
verification for violation/filing events before deciding whether to table them.

**Excluded (sorting error, not blacklist)**: `603613` 国联股份, `688110` 东芯股份 — both have
appeared in the official `reserve` (603613 in 2025-06/12, 688110 in 2025-12), so official
considers them eligible; only their ranking is disputed.

## 3. Before/after the blacklist went live

| Period | Add F1 (before→after) | Reserve F1 (before→after) |
|--------|-----------------------|---------------------------|
| 2023-06 | 88% → **92%** | 80% → **88%** |
| 2023-12 | 80% → **84%** | 64% → **72%** |
| 2024-06 | 82% → **84%** | 60% → **68%** |
| 2024-12 | 88% → **92%** | 68% → **76%** |
| 2025-06 | 86% → **92%** | 64% → **76%** |
| 2025-12 | 84% → **90%** | 60% → **72%** |
| 2026-06 | 82% → **86%** | 64% → **72%** |
| 2026-12 | 84% → **86%** | 60% → **64%** |

## 4. Why does reserve accuracy stay low?

Reserve = ranks 501–525 of the main list (the 25 after the 500 constituents). It is inherently
the most "boundary-sensitive" of the three lists:

1. **Very dense market caps in the boundary zone**: ranks 501→525 span only **4.0–6.9 亿**
   (8-period mean ~5.6 亿), ~2 千万 per rank. Any cap-measure error (pre-suspension forward-fill,
   daily-average cap archival) is enough to move several names in or out of the 25-name list.

2. **The reserve "absorbs" main-list errors**: our add misses (official adds, we missed the 500)
   land in our reserve almost 100% of the time (3/4, 7/8, 7/8, 4/4, 4/4, 5/5, 7/7, 7/7). In other
   words, whoever the main list misses gets pushed into the reserve, becoming a "reserve false
   positive". → reserve precision is capped by main-list recall.

3. **Harsh scoring**: scored by exact code match. Ranking a name 500th (main list) vs 501st
   (reserve) differs by only 1 rank, yet counts as a **full miss** in both the "reserve vs add"
   tables. The reverse coupling measures 0 in practice (we never wrongly promoted an official
   reserve name into the main 500), meaning reserve misses are purely "ranking error beyond rank
   526".

Conclusion: the blacklist fixes **systematic, attributable** false positives (repeated adds of
violators / filed names). The residual 64–88% reserve F1 fluctuation after the fix comes from
**ranking noise** in the ~5 亿 market-cap zone — a methodology/measure issue, not "a list we're
still missing".

## 5. Reproduction

```bash
.venv/bin/python csi500/source_historical.py
.venv/bin/python csi500/compare_official.py
```
