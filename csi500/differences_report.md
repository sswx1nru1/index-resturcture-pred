# CSI 500 Rebalance — Predicted vs Official Differences Report

## 0. Summary

Across 8 rebalance periods (2023-06 … 2026-12), one fixed 8-gate pipeline is compared
name-by-name against the official announcements:

| Direction | Avg F1 | Range | Verdict |
|-----------|--------|-------|---------|
| Remove | **94.7%** | 92–96% | official removal rules almost fully reproducible |
| Add | **88.3%** | 84–92% | residual concentrated in "qualitative policy exclusions" and the "50-swap cap" |
| Reserve | **73.5%** | 64–88% | structurally low; residual is boundary ranking noise (§5) |

Three key structural facts (this report's core conclusions):

1. **100% of add-side false positives are "policy exclusions".** Of the 47 "we add, official
   refuses" names, **0** appear on the official reserve list — i.e. official won't even give
   them the 501–525 bench seats. They aren't ranked slightly high; they are rejected wholesale
   by some qualitative rule we don't model (violations, ST risk, industry/financial defects)
   (§3.1).
2. **The add-side misses are bound by `MAX_SWAPS=50`, not the 400 buffer line.** All 8 periods
   swap exactly 50 names; 44 of 47 misses (94%) land in our reserve — they are the "51st–57th
   best new candidates", cut off by the 50-swap cap (§3.2). Each period's "rank of the 50th
   admitted new stock" lines up exactly with the miss ranks.
3. **The remove-side error is "incumbent rank disagreement", not missing rules.** Cambridge
   Technology (剑桥科技), Ferrotec (富乐德), and Jianyuan Trust (建元信托) recur — our cap
   measure ranks them beyond 600 (or a gate removes them outright), while the official measure
   keeps them (§4).

Three news-verified blacklist entries (东兴证券, 人福医药, 三七互娱) are now live, raising add
F1 and reserve F1 in all 8 periods (see §6 and `blacklist_report.md`).

---

## 1. Scorecard

Official lists are **remove 50 / add 50 / reserve 25** every period.

| Period | Remove (hits/50) | Add (hits/50) | Reserve (hits/25) |
|--------|------------------|---------------|-------------------|
| 2023-06 | 48 → **94%** | 46 → **92%** | 22 → **88%** |
| 2023-12 | 47 → **92%** | 42 → **84%** | 18 → **72%** |
| 2024-06 | 48 → **95%** | 42 → **84%** | 17 → **68%** |
| 2024-12 | 48 → **95%** | 46 → **92%** | 19 → **76%** |
| 2025-06 | 48 → **95%** | 46 → **92%** | 19 → **76%** |
| 2025-12 | 48 → **96%** | 45 → **90%** | 18 → **72%** |
| 2026-06 | 48 → **96%** | 43 → **86%** | 18 → **72%** |
| 2026-12 | 47 → **94%** | 43 → **86%** | 16 → **64%** |

> F1 = 2·P·R / (P+R). The three lists are equal-sized (50/50/25) every period, so P = R = F1.

---

## 2. Pipeline (8 gates)

The fixed order of `csi500/selection.py::run()`, with constants at the top of the file:

| Step | Gate | CSI 500 parameter | Note |
|------|------|-------------------|------|
| 0 | Override `is_old_member` | prior CSI 500 membership | official snapshot `000905.SH_old_members.csv` (chained fallback for 2026) |
| 1 | `universe_cut` | ChiNext/STAR >1 yr, main board by listing age | drop recent IPOs |
| 2 | `suspension_flags` | `resume_threshold` | suspension / long-suspension flags |
| 3 | `financial_loss_screen` | negative net profit | drop loss-makers |
| 4 | `blacklist_screen` | 1 name (§6) | applies only to **new candidates**, not incumbents |
| 5 | `exclude_csi300_and_top300` | TOP_EXCLUDE=300 | §2.1 |
| 6 | `liquidity_filter` | new 0.8 / old 0.9 | §2.2 |
| 7 | `rank_by_cap` → `select` | N=500, BUFFER_NEW=400, BUFFER_OLD=600, MAX_SWAPS=50 | §2.3–2.4 |
| — | `reserve_list` | RESERVE_N=25 | ranks 501–525 after the main list |

### 2.1 Drop CSI 300 and the top 300

CSI 500 covers "the 301st–800th largest" stocks, so we first drop: ① CSI 300 members; ② the top
300 by average market cap. The two sets overlap but are not identical — the CSI 300 buffer rule
can leave a "top-300-by-cap" stock **out** of CSI 300, yet §2.1 still excludes it by cap rank.
Both sets must be removed.

### 2.2 Liquidity (daily turnover)

New candidates: top 80% of the past year's daily-average turnover (`new_frac=0.8`); incumbents:
top 90% (`old_frac=0.9`). The looser incumbent threshold avoids wrongly dropping sitting members
on turnover fluctuation.

### 2.3 Buffer rules

- **New candidates**: enter first if market-cap rank ≤ 400.
- **Incumbents**: protected from removal if rank ≤ 600; rank > 600 are removal candidates.

### 2.4 Swap cap

At most 50 additions per period (10% × 500), removals equal. **This is the binding constraint on
the add side for the whole period range** (§3.2).

---

## 3. Add direction: FP = policy exclusion, FN = swap cap

Each period we add exactly 50 and official adds exactly 50, so `FP-add` = `FN-add` = 50 − hits.
Across 8 periods: **47 false positives and 47 misses**.

### 3.1 FP-add (we add, official refuses): all policy exclusions

Key evidence: **0 of the 47 false positives appear on the official reserve list**. If they were
merely "ranked slightly high", official would place them in the 501–525 bench seats (i.e.
"boundary error"); but official won't even give them a bench seat, meaning **wholesale rejection**
by an unmodelled qualitative rule. Per-period detail (rank in parentheses is the market-cap rank
after dropping CSI 300 / top 300; smaller = "deeper" misjudgement):

| Period | We add, official refuses (rank) |
|--------|---------------------------------|
| 2023-06 | 江特电机#64, 老白干酒#252, 水井坊#48, 中炬高新#215 |
| 2023-12 | 酒鬼酒#38, 世纪华通#26, 金地集团#32, 老白干酒#246, 通策医疗#25, 水井坊#94, 中炬高新#191, 国联股份#65 |
| 2024-06 | 酒鬼酒#209, 亨通光电#52, 老白干酒#350, 舍得酒业#15, 中航产融#98, 水井坊#149, 太平洋#260, 国联股份#316 |
| 2024-12 | 世纪华通#47, 舍得酒业#192, 中航产融#165, 水井坊#257 |
| 2025-06 | 东方雨虹#81, 海能达#424, 舍得酒业#356, 水井坊#299 |
| 2025-12 | 惠城环保#198, 广汇能源#43, ST联光#283, 水井坊#371, 迎驾贡酒#44 |
| 2026-06 | 泰格医药#72, 惠城环保#283, ST联光#341, 四川长虹#29, 迎驾贡酒#218, 东芯股份#81, 上纬新材#149 |
| 2026-12 | 古井贡酒#80, 泰格医药#158, 芒果超媒#153, 千里科技#91, 今世缘#179, 东芯股份#20, 上纬新材#21 |

The recurring names fall into a few groups:

1. **Baijiu / consumer** (ranked extremely high yet repeatedly refused): 水井坊 ×6, 老白干酒 ×3,
   舍得酒业 ×3, 酒鬼酒 ×2, 迎驾贡酒 ×2, 古井贡酒, 今世缘, 通策医疗. 舍得酒业 ranked #15 in
   2024-06 and 东芯股份 #20 in 2026-12, showing they are "big enough" under our measure yet the
   official list refuses — an industry/governance-level qualitative exclusion.
2. **Real-estate / financial risk**: 金地集团, 东方雨虹, 中航产融, 太平洋.
3. **ST risk / restructuring**: 世纪华通 (later ST), ST联光 (联创光电, ST in later periods),
   惠城环保.
4. **Cross-index blacklist leads**: **广汇能源 #43 (2025-12) is already on the CSI 300 blacklist**
   (controlling-shareholder violation) but not yet on the CSI 500 one — a direct candidate;
   **亨通光电 #52 (2024-06)** also overlaps the CSI 300 tier-2 list.
5. **New faces in 2026**: 泰格医药, 东芯股份, 上纬新材, 四川长虹, 芒果超媒, 千里科技 — need
   per-name verification for new violation/filing events.

### 3.2 FN-add (official adds, we miss): the 50-swap cap is the binding constraint

We add exactly 50 every period, so a "miss" = "the 51st-and-beyond best new candidate". The
per-period "rank of the 50th admitted new stock" vs the miss ranks (rank = market-cap rank after
dropping CSI 300 / top 300):

| Period | Rank of 50th admitted new | Our misses (rank) |
|--------|---------------------------|-------------------|
| 2023-06 | 283 | 大金重工#297, 江苏国信#291 (loss gate mis-drop), 金力永磁#296, 华峰测控#290 |
| 2023-12 | 291 | 双环传动#312, 中瓷电子#330, **中航电测#—**, 天孚通信#303, 太极集团#315, 旭升集团#317, 唯捷创芯#324, 信科移动#341 |
| 2024-06 | 357 | 拓维信息#384, 神州泰岳#387, 创新新材#367, **建元信托#—**, 山东出版#383, 白银有色#366, 中国汽研#372, 思特威#390 |
| 2024-12 | 376 | 神州数码#390, 中交设计#393, 龙旗科技#379, 海兴电力#380 |
| 2025-06 | 449 | 皖能电力#452, 北部湾港#451, 浙版传媒#453, 芯动联科#459 |
| 2025-12 | 421 | 科华数据#431, 双林股份#426, 太辰光#435, 长盛轴承#442, 云赛智联#424 |
| 2026-06 | 354 | 北方铜业#380, 震裕科技#396, 绿联科技#390, 永鼎股份#360, 中孚实业#375, 云天励飞#365, 佳驰科技#397 |
| 2026-12 | 205 | 盛新锂能#244, 金安国纪#224, 爱美客#212, 永辉超市#232, 华曙高科#240, 广钢气体#220, 精智达#251 |

The pattern is clear:

- **Except for 3 gate mis-drops (江苏国信 2023-06 = the `exclude_loss` loss gate, 中航电测
  2023-12, 建元信托 2024-06 — the latter two show rank `—` meaning they were removed wholesale
  by `universe_cut` / suspension / ST gates), 44/47 misses sit just past the 50th-admission line
  and 100% land in our reserve.** Those 3 gate mis-drops are exactly the 3 misses that did NOT
  land in reserve — nothing else slips between the main list and the reserve.
- The miss ranks track the "priority new candidate (rank ≤400) count": in 2026-12 there are as
  many as 89 priority new candidates, the 50 seats are filled by rank 205, so the 7 names at
  #212–251 are cut out; in 2025-06 there are only 37 priority new candidates (<50), the admission
  line retreats to #449, and the misses retreat to #451–459.
- **Conclusion**: raising add recall is not about loosening the 400 buffer line (it is rarely the
  binding constraint), but about **raising the swap cap** or **sharpening the cap measure** to push
  the "51st–57th best" candidates through the door.

---

## 4. Remove direction: incumbent rank disagreement

Remove F1 is 92–96%. The remaining 25 false positives and 18 misses fall into three groups:

### 4.1 FP-rem (we remove, official keeps)

| Period | We remove, official keeps (rank) |
|--------|----------------------------------|
| 2023-06 | 富乐德#—, 中航成飞#898, 剑桥科技#2452, 石英股份#— |
| 2023-12 | 盈趣科技#730, 富乐德#—, 光明乳业#732, 厦门银行#734, 剑桥科技#1153 |
| 2024-06 | 英科医疗#675, 富乐德#1361, 剑桥科技#806 |
| 2024-12 | 富乐德#1235, 建元信托#—, 剑桥科技#1031 |
| 2025-06 | 富乐德#865, 建元信托#—, 剑桥科技#1085 |
| 2025-12 | 建元信托#—, 剑桥科技#784 |
| 2026-06 | 建元信托#—, 步长制药#664 |
| 2026-12 | 建元信托#—, 百济神州#—, 中控技术#— |

Three names recur:

- **剑桥科技 ×6**: our cap measure always ranks it beyond 600 (#784–2452), so we remove it under
  the ">600 not protected" rule, while the official measure keeps it inside 500.
- **富乐德 ×5**: removed wholesale by `universe_cut` (recent IPO) in the two 2023 periods, then
  removed by rank #865–1361 from 2024 on, while official keeps it.
- **建元信托 ×5**: removed wholesale by ST/delisting-class gates (rank `—`), yet official keeps it
  — a case of the gates over-removing incumbents.

> Note: besides `universe_cut` / `suspension_flags` / `financial_loss_screen` / blacklist, the 5th
> gate `exclude_csi300_and_top300` also **applies to incumbents** and can remove an existing member
> wholesale, bypassing the 50-swap cap. This explains why in 2023-06…2025-06 we actually removed
> 51–52 names (50 swaps + 1–2 incumbents removed by gates) rather than exactly 50.

### 4.2 FN-rem (official removes, we keep)

| Period | Official removes, we keep (rank) |
|--------|----------------------------------|
| 2023-06 | 易事特#516, 安井食品#1 |
| 2023-12 | 广汇汽车#562, 亨通光电#41, 中航产融#92 |
| 2024-06 | 中泰化学#562, 利欧股份#603 |
| 2024-12 | 星源材质#598, 山东钢铁#624 |
| 2025-06 | 千方科技#608, 天顺风能#603 |
| 2025-12 | 风华高科#608, *ST易录#607 |
| 2026-06 | 中铁特货#657, 江苏有线#663 |
| 2026-12 | 豫园股份#707, 隧道股份#714, 龙旗科技#702 |

Two sources:

1. **Ranks right at the 600 protection line (#516–624)**: our measure ≤600 protects them, while
   the official measure ranks them beyond 600 and removes them — pure **cap-measure disagreement**,
   the same boundary noise as on the new-candidate side.
2. **A few high-rank special cases**: 安井食品#1 (2023-06, official listed it as CSI 300 reserve →
   it sits on the top-300 boundary, and official removes it from CSI 500; our 5th gate misjudged
   it), 亨通光电#41, 中航产融#92 (overlapping the §3.1 policy list, moving in and out across
   periods).

---

## 5. Why reserve accuracy stays low

Reserve = ranks 501–525 after the main list. It is the most "boundary-sensitive" of the three
lists; the mechanism is detailed in `blacklist_report.md` §4, key points:

1. **Very dense market caps in the boundary zone**: ranks 501→525 span only 4.0–6.9 亿 (8-period
   mean ~5.6 亿), ~2 千万 per rank.
2. **The reserve "absorbs" main-list misses**: 44 of 47 add misses (94%) land in our reserve
   (3/4, 7/8, 7/8, 4/4, 4/4, 5/5, 7/7, 7/7); the 3 that did not are exactly the 3 gate mis-drops
   (江苏国信/中航电测/建元信托). Whoever the main list misses gets pushed into the reserve as a
   false positive → **reserve precision is capped by main-list recall**.
3. **Harsh scoring**: ranking a name 500th (main list) vs 501st (reserve) differs by only 1 rank,
   yet counts as a full miss in both tables.

Conclusion: the residual 64–88% reserve F1 fluctuation comes from **ranking noise** in the ~5 亿
market-cap zone, not from "a list we're still missing".

---

## 6. Blacklist (qualitative violation exclusions)

> **Correction (2026-12 audit):** two of the original three entries — **601198 东兴证券** and
> **600079 人福医药** — were a **data bug, not a blacklist**. Both are long-standing CSI 500
> members missing from the backward-chained prior list (the chain omits temporary/off-cycle
> adjustments), so they looked like "new adds the official list rejects". With the official prior
> snapshots they are correctly 留任. Only **002555 三七互娱** remains a genuine hard-reject.

One news-verified, **look-ahead-free** blacklist entry (`csi500/selection.py::BLACKLIST`), with a
two-step hard threshold:

1. **Hard-rejection test**: the name **never** entered the official `add` list and **never**
   entered the official `reserve` list in any period — **and is genuinely outside the index**
   (requires a correct prior-member list; a name missing from the prior list wrongly fails this).
2. **News verification**: a public violation / filing / penalty event exists, disclosed before the
   first false-positive period.

| code | Name | Event (disclosed) | Blacklist window |
|------|------|-------------------|------------------|
| 002555 | 三七互娱 | Company + actual controller disclosure violations, filing 2023-06-28 | 2023-12…2026-12 |

**Removed (data bug, fixed)**:

| code | Name | Correct handling after fix |
|------|------|----------------------------|
| 601198 | 东兴证券 | 留任 2023-06…2025-12; model removes it in 2026-12 (off-cycle removal ~2026-10) |
| 600079 | 人福医药 | 留任 2023-06…2025-12; ST gate removes it in 2026-06 |

- **Applies only to new add candidates** (`~is_old_member & codes.isin(active)`), never evicts
  incumbents — same as CSI 300.
- **Look-ahead-free**: only events public before the first false-positive period are tabled; no
  per-name "remedied / delisted" closing date (that would leak the answer key).
- **Candidates excluded by the hard-rejection test** (sorting error, not blacklist): 国联股份
  603613, 东芯股份 688110 — both have appeared in the official `reserve`, so official considers
  them eligible; only their ranking is disputed.

Current F1 (see `blacklist_report.md` §3): remove 86–98%, add 82–92%, reserve 64–88%.

**TODO**: the §3.1 names that "never entered official add/reserve" yet are repeatedly added
(水井坊×6, 老白干酒×3, 舍得酒业×3, 世纪华通×2, 酒鬼酒×2, 中航产融×2, 迎驾贡酒×2, 联创光电×2,
惠城环保×2, 泰格医药×2, 上纬新材×2) have passed the hard-rejection test and need per-name news
verification before tabling. **广汇能源 (2025-12 #43) is already on the CSI 300 blacklist** and is
the highest-priority candidate.

---

## 7. Implemented vs not-implemented rules

| Rule | Status |
|------|--------|
| Cap ranking + buffer (400/600) | ✅ implemented |
| Liquidity (new 0.8 / old 0.9) | ✅ implemented |
| Swap cap 50 | ✅ implemented |
| Drop CSI 300 + top 300 | ✅ implemented |
| Recent-IPO / listing age | ✅ implemented (but over-removes incumbents, see §4.1) |
| Suspension | ✅ implemented |
| Loss-makers | ⚠️ implemented but too strict: hard-drops negative net profit (江苏国信 2023-06 mis-dropped, official still added it) |
| Reserve 25 | ✅ implemented |
| Qualitative blacklist (violations) | ⚠️ 3 names implemented; the §3.1 candidates still need news verification |

| 行业/治理层定性排除（白酒/地产等） | ❌ 未实现（可能是剩余 FP-add 的主因） |
| 换手上限上调 / 更准市值口径 | ❌ 未实现（调入召回率的杠杆，§3.2） |

---

## 8. 复现

```bash
.venv/bin/python csi500/source_historical.py    # 生成 8 期预测
.venv/bin/python csi500/compare_official.py     # 打印记分卡
.venv/bin/python csi500/make_comparison_xlsx.py # 生成 csi500/pred_vs_official.xlsx
```

输出工件：`predictions/<期>/csi500_output.csv`、`csi500_reserve.csv`、
`csi500/pred_vs_official.xlsx`（16 张表：每期主名单对齐 + 备选对齐）。
