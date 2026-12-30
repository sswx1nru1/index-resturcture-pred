# -*- coding: utf-8 -*-
"""
Assemble the raw prediction roster.

One row per (stock, target index, adjustment period) covering every stock that is
"involved" in a rebalance, i.e. present in at least one of:
  - the prior membership (old members)
  - the predicted after-roster (output)
  - the predicted reserve list (reserve)
  - the official adjustment file (调入 / 调出 / 备选)

Columns:
  period          adjustment period (e.g. 2023-06)
  index_code      target index code (e.g. 000300.SH)
  index_name      target index full name
  code            stock code with exchange suffix (e.g. 000002.SZ)
  symbol          stock name (Chinese)
  index_before    index membership(s) before the adjustment (or 样本外)
  pred_action     预测动作  ∈ {调入, 调出, 留任, 继续在样本外}
  actual_action   实际动作  ∈ {调入, 调出, 留任, 继续在样本外}

Output: predictions_roster.csv and predictions_roster.xlsx
"""
from __future__ import annotations

import sys
from collections import OrderedDict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

PERIODS_ALL = ["2023-06", "2023-12", "2024-06", "2024-12",
               "2025-06", "2025-12", "2026-06", "2026-12"]

# Target indices (the four we predict for).
INDICES = OrderedDict([
    ("000300.SH", {
        "name": "沪深300指数", "short": "沪深300",
        "periods": PERIODS_ALL,
        "output": "output.csv", "reserve": "reserve.csv",
        "old_file": "old_members.csv",
        "official_dir": "official",
    }),
    ("000905.SH", {
        "name": "中证500指数", "short": "中证500",
        "periods": PERIODS_ALL,
        "output": "csi500_output.csv", "reserve": "csi500_reserve.csv",
        # Prior membership for CSI 500 comes from the official snapshot
        # data/<p>/000905.SH_old_members.csv (2023-06..2025-12), NOT the legacy
        # backward-chained csi500_old_members.csv (which omits temporary
        # adjustments).  See load_csi500_before_map() for the 2026 chained fallback.
        "old_file": "000905.SH_old_members.csv",
        "official_dir": "official/csi500",
    }),
    ("000016.SH", {
        "name": "上证50指数", "short": "上证50",
        "periods": PERIODS_ALL[:6],  # no 2026 data
        "output": "sse50_output.csv", "reserve": "sse50_reserve.csv",
        "old_file": "000016.SH_old_members.csv",
        "official_dir": "official/sse50",
    }),
    ("000688.SH", {
        "name": "上证科创板50成份指数", "short": "科创50",
        "periods": PERIODS_ALL[:6],  # no 2026 data
        "output": "star50_output.csv", "reserve": "star50_reserve.csv",
        "old_file": "000688.SH_old_members.csv",
        "official_dir": "official/star50",
    }),
])

def norm(code) -> str:
    """Normalise any code form to 6 digits (strip exchange suffix, zero-fill)."""
    if code is None:
        return ""
    s = str(code).strip()
    if "." in s:
        s = s.split(".")[0]
    s = s.strip().upper().replace(" ", "")
    return s.zfill(6) if s.isdigit() else s


def suffix_for(code6: str) -> str:
    """Exchange suffix from the numeric prefix of a 6-digit A-share code."""
    if code6.startswith(("5", "6", "9")):
        return ".SH"
    if code6.startswith(("4", "8")):
        return ".BJ"
    return ".SZ"


def read_csv_opt(path: Path) -> pd.DataFrame:
    if path.exists():
        return pd.read_csv(path, dtype=str)
    return pd.DataFrame()


def build_master_maps() -> tuple[dict[str, str], dict[str, str]]:
    """Return (norm_code -> full_code_with_suffix, norm_code -> symbol)."""
    full = {}
    sym = {}
    for p in PERIODS_ALL:
        iref = ROOT / "data" / p / "instrument_reference.csv"
        if iref.exists():
            df = pd.read_csv(iref, dtype=str)
            for _, r in df.iterrows():
                c = norm(r.get("code"))
                if c:
                    full.setdefault(c, str(r.get("code", "")).strip())
                    sym.setdefault(c, str(r.get("symbol", "")).strip())
    return full, sym


def collect_symbols(df: pd.DataFrame, full: dict, sym: dict) -> None:
    """Merge code/symbol from a dataframe into the master maps."""
    if df.empty:
        return
    for _, r in df.iterrows():
        raw = r.get("code")
        c = norm(raw)
        if not c:
            continue
        # keep the richest code form (with suffix) if we see one
        raw_s = str(raw).strip()
        if "." in raw_s:
            full.setdefault(c, raw_s)
        s = r.get("symbol")
        if s is not None and str(s).strip() and c not in sym:
            sym[c] = str(s).strip()


def load_csi500_before_map() -> dict[str, set]:
    """Prior CSI 500 membership per period, mirroring csi500/source_historical.py.

    2023-06 .. 2025-12 use the official pre-rebalance snapshot
    data/<p>/000905.SH_old_members.csv.  The 2026 periods have no snapshot, so
    the prior is forward-chained from official data only:
    after(P) = before(P) − 调出(P) + 调入(P) using
    official/csi500/<P>_adjustment.csv.
    """
    result: dict[str, set] = {}
    chained: set = set()
    for p in PERIODS_ALL:
        seed = ROOT / "data" / p / "000905.SH_old_members.csv"
        if seed.exists():
            old = pd.read_csv(seed, dtype=str)
            chained = {norm(c) for c in old["code"].tolist()}
        result[p] = set(chained)
        # advance the official chain: after(P) = before(P) − 调出 + 调入
        adj = pd.read_csv(ROOT / "official" / "csi500" / f"{p}_adjustment.csv", dtype=str)
        removed = {norm(c) for c in adj.loc[adj["direction"] == "调出", "code"].tolist()}
        added = {norm(c) for c in adj.loc[adj["direction"] == "调入", "code"].tolist()}
        chained = (chained - removed) | added
    return result


