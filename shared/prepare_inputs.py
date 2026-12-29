'''Join one period's historical summary inputs by security code, preserving
missing values. Python 3 + pandas.

Two single-period directory layouts are supported:

1. The 2026 period (phase 1): the directory contains market_base.csv /
   old_members.csv / instrument_reference.csv / st_status.csv /
   financial_profit.csv / suspension.csv, joined on code.

2. The six historical periods (2023—2025): the directory contains
   inputs_merged.csv (already merged on code) but lacks suspension.csv. The
   suspension fields are instead recomputed from data/daily/ISSUSPEND.csv over
   the observation window in 《六期日期与覆盖.csv》:

     currently_suspended            whether suspended on the observation day
                                    (the last day of the window)
     suspension_days_in_window      number of suspended trading days in the window
     max_consecutive_suspension_days max consecutive suspended trading days in the window
     latest_resume_after_over_25_days  the resume date after the most recent
                                       long halt of over 25 trading days; empty
                                       if still suspended (not yet resumed)

   The resume date is the first non-suspended trading day after a long halt
   segment ends; when a suspension segment crosses the window boundary, only the
   part visible inside the window is counted — record that convention in the
   recomputation notes.
'''
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]  # repo root (this file lives in shared/)
LONG_SUSPENSION_DAYS = 25


def read_table(path):
    table = pd.read_csv(path, dtype={"code": "string"})
    table["code"] = table["code"].str.strip().str.upper()
    if not table["code"].str.fullmatch(r"[0-9]{6}\.[A-Z]{2}", na=False).all():
        raise ValueError(f"{path.name} contains invalid security codes")
    table = table.set_index("code")
    if not table.index.is_unique:
        raise ValueError(f"{path.name} contains duplicate security codes")
    return table


def load_period_window(period):
    """Read the observation window (sample_start, sample_end) for a period from 《六期日期与覆盖.csv》."""
    meta = pd.read_csv(ROOT / "六期日期与覆盖.csv", dtype=str)
    row = meta.loc[meta["period"].str.strip() == period]
    if row.empty:
        raise ValueError(f"period {period} not found in 六期日期与覆盖.csv")
    r = row.iloc[0]
    return r["sample_start"], r["sample_end"]


def suspension_features(arr, dates):
    """Compute the four suspension fields for one security's in-window suspension
    series (bool, True = suspended).

    dates: datetime64 array, same order as arr. Returns (currently, days, max_cons, resume).
    """
    n = len(arr)
    if n == 0:
        return False, 0, 0, None
    days = int(arr.sum())
    currently = bool(arr[-1])
    max_cons = 0
    resume = None  # np.datetime64 or None
    i = 0
    while i < n:
        if arr[i]:
            j = i
            while j < n and arr[j]:
                j += 1
            run_len = j - i
            if run_len > max_cons:
                max_cons = run_len
            # A long halt segment that has already resumed (j < n means there are
            # trading days after the segment, i.e. it resumed)
            if run_len > LONG_SUSPENSION_DAYS and j < n:
                d = dates[j]
                if resume is None or d > resume:
                    resume = d
            i = j
        else:
            i += 1
    return currently, days, max_cons, resume


def compute_suspension(codes, window_start, window_end):
    """Compute the four suspension fields for each security from data/daily/ISSUSPEND.csv,
    returning a DataFrame indexed by code."""
    path = ROOT / "data" / "daily" / "ISSUSPEND.csv"
    header = pd.read_csv(path, nrows=0).columns.tolist()
    usecols = ["date"] + [c for c in codes if c in header]
    iss = pd.read_csv(path, usecols=usecols, dtype=str)
    iss["date"] = pd.to_datetime(iss["date"])
    mask = (iss["date"] >= pd.Timestamp(window_start)) & (
        iss["date"] <= pd.Timestamp(window_end)
    )
    iss = iss.loc[mask].reset_index(drop=True)
    dates = iss["date"].to_numpy()
    iss = iss.drop(columns="date").eq("True")  # "True" -> True, everything else (incl. missing) -> False

    rows = {}
    for code in iss.columns:
        rows[code] = suspension_features(iss[code].to_numpy(), dates)

    result = pd.DataFrame(
        {
            "currently_suspended": {c: v[0] for c, v in rows.items()},
            "suspension_days_in_window": {c: v[1] for c, v in rows.items()},
            "max_consecutive_suspension_days": {c: v[2] for c, v in rows.items()},
            "latest_resume_after_over_25_days": {
                c: (pd.Timestamp(v[3]).strftime("%Y-%m-%d") if v[3] is not None else None)
                for c, v in rows.items()
            },
        }
    )

    # Securities missing from the daily table get defaults: not suspended
    missing = [c for c in codes if c not in result.index]
    if missing:
        default = pd.DataFrame(
            {
                "currently_suspended": False,
                "suspension_days_in_window": 0,
                "max_consecutive_suspension_days": 0,
                "latest_resume_after_over_25_days": None,
            },
            index=missing,
        )
        result = pd.concat([result, default])

    return result.reindex(codes)


def build_from_tables(period_dir, output):
    """Phase-1 2026 period: join the six tables on code."""
    market = read_table(period_dir / "market_base.csv")
    old = read_table(period_dir / "old_members.csv")
    if len(old) != 300 or len(old.index.difference(market.index)):
        raise ValueError("old members should number 300 and all be findable in the market base table")
    market["is_old_member"] = market.index.isin(old.index)

    for name in ("instrument_reference", "st_status", "financial_profit", "suspension"):
        reference = read_table(period_dir / f"{name}.csv")
        if name == "st_status":
            reference = reference.rename(columns={"is_st_known": "is_st_rqdata_known"})
        market = market.join(reference, how="left")

    market.to_csv(output, encoding="utf-8-sig", mode="x")
    print(f"wrote {len(market)} records, 300 of which are marked as old members")


def build_from_merged(period_dir, output):
    """Historical six periods: read the merged inputs_merged.csv, recompute the
    four suspension fields, then write out."""
    period = period_dir.name
    df = pd.read_csv(period_dir / "inputs_merged.csv", dtype={"code": "string"})
    df["code"] = df["code"].str.strip().str.upper()
    if not df["code"].str.fullmatch(r"[0-9]{6}\.[A-Z]{2}", na=False).all():
        raise ValueError(f"{period_dir.name}/inputs_merged.csv contains invalid security codes")
    if df["code"].duplicated().any():
        raise ValueError(f"{period_dir.name}/inputs_merged.csv contains duplicate security codes")

    n_old = df["is_old_member"].astype(str).str.upper().eq("TRUE").sum()
    if n_old != 300:
        raise ValueError(f"{period} old members should number 300, got {n_old}")

    window_start, window_end = load_period_window(period)
    susp = compute_suspension(df["code"].tolist(), window_start, window_end)
    df = df.join(susp, on="code")

    df.to_csv(output, encoding="utf-8-sig", mode="x", index=False)
    print(
        f"wrote {len(df)} records ({period}, window {window_start} ~ {window_end}), "
        f"300 of which are marked as old members"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("period", type=Path, help="单期输入目录")
    parser.add_argument("output", type=Path, help="输出 CSV 路径")
    args = parser.parse_args()

    output = args.output
    output.parent.mkdir(parents=True, exist_ok=True)

    if (args.period / "inputs_merged.csv").exists():
        build_from_merged(args.period, output)
    else:
        build_from_tables(args.period, output)


if __name__ == "__main__":
    main()
