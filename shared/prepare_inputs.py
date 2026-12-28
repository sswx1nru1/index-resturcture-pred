'''按证券代码拼接单期历史汇总输入，保留缺失值。Python 3 + pandas。

支持两种单期目录：

1. 2026 期（第一阶段）：目录含 market_base.csv / old_members.csv /
   instrument_reference.csv / st_status.csv / financial_profit.csv /
   suspension.csv，按 code 拼接。

2. 历史六期（2023—2025）：目录含 inputs_merged.csv（已按 code 合并），
   但缺 suspension.csv。停牌三字段改用 data/daily/ISSUSPEND.csv 按
   《六期日期与覆盖.csv》中的观察窗口重算：

     currently_suspended            观察日（窗口末日）是否停牌
     suspension_days_in_window      窗口内停牌交易日数
     max_consecutive_suspension_days 窗口内最大连续停牌交易日数
     latest_resume_after_over_25_days 最近一次超过 25 个交易日长停后的
                                      复牌日期；仍在停牌（未复牌）则为空

   复牌日取长停段结束后的第一个非停牌交易日；停牌段跨越窗口边界时只按
   窗口内可见部分计算，请在复算说明中记录该口径。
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
        raise ValueError(f"{path.name} 含无效证券代码")
    table = table.set_index("code")
    if not table.index.is_unique:
        raise ValueError(f"{path.name} 含重复证券代码")
    return table


def load_period_window(period):
    """从《六期日期与覆盖.csv》读取指定期间的观察窗口 (sample_start, sample_end)。"""
    meta = pd.read_csv(ROOT / "六期日期与覆盖.csv", dtype=str)
    row = meta.loc[meta["period"].str.strip() == period]
    if row.empty:
        raise ValueError(f"六期日期与覆盖.csv 中未找到期间 {period}")
    r = row.iloc[0]
    return r["sample_start"], r["sample_end"]


def suspension_features(arr, dates):
    """对单只证券的窗口内停牌序列（bool，True=停牌）计算四个停牌字段。

    dates: datetime64 数组，与 arr 同序。返回 (currently, days, max_cons, resume)。
    """
    n = len(arr)
    if n == 0:
        return False, 0, 0, None
    days = int(arr.sum())
    currently = bool(arr[-1])
    max_cons = 0
    resume = None  # np.datetime64 或 None
    i = 0
    while i < n:
        if arr[i]:
            j = i
            while j < n and arr[j]:
                j += 1
            run_len = j - i
            if run_len > max_cons:
                max_cons = run_len
            # 已复牌的长停段（j < n 表示段后仍有交易日，即已复牌）
            if run_len > LONG_SUSPENSION_DAYS and j < n:
                d = dates[j]
                if resume is None or d > resume:
                    resume = d
            i = j
        else:
            i += 1
    return currently, days, max_cons, resume


def compute_suspension(codes, window_start, window_end):
    """用 data/daily/ISSUSPEND.csv 计算各证券的停牌四字段，返回以 code 为索引的 DataFrame。"""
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
    iss = iss.drop(columns="date").eq("True")  # "True" -> True，其余（含缺值）-> False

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

    # 日频表中缺失的证券给默认值：未停牌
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
    """第一阶段 2026 期：六张表按 code 拼接。"""
    market = read_table(period_dir / "market_base.csv")
    old = read_table(period_dir / "old_members.csv")
    if len(old) != 300 or len(old.index.difference(market.index)):
        raise ValueError("旧成分应为 300 只，且均可在市场基础表中找到")
    market["is_old_member"] = market.index.isin(old.index)

    for name in ("instrument_reference", "st_status", "financial_profit", "suspension"):
        reference = read_table(period_dir / f"{name}.csv")
        if name == "st_status":
            reference = reference.rename(columns={"is_st_known": "is_st_rqdata_known"})
        market = market.join(reference, how="left")

    market.to_csv(output, encoding="utf-8-sig", mode="x")
    print(f"已输出 {len(market)} 条记录，其中 300 条标记为旧成分")


def build_from_merged(period_dir, output):
    """历史六期：读取已合并的 inputs_merged.csv，补算停牌四字段后写出。"""
    period = period_dir.name
    df = pd.read_csv(period_dir / "inputs_merged.csv", dtype={"code": "string"})
    df["code"] = df["code"].str.strip().str.upper()
    if not df["code"].str.fullmatch(r"[0-9]{6}\.[A-Z]{2}", na=False).all():
        raise ValueError(f"{period_dir.name}/inputs_merged.csv 含无效证券代码")
    if df["code"].duplicated().any():
        raise ValueError(f"{period_dir.name}/inputs_merged.csv 含重复证券代码")

    n_old = df["is_old_member"].astype(str).str.upper().eq("TRUE").sum()
    if n_old != 300:
        raise ValueError(f"{period} 旧成分应为 300 只，实际 {n_old}")

    window_start, window_end = load_period_window(period)
    susp = compute_suspension(df["code"].tolist(), window_start, window_end)
    df = df.join(susp, on="code")

    df.to_csv(output, encoding="utf-8-sig", mode="x", index=False)
    print(
        f"已输出 {len(df)} 条记录（{period}，窗口 {window_start} ~ {window_end}），"
        f"其中 300 条标记为旧成分"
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