def main() -> None:
    full, sym = build_master_maps()
    csi500_before_map = load_csi500_before_map()

    rows: list[dict] = []

    for idx_code, meta in INDICES.items():
        for p in meta["periods"]:
            data_dir = ROOT / "data" / p
            pred_dir = ROOT / "predictions" / p

            # ---- prior membership (before) for THIS target index ----
            if idx_code == "000905.SH":
                old_df = read_csv_opt(data_dir / "000905.SH_old_members.csv")
                before = csi500_before_map[p]
            else:
                old_df = read_csv_opt(data_dir / meta["old_file"])
                before = {norm(c) for c in old_df["code"].tolist()} if not old_df.empty else set()
            collect_symbols(old_df, full, sym)

            # ---- predicted after-roster + reserve ----
            out_df = read_csv_opt(pred_dir / meta["output"])
            res_df = read_csv_opt(pred_dir / meta["reserve"])
            pred_after = {norm(c) for c in out_df["code"].tolist()} if not out_df.empty else set()
            pred_reserve = {norm(c) for c in res_df["code"].tolist()} if not res_df.empty else set()
            collect_symbols(out_df, full, sym)
            collect_symbols(res_df, full, sym)

            # ---- official adjustment ----
            off_path = ROOT / meta["official_dir"] / f"{p}_adjustment.csv"
            off_df = read_csv_opt(off_path)
            actual_added, actual_removed, actual_reserve = set(), set(), set()
            if not off_df.empty:
                collect_symbols(off_df, full, sym)
                for _, r in off_df.iterrows():
                    d = str(r.get("direction", "")).strip()
                    c = norm(r.get("code"))
                    if d == "调入":
                        actual_added.add(c)
                    elif d == "调出":
                        actual_removed.add(c)
                    elif d == "备选":
                        actual_reserve.add(c)

            # ---- index-before membership across all tracked indices ----
            before_names = _before_membership(p, norm, data_dir,
                                              csi500_before_map.get(p))

            # ---- universe of involved stocks ----
            involved = (before | pred_after | pred_reserve
                        | actual_added | actual_removed | actual_reserve)

            for c in sorted(involved):
                if not c:
                    continue
                # predicted action
                if c in pred_after:
                    pred_action = "留任" if c in before else "调入"
                else:
                    pred_action = "调出" if c in before else "继续在样本外"
                # actual action
                if c in actual_added:
                    actual_action = "调入"
                elif c in actual_removed:
                    actual_action = "调出"
                else:
                    actual_action = "留任" if c in before else "继续在样本外"

                rows.append({
                    "period": p,
                    "index_code": idx_code,
                    "index_name": meta["name"],
                    "code": full.get(c, c + suffix_for(c)),
                    "symbol": sym.get(c, ""),
                    "index_before": "、".join(before_names.get(c, [])) or "样本外",
                    "pred_action": pred_action,
                    "actual_action": actual_action,
                })

    out = pd.DataFrame(rows)

    # order periods chronologically and indices in a fixed order
    order = {p: i for i, p in enumerate(PERIODS_ALL)}
    iorder = {c: i for i, c in enumerate(INDICES.keys())}
    out["_p"] = out["period"].map(order)
    out["_i"] = out["index_code"].map(iorder)
    out["_c"] = out["code"].map(norm)
    out = out.sort_values(["_p", "_i", "_c"]).drop(columns=["_p", "_i", "_c"])

    out.to_csv(ROOT / "predictions_roster.csv", index=False, encoding="utf-8-sig")
    out.to_excel(ROOT / "predictions_roster.xlsx", index=False)

    # ---- summary ----
    print(f"Total rows: {len(out)}")
    print("\nRows per index:")
    print(out.groupby("index_name").size().to_string())
    print("\nRows per period:")
    print(out.groupby("period").size().to_string())
    print("\nPredicted action distribution:")
    print(out.groupby("pred_action").size().to_string())
    print("\nActual action distribution:")
    print(out.groupby("actual_action").size().to_string())
    print("\nSaved: predictions_roster.csv / predictions_roster.xlsx")


def _before_membership(p: str, norm, data_dir: Path,
                       csi500_before: set | None = None) -> dict[str, list[str]]:
    """Map each 6-digit code to the list of index short-names it belonged to.

    `csi500_before` (if given) overrides the 中证500 membership read from disk so
    the 2026 periods (no official snapshot) still report the chained prior list.
    """
    tracked = {
        "000300.SH": ("沪深300", "old_members.csv"),
        "000905.SH": ("中证500", "000905.SH_old_members.csv"),
        "000016.SH": ("上证50", "000016.SH_old_members.csv"),
        "000688.SH": ("科创50", "000688.SH_old_members.csv"),
        "000010.SH": ("上证180", "000010.SH_old_members.csv"),
    }
    result: dict[str, list[str]] = {}
    order = ["沪深300", "中证500", "上证50", "科创50", "上证180"]
    for code_key, (short, fname) in tracked.items():
        if code_key == "000905.SH" and csi500_before is not None:
            for c in csi500_before:
                result.setdefault(c, []).append(short)
            continue
        f = data_dir / fname
        if not f.exists():
            continue
        df = pd.read_csv(f, dtype=str)
        for code in df["code"].tolist():
            c = norm(code)
            if c:
                result.setdefault(c, []).append(short)
    # keep a stable, readable order
    for c in result:
        result[c] = [x for x in order if x in result[c]]
    return result


if __name__ == "__main__":
    main()
