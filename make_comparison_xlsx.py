"""Build pred_vs_official.xlsx — aligned predicted vs official comparison.

Two sheets per period:
  1. "<period>"          — final-300 alignment, with reserve flags on the
                            mismatch rows (policy vs boundary diagnosis).
  2. "<period>_reserve"  — our 15-name reserve list vs the official 备选 list.

The official announcement CSV only carries the *changes* (调出/调入/备选), so the
official final-300 is reconstructed as: old_members - removed + added.

Key diagnostic (see the user's question):
  * an addition-FP that appears on the official waitlist (备选) is a BOUNDARY
    error (policy OK, we just ranked it slightly too high);
  * an addition-FP that is absent from the official waitlist is a POLICY
    exclusion (it would not even be allowed onto the waitlist).
"""
from __future__ import annotations

import pandas as pd


def norm(code: str) -> str:
    return str(code).split(".")[0].strip().zfill(6)


# --- shared name map (instrument_reference, consistent across periods) ---
NAMES: dict[str, str] = {}
for period in ("2026-06", "2026-12"):
    ref = pd.read_csv(f"data/{period}/instrument_reference.csv", dtype={"code": "string"})
    for _, r in ref.iterrows():
        NAMES[norm(r["code"])] = r["symbol"]


def load_official(period: str) -> dict:
    """Return removed set, added set, and {code: reserve_pos(1..15)}."""
    adj = pd.read_csv(f"official/{period}_adjustment.csv", dtype={"code": "string"})
    removed = {norm(c) for c in adj.loc[adj["direction"] == "调出", "code"]}
    added = {norm(c) for c in adj.loc[adj["direction"] == "调入", "code"]}
    reserve = {
        norm(r["code"]): int(r["rank"])
        for _, r in adj.loc[adj["direction"] == "备选"].iterrows()
    }
    return {"removed": removed, "added": added, "reserve": reserve}


def official_final(period: str, off: dict) -> set[str]:
    old = pd.read_csv(f"data/{period}/old_members.csv", dtype={"code": "string"})
    olds = {norm(c) for c in old["code"]}
    return (olds - off["removed"]) | off["added"]


def our_output(period: str) -> set[str]:
    out = pd.read_csv(f"{period}_output.csv", dtype={"code": "string"})
    return {norm(c) for c in out["code"]}


def our_reserve(period: str) -> dict[str, int]:
    """Return {code: global_market_cap_rank} for our 15-name reserve list."""
    res = pd.read_csv(f"{period}_reserve.csv", dtype={"code": "string"})
    out = {}
    for i, r in res.iterrows():
        out[norm(r["code"])] = int(r["rank"])  # global rank, not position
    return out


def classify(code: str, in_old: set[str], in_pred: set[str], in_off: set[str]) -> str:
    pred = code in in_pred
    off = code in in_off
    if pred and off:
        return "MATCH"
    if pred and not off:
        return "FN-rem (we kept, official removed)" if code in in_old else "FP-add (we added, official didn't)"
    # off and not pred
    return "FP-rem (we removed, official kept)" if code in in_old else "FN-add (we missed, official added)"


def main_note(code: str, typ: str, off_reserve: dict[str, int]) -> str:
    if typ == "MATCH":
        return ""
    if typ.startswith("FP-add"):
        r = off_reserve.get(code)
        if r is not None:
            return f"on official waitlist (pos {r}) -> boundary, not policy"
        return "NOT on official waitlist -> policy exclusion likely"
    if typ.startswith("FN-add"):
        return "official added, we missed -> boundary (rank jitter)"
    if typ.startswith("FP-rem"):
        return "we removed, official kept -> data gap (e.g. report not filed)"
    # FN-rem
    return "we kept, official removed -> boundary (at the 30-change cap)"


def build_main_sheet(period: str, off: dict, off_reserve: dict[str, int]) -> pd.DataFrame:
    old = pd.read_csv(f"data/{period}/old_members.csv", dtype={"code": "string"})
    olds = {norm(c) for c in old["code"]}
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
                note = "official promoted it to the index (we kept in reserve) -> boundary"
            else:
                note = "not in official index or waitlist -> policy exclusion likely"
        else:  # OFFICIAL ONLY
            if c in pred:
                note = "we promoted it to the index, official kept in reserve -> boundary"
            else:
                note = "we missed it from reserve -> boundary (rank jitter)"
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
    writer = pd.ExcelWriter("pred_vs_official.xlsx", engine="openpyxl")
    for period in ("2026-06", "2026-12"):
        off = load_official(period)
        off_reserve = off["reserve"]

        main_df = build_main_sheet(period, off, off_reserve)
        main_df.to_excel(writer, sheet_name=period, index=False)

        reserve_df = build_reserve_sheet(period, off, off_reserve)
        reserve_df.to_excel(writer, sheet_name=f"{period}_reserve", index=False)

        # summary to stdout
        fp_add = (main_df["type"] == "FP-add (we added, official didn't)").sum()
        fn_add = (main_df["type"] == "FN-add (we missed, official added)").sum()
        fp_rem = (main_df["type"] == "FP-rem (we removed, official kept)").sum()
        fn_rem = (main_df["type"] == "FN-rem (we kept, official removed)").sum()
        res_both = (reserve_df["status"] == "BOTH").sum()
        res_our = (reserve_df["status"] == "OUR ONLY").sum()
        res_off = (reserve_df["status"] == "OFFICIAL ONLY").sum()
        print(f"[{period}] main: MATCH={(main_df['status']=='MATCH').sum()} "
              f"FP-add={fp_add} FN-add={fn_add} FP-rem={fp_rem} FN-rem={fn_rem}")
        print(f"[{period}] reserve: BOTH={res_both} OUR_ONLY={res_our} OFFICIAL_ONLY={res_off}")

    writer.close()
    print("written pred_vs_official.xlsx (4 sheets)")


if __name__ == "__main__":
    main()
