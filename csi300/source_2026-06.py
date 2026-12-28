"""June 2026 rebalancing: set the date parameters and call selection.run()."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from csi300 import selection

constituents, reserve, n_added, n_removed = selection.run(
    ROOT / "predictions/2026-06/inputs.csv",
    ROOT / "predictions/2026-06/output.csv",
    ROOT / "predictions/2026-06/reserve.csv",
    # §2.3.1 listing-date cutoffs; §6.7 long-suspension resume cutoff
    chinext_star_cutoff="2025-04-30",
    other_cutoff="2026-01-30",
    resume_threshold="2026-01-30",
    period="2026-06",
)

print("Saved final constituents to predictions/2026-06/output.csv")
print("added", n_added)
print("removed", n_removed)
print(constituents)
print("\nReserve list:")
print(reserve[selection.RESERVE_COLUMNS])
