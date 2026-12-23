'''按证券代码拼接单期历史汇总输入，保留缺失值。Python 3 + pandas。'''
import argparse
from pathlib import Path

import pandas as pd


def read_table(path):
    table = pd.read_csv(path, dtype={"code": "string"})
    table["code"] = table["code"].str.strip().str.upper()
    if not table["code"].str.fullmatch(r"[0-9]{6}\.[A-Z]{2}", na=False).all():
        raise ValueError(f"{path.name} 含无效证券代码")
    table = table.set_index("code")
    if not table.index.is_unique:
        raise ValueError(f"{path.name} 含重复证券代码")
    return table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("period", type=Path, help="单期输入目录")
    parser.add_argument("output", type=Path, help="输出 CSV 路径")
    args = parser.parse_args()
    market = read_table(args.period / "market_base.csv")
    old = read_table(args.period / "old_members.csv")
    if len(old) != 300 or len(old.index.difference(market.index)):
        raise ValueError("旧成分应为 300 只，且均可在市场基础表中找到")
    market["is_old_member"] = market.index.isin(old.index)

    for name in ("instrument_reference", "st_status", "financial_profit", "suspension"):
        reference = read_table(args.period / f"{name}.csv")
        if name == "st_status":
            reference = reference.rename(columns={"is_st_known": "is_st_rqdata_known"})
        market = market.join(reference, how="left")

    market.to_csv(args.output, encoding="utf-8-sig", mode="x")
    print(f"已输出 {len(market)} 条记录，其中 300 条标记为旧成分")


if __name__ == "__main__":
    main()
