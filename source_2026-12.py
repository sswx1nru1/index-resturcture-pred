"""December 2026 rebalancing: set the date parameters and call selection.run()."""
import selection

constituents, reserve, n_added, n_removed = selection.run(
    "2026-12_inputs.csv",
    "2026-12_output.csv",
    "2026-12_reserve.csv",
    # §2.3.1 listing-date cutoffs; §6.7 long-suspension resume cutoff
    chinext_star_cutoff="2025-10-31",
    other_cutoff="2026-07-31",
    resume_threshold="2026-07-30",
)

print("Saved final constituents to 2026-12_output.csv")
print("added", n_added)
print("removed", n_removed)
print(constituents)
print("\nReserve list:")
print(reserve[selection.RESERVE_COLUMNS]) 