# SSE 50 Rebalance — Predicted vs Official Differences Report

## 0. Summary

Across the 6 rebalance periods (2023-06 … 2025-12), `sse50/selection.py`
(comprehensive rank = market-cap rank + turnover rank; sample space = SSE 180)
is compared name-by-name against the official announcements:

| Direction | Avg F1 | Range | Verdict |
|-----------|--------|-------|---------|
| Remove (调出) | **84.8%** | 80–100% | stable; residual is "comprehensive-rank" boundary noise |
| Add (调入) | **57.8%** | 0–100% | structurally low; 2025-06 collapsed to 0 |

Two structural facts (this report's core findings):

1. **The add-side residual = comprehensive-rank disagreement + sample-space proxy bias.**
   Foxconn Industrial Internet (工业富联, ×5) and Bank of Jiangsu (江苏银行, ×4) are
   repeatedly added by us and rejected by the official list; AMEC (中微公司), Cambricon
   (寒武纪), Montage (澜起科技), AVIC Shenyang (中航沈飞), Guotai Haitong (国泰海通),
   and Chalco (中国铝业) are officially added but ranked outside our top 50 (§3). Another
   3 names — Hygon (海光信息), Seres (赛力斯), and Huadian New Energy (华电新能) — are
   **sample-space proxy bias**: they enter SSE 180 and SSE 50 in the *same* period, and
   because we proxy the sample space with the *previous* SSE 180 membership we never see
   them (§3.2).
2. **The remove side is stable at 80–100%**, with the only recurring miss being SAIC Motor
   (上汽集团) in three periods (2023-06/12, 2024-06) where we remove it and the official
   list keeps it — pure boundary-rank noise (§4).

⚠️ The official SSE 50 adjustment announcement does **not** publish a reserve list (unlike
the CSI series and STAR 50), so our reserve cannot be validated; `sse50_reserve.csv` is
for internal reference only.

---

## 1. Scorecard

Official turnover per period: **5 out / 5 in** for 2023-06 … 2024-12, and **4 out / 4 in**
for 2025-06 / 2025-12.

| Period | Remove (hits/official) | Add (hits/official) |
|--------|------------------------|---------------------|
| 2023-06 | 4/5 → **80%** | 5/5 → **100%** |
| 2023-12 | 4/5 → **80%** | 4/5 → **80%** |
| 2024-06 | 4/5 → **80%** | 2/5 → **40%** |
| 2024-12 | 4/5 → **80%** | 3/5 → **60%** |
| 2025-06 | 4/4 → **100%** | 0/4 → **0%** |
| 2025-12 | 4/4 → **88.9%**¹ | 3/4 → **66.7%**¹ |

> ¹ In 2025-12 we swapped 5 names while the official list swapped 4, so F1 ≠ hit rate.
> In every other period both sides swap equal counts, so P = R = F1 = hit rate.

---

## 2. Pipeline

The fixed order of `selection.run()`, with constants at the top of `sse50/selection.py`:

| Step | Gate | SSE 50 parameter | Note |
|------|------|------------------|------|
| 0 | Sample space | SSE 180 constituents (`000010.SH_old_members.csv`) | §3.1 |
| 1 | ST / delisted screen | `is_st` / `is_st_rqdata` / `is_exited` | §5.2 |
| 2 | `blacklist_screen` | empty | expert "not suitable as a sample" |
| 3 | `comprehensive_rank` | cap rank + turnover rank summed | §3.2 comprehensive rank |
| 4 | `select_by_rank` | N=50, BUFFER_NEW=40, BUFFER_OLD=60, MAX_SWAPS=5 | §5.1 |
| — | reserve | next 5 by comprehensive rank | internal reference |

### 2.1 Comprehensive rank

The SSE 50/180 measure is "daily average total market-cap rank + daily average turnover
rank" (the two ranks summed, lower is better). `comprehensive_rank` ranks `avg_market_cap`
and `avg_turnover` (descending) inside the sample space, sums them, then ranks once more.

### 2.2 Sample-space proxy (known bias)

The input package only ships `000010.SH_old_members.csv` (SSE 180's **previous** period
constituents) — not the current-period SSE 180 constituents, and not the SSE 180
methodology. v1 therefore proxies the current sample space with the previous SSE 180
membership, meaning **SSE 180's own turnover (18 names per period) is not modelled**.
This is the source of the three misses in §3.2.

---

## 3. Add direction

### 3.1 FP-add (we add, official rejects): comprehensive-rank disagreement

| Period | We add, official rejects |
|--------|--------------------------|
| 2023-06 | (none — perfect) |
| 2023-12 | Foxconn Industrial Internet |
| 2024-06 | Bank of Jiangsu, Foxconn Industrial Internet, Huatai Securities |
| 2024-12 | Bank of Jiangsu, Foxconn Industrial Internet |
| 2025-06 | SAIC Motor, Bank of Jiangsu, Foxconn Industrial Internet, Sugon |
| 2025-12 | Bank of Jiangsu, Foxconn Industrial Internet |

- **Foxconn Industrial Internet ×5, Bank of Jiangsu ×4**: our comprehensive rank keeps
  them around rank 40 (inside the buffer), while the official measure keeps them outside
  the top 50. Both are classic "large cap + high turnover" boundary names where the
  official view differs.
- **Sugon (中科曙光, 2025-06)**: we add one period early and official rejects; official
  only adds it in 2025-12 (where we hit) — purely boundary-timing noise.
- **Huatai Securities (2024-06)**: correctly removed by us in 2023-06, then re-added by us
  and rejected in 2024-06.

### 3.2 FN-add (official adds, we miss): sample-space proxy + rank disagreement

| Period | Official adds, we miss | Inside our sample space? |
|--------|------------------------|--------------------------|
| 2023-12 | Hygon | ❌ No (entered SSE 180 the same period) |
| 2024-06 | China Mobile, China National Nuclear Power, AMEC | ✅ Yes |
| 2024-12 | Seres, Cambricon | Seres ❌ (entered SSE 180 same period), Cambricon ✅ |
| 2025-06 | AVIC Shenyang, Guotai Haitong, Chalco, Montage | ✅ All |
| 2025-12 | Huadian New Energy | ❌ No (entered SSE 180 same period) |

- **Sample-space proxy bias (3 names)**: Hygon, Seres, and Huadian New Energy are all
  "enter SSE 180 then immediately enter SSE 50" stocks. Because we proxy the sample space
  with the previous SSE 180 membership, we never see them — a structural miss that requires
  modelling SSE 180's own turnover to fix.
- **Comprehensive-rank disagreement (the other 8 names)**: AMEC, Cambricon, Montage, AVIC
  Shenyang, Guotai Haitong, Chalco, China Mobile, and China National Nuclear Power are all
  inside our sample space but ranked outside our top 50. Most are semiconductor / tech /
  defense "high-turnover + recently strong" names, where the official turnover measure is
  more sensitive.

---

## 4. Remove direction

### 4.1 FP-rem (we remove, official keeps)

| Period | We remove, official keeps |
|--------|---------------------------|
| 2023-06 | SAIC Motor |
| 2023-12 | SAIC Motor |
| 2024-06 | SAIC Motor |
| 2024-12 | Haitian Flavouring (海天味业) |
| 2025-06 | (none — perfect) |
| 2025-12 | Beijing-Shanghai High-Speed Railway (京沪高铁) |

- **SAIC Motor ×3**: our comprehensive rank puts it beyond the rank-60 protection line for
  three straight periods; the official measure keeps it until 2024-12, when official finally
  removes it (and we hit that period). A classic boundary name.

### 4.2 FN-rem (official removes, we keep)

| Period | Official removes, we keep |
|--------|---------------------------|
| 2023-06 | Conch Cement (海螺水泥) |
| 2023-12 | *ST Wingtech (闻泰科技) |
| 2024-06 | Huayou Cobalt (华友钴业) |
| 2024-12 | GigaDevice (兆易创新) |
| 2025-06 | (none) |
| 2025-12 | (none) |

One name per period, all boundary names ranked near the 50–60 protection line: our measure
protects them while the official measure ranks them beyond 60 and removes them — the same
boundary noise as the add side.

---

## 5. Conclusions and next steps

1. **The low add F1 is driven by the comprehensive-rank measure, not missing rules.** The
   40/60 buffer and ≤5 swap cap are both modelled correctly; the residual concentrates on a
   narrow boundary between ranks 40–60.
2. **The sample-space proxy is structural**: the 3 misses (Hygon, Seres, Huadian New Energy)
   can only be removed by modelling the current-period SSE 180 constituents (or using the
   official SSE 180 sample space directly).
3. **SSE 50 has no reserve list to validate against**; our reserve is internal-only. To align
   with official data one would need to scrape "拟生效样本/备选名单" (pending-effective
   samples / reserve) from the index page — not done here.
4. Priority follow-ups: ① bring in the current-period SSE 180 sample space; ② calibrate the
   `avg_turnover` statistic (official is more sensitive to semiconductor/tech names); ③
   targeted re-review of recurring boundary names — SAIC Motor, Foxconn Industrial Internet,
   Bank of Jiangsu.

