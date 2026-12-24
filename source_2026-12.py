import pandas as pd 


# Universe cut: STAR/ChiNext (688/689/300/301/302) must be listed on/before 2025-10-31,
# other boards on/before 2026-07-31, unless their avg_market_cap is in the top 30.

# Single-period summary table joined by code via prepare_inputs.py
INPUT = "2026-12_inputs.csv"
OUTPUT = "2026-12_output.csv"
BUFFER_NEW = 240   # candidate new samples ranked <= this enter first (methodology 6.5)
BUFFER_OLD = 360   # old samples ranked > this join the removal list (methodology 6.5)
SUSP_RESUME_THRESHOLD = "2026-07-30"  # long-suspension stocks may enter only if resumed on/before this (methodology 6.7)
MAX_SWAPS = 30     # methodology 6.3: replacement ratio generally <= 10% of 300

chinext_star_pref = ("688", "689", "300", "301", "302") 
other_pref = ("600", "601", "603", "605", "000", "001", "002", "003")

df = pd.read_csv(INPUT, dtype={"code": "string"})
df['listed_date'] = pd.to_datetime(df['listed_date'], format='%Y-%m-%d')
original_old_codes = set(df.loc[df['is_old_member'], 'code'])

codes = df['code'].astype(str)
is_chinext_star = codes.str.startswith(chinext_star_pref)
is_other = codes.str.startswith(other_pref)

rank_others = df.loc[is_other].sort_values(by='avg_market_cap', ascending=False).head(30)
in_rank_others = df.index.isin(rank_others.index)

cut_chinext_star = is_chinext_star & (df['listed_date'] > pd.to_datetime('2025-10-31'))
cut_other = is_other & (df['listed_date'] > pd.to_datetime('2026-07-31')) & (~in_rank_others)
cut_delisted = df['is_exited'].astype(str).str.upper().eq('TRUE')
cut_st = df['is_st'].astype(str).str.upper().eq('TRUE') | df['is_st_rqdata'].astype(str).str.upper().eq('TRUE')
cut_late = df['profit_available'].astype(str).str.upper().eq('FALSE')

universe_cut = cut_chinext_star | cut_other | cut_delisted | cut_st | cut_late

df = df[~universe_cut]

# Methodology 6.7: long-suspension securities
susp_now = df['currently_suspended'].astype(str).str.upper().eq('TRUE')
resume_after_long = pd.to_datetime(df['latest_resume_after_over_25_days'], errors='coerce')
recent_resume = resume_after_long > pd.to_datetime(SUSP_RESUME_THRESHOLD)
# New candidates: suspended now, or resumed < 3 months ago after a >25-day halt -> cannot enter
df['exclude_new_susp'] = (~df['is_old_member']) & (susp_now | recent_resume)
# Old samples: suspended >25 trading days and still not resumed at cutoff -> priority removal if in the removal list
long_susp_ongoing = susp_now & (df['max_consecutive_suspension_days'].fillna(0) > 25) & resume_after_long.isna()
df['priority_remove'] = df['is_old_member'] & long_susp_ongoing

print("Cut by chinext/star:", cut_chinext_star.sum())
print("Cut by other:", cut_other.sum())
print("Cut delisted:", cut_delisted.sum())
print("Cut by ST:", cut_st.sum())
print("Cut by late report:", cut_late.sum())
print("New candidates excluded by suspension:", int(df['exclude_new_susp'].sum()))
print("Old members priority-removal (6.7):", int(df['priority_remove'].sum()))
print("Missing listed_date:", df["listed_date"].isna().sum())


# Liquidity filter: rank by avg daily trading value, drop bottom 50%,
# but keep old members as long as they're in the top 60%.

df = df.sort_values(by='avg_turnover', ascending=False).reset_index(drop=True)
cut50 = int(len(df) * 0.5)
cut60 = int(len(df) * 0.6)
df = df[(df.index < cut50) | (df['is_old_member'] & (df.index < cut60))]


df = df.sort_values(by='avg_market_cap', ascending=False).reset_index(drop=True)
rank = df.index + 1  

is_old = df['is_old_member']

eligible_new = (~is_old) & (rank <= BUFFER_NEW) & (~df['exclude_new_susp'])
must_out = is_old & (rank > BUFFER_OLD)      


swaps = min(int(eligible_new.sum()), int(must_out.sum()), MAX_SWAPS)

old_sorted = df[is_old].copy()
# 6.7 priority removal: old samples in the removal list that are long-suspended go first
prio = old_sorted['priority_remove'] & (rank[old_sorted.index] > BUFFER_OLD)
old_sorted = (old_sorted
              .assign(_prio=prio)
              .sort_values(by=['_prio', 'avg_market_cap'], ascending=[True, False])
              .drop(columns='_prio'))
new_sorted = df[~is_old].sort_values(by='avg_market_cap', ascending=False)

keep_old = old_sorted.head(300 - swaps)  
add_new = new_sorted.head(swaps)   

df = pd.concat([keep_old, add_new]).sort_values(by='avg_market_cap', ascending=False).reset_index(drop=True)
df = df.drop(columns=['exclude_new_susp', 'priority_remove'], errors='ignore')
df.to_csv(OUTPUT, index=False)
print("Saved final constituents to", OUTPUT)
print(df)

old_codes = original_old_codes
new_codes = set(df["code"])
added = new_codes - old_codes
removed = old_codes - new_codes
print("added", len(added))
print("removed", len(removed))