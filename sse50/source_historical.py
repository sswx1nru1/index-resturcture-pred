"""SSE 50 periodic rebalancing runner — 6 periods (2023-06 .. 2025-12).

Inputs:  data/<period>/000016.SH_inputs.csv  (whole-market table, is_old_member
         already marks SSE 50's prior members).
Sample:  data/<period>/000010.SH_old_members.csv — the SSE 180 PRIOR membership,
         used as the §3.1 sample-space proxy.

The package does not ship the current SSE 180 constituents at each rebalance nor
the SSE 180 methodology, so SSE 180's own rebalance turnover is not modelled
here. If an SSE 180 selection is added later, feed its per-period output here
instead of the old-members file.
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sse50 import selection

PERIODS = ["2023-06", "2023-12", "2024-06", "2024-12", "2025-06", "2025-12"]

for period in PERIODS:
    sse180 = pd.read_csv(
        ROOT / f"data/{period}/000010.SH_old_members.csv", dtype={"code": "string"}
    )
    constituents, reserve, n_added, n_removed = selection.run(
        ROOT / f"data/{period}/000016.SH_inputs.csv",
        ROOT / f"predictions/{period}/sse50_output.csv",
        ROOT / f"predictions/{period}/sse50_reserve.csv",
        sse180_codes=sse180["code"].tolist(),
        period=period,
    )
    print(
        f"{period}: {len(constituents)} members, reserve {len(reserve)} | "
        f"added {n_added}, removed {n_removed}"
    )
