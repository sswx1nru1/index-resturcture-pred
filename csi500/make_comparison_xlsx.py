"""Build pred_vs_official.xlsx — aligned predicted vs official CSI 500 comparison.

Two sheets per period:
  1. "<period>"          — final-500 alignment, with reserve flags on the
                            mismatch rows (policy vs boundary diagnosis).
  2. "<period>_reserve"  — our 25-name reserve list vs the official reserve list.

The official announcement CSV only carries the *changes* (removed/added/reserve), so the
official final-500 is reconstructed as: old_members - removed + added.

Key diagnostic (see the user's question):
  * an addition-FP that appears on the official waitlist (reserve) is a BOUNDARY
    error (policy OK, we just ranked it slightly too high);
  * an addition-FP that is absent from the official waitlist is a POLICY
    exclusion (it would not even be allowed onto the waitlist).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def norm(code: str) -> str:
    return str(code).split(".")[0].strip().zfill(6)


# --- shared name map (instrument_reference, consistent across periods) ---
PERIODS = (
    "2023-06", "2023-12", "2024-06", "2024-12",
    "2025-06", "2025-12", "2026-06", "2026-12",
)
NAMES: dict[str, str] = {}
for period in PERIODS:
    ref = pd.read_csv(ROOT / f"data/{period}/instrument_reference.csv", dtype={"code": "string"})
    for _, r in ref.iterrows():
        NAMES[norm(r["code"])] = r["symbol"]


# --- prior membership (official snapshot, forward-chained fallback for 2026) ---
# 2023-06..2025-12 read the official pre-rebalance snapshot; the 2026 periods have
# no snapshot, so they are forward-chained from official data: after(P) = before(P)
# − 调出(P) + 调入(P) using official/csi500/<P>_adjustment.csv — mirroring
# csi500/source_historical.py.  (The legacy csi500_old_members.csv is backward-chained
# and omits temporary adjustments, so it must NOT be used.)
PRIOR: dict[str, set[str]] = {}
_chained: set[str] = set()
for period in PERIODS:
    seed = ROOT / f"data/{period}/000905.SH_old_members.csv"
    if seed.exists():
        old = pd.read_csv(seed, dtype={"code": "string"})
        _chained = {norm(c) for c in old["code"]}
    PRIOR[period] = set(_chained)
    # advance the official chain: after(P) = before(P) − 调出 + 调入
    adj = pd.read_csv(ROOT / f"official/csi500/{period}_adjustment.csv", dtype={"code": "string"})
    removed = {norm(c) for c in adj.loc[adj["direction"] == "调出", "code"]}
    added = {norm(c) for c in adj.loc[adj["direction"] == "调入", "code"]}
    _chained = (_chained - removed) | added


def load_official(period: str) -> dict:
    """Return removed set, added set, and {code: reserve_pos(1..25)}."""
    adj = pd.read_csv(ROOT / f"official/csi500/{period}_adjustment.csv", dtype={"code": "string"})
    removed = {norm(c) for c in adj.loc[adj["direction"] == "调出", "code"]}
    added = {norm(c) for c in adj.loc[adj["direction"] == "调入", "code"]}
    reserve = {
        norm(r["code"]): int(r["rank"])
        for _, r in adj.loc[adj["direction"] == "备选"].iterrows()
    }
    return {"removed": removed, "added": added, "reserve": reserve}


def official_final(period: str, off: dict) -> set[str]:
    olds = PRIOR[period]
    return (olds - off["removed"]) | off["added"]


def our_output(period: str) -> set[str]:
    out = pd.read_csv(ROOT / f"predictions/{period}/csi500_output.csv", dtype={"code": "string"})
    return {norm(c) for c in out["code"]}


def our_reserve(period: str) -> dict[str, int]:
    """Return {code: global_market_cap_rank} for our 25-name reserve list."""
    res = pd.read_csv(ROOT / f"predictions/{period}/csi500_reserve.csv", dtype={"code": "string"})
    out = {}
    for _, r in res.iterrows():
        out[norm(r["code"])] = int(r["rank"])  # global rank, not position
    return out


def classify(code: str, in_old: set[str], in_pred: set[str], in_off: set[str]) -> str:
    pred = code in in_pred
    off = code in in_off
    if pred and off:
        return "MATCH"
    if pred and not off:
        return "FN-rem" if code in in_old else "FP-add"
    # off and not pred
    return "FP-rem" if code in in_old else "FN-add"


def main_note(code: str, typ: str, off_reserve: dict[str, int]) -> str:
    if typ == "MATCH":
        return ""
    if typ.startswith("FP-add"):
        r = off_reserve.get(code)
        if r is not None:
            return f"On the official reserve list (rank #{r}) → boundary error, not policy (just ranked slightly high)"
        return "Not on the official reserve list → suspected policy exclusion"
    if typ.startswith("FN-add"):
        return "Official added, we missed → hit the 50-swap cap (ranked slightly behind)"
    if typ.startswith("FP-rem"):
        return "We removed, official kept → incumbent rank under-estimated / data gap"
    # FN-rem
    return "We kept, official removed → boundary error (hit the 50-swap cap)"


def build_main_sheet(period: str, off: dict, off_reserve: dict[str, int]) -> pd.DataFrame:
    olds = PRIOR[period]
    pred = our_output(period)
    official = official_final(period, off)
    our_res = our_reserve(period)

    rows = []
    for c in sorted(pred | official):
        typ = classify(c, olds, pred, official)
        rows.append({
            "predicted_code": c if c in pred else "",
            "predicted_name": NAMES.get(c, "") if c in pred else "",
            "official_code": c if c in official else "",
            "official_name": NAMES.get(c, "") if c in official else "",
            "status": "MATCH" if typ == "MATCH" else ("PRED ONLY" if c in pred else "OFFICIAL ONLY"),
            "type": "" if typ == "MATCH" else typ,
            "official_reserve_rank": off_reserve.get(c, ""),
            "our_reserve_rank": our_res.get(c, ""),
            "note": main_note(c, typ, off_reserve),
        })
    df = pd.DataFrame(rows)
    cols = ["predicted_code", "predicted_name", "official_code", "official_name",
            "status", "type", "official_reserve_rank", "our_reserve_rank", "note"]
    return df[cols]


def build_reserve_sheet(period: str, off: dict, off_reserve: dict[str, int]) -> pd.DataFrame:
    official = official_final(period, off)
    pred = our_output(period)
    our_res = our_reserve(period)

    all_codes = set(our_res) | set(off_reserve)
    rows = []
    for c in sorted(all_codes):
        in_our = c in our_res
        in_off = c in off_reserve
        status = "BOTH" if (in_our and in_off) else ("OUR ONLY" if in_our else "OFFICIAL ONLY")
        if status == "BOTH":
            note = ""
        elif status == "OUR ONLY":
            if c in official:
                note = "官方已将其调入指数（我方留在备选）→ 边界误差"
            else:
                note = "不在官方指数或备选名单内 → 疑似政策性排除"
        else:  # OFFICIAL ONLY
            if c in pred:
                note = "我方已将其调入指数，官方留在备选 → 边界误差"
            else:
                note = "我方漏选入备选 → 边界误差（排名抖动）"
        rows.append({
            "code": c,
            "name": NAMES.get(c, ""),
            "our_reserve_pos": list(our_res).index(c) + 1 if in_our else "",
            "our_global_rank": our_res.get(c, ""),
            "official_reserve_rank": off_reserve.get(c, ""),
            "status": status,
            "note": note,
        })
    df = pd.DataFrame(rows)
    cols = ["code", "name", "our_reserve_pos", "our_global_rank",
            "official_reserve_rank", "status", "note"]
    return df[cols]


def main() -> None:
    writer = pd.ExcelWriter(ROOT / "csi500" / "pred_vs_official.xlsx", engine="openpyxl")
    for period in PERIODS:
        off = load_official(period)
        off_reserve = off["reserve"]

        main_df = build_main_sheet(period, off, off_reserve)
        main_df.to_excel(writer, sheet_name=period, index=False)

        reserve_df = build_reserve_sheet(period, off, off_reserve)
        reserve_df.to_excel(writer, sheet_name=f"{period}_reserve", index=False)

        # summary to stdout
        fp_add = (main_df["type"] == "FP-add").sum()
        fn_add = (main_df["type"] == "FN-add").sum()
        fp_rem = (main_df["type"] == "FP-rem").sum()
        fn_rem = (main_df["type"] == "FN-rem").sum()
        res_both = (reserve_df["status"] == "BOTH").sum()
        res_our = (reserve_df["status"] == "OUR ONLY").sum()
        res_off = (reserve_df["status"] == "OFFICIAL ONLY").sum()
        print(f"[{period}] main: MATCH={(main_df['status']=='MATCH').sum()} "
              f"FP-add={fp_add} FN-add={fn_add} FP-rem={fp_rem} FN-rem={fn_rem}")
        print(f"[{period}] reserve: BOTH={res_both} OUR_ONLY={res_our} OFFICIAL_ONLY={res_off}")

    writer.close()
    print(f"written csi500/pred_vs_official.xlsx ({2 * len(PERIODS)} sheets)")


if __name__ == "__main__":
    main()
