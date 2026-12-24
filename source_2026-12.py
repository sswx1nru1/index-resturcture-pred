import pandas as pd 


# clear for index universe first : if 688, 689, 300, 301, 302 cut at 2025-10-31 , else cut at 2026-07-31 unless the else avg_market_cap is top 30 

# 已由 prepare_inputs.py 按 code 拼好的单期汇总表
INPUT = "2026-12_inputs.csv"
OUTPUT = "2026-12_output.csv"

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

print("Cut by chinext/star:", cut_chinext_star.sum())
print("Cut by other:", cut_other.sum())
print("Cut delisted:", cut_delisted.sum())
print("Cut by ST:", cut_st.sum())
print("Cut by late report:", cut_late.sum())
print("Missing listed_date:", df["listed_date"].isna().sum())


# now we rank by avg daily trading value 
# make an existing_df for alr in 300 
# existing_Df = existingdf in top 60%
# remove lower 50% unless in existing_df

df = df.sort_values(by='avg_turnover', ascending=False).reset_index(drop=True)
cut50 = int(len(df) * 0.5)
cut60 = int(len(df) * 0.6)
df = df[(df.index < cut50) | (df['is_old_member'] & (df.index < cut60))]


df = df.sort_values(by='avg_market_cap', ascending=False).reset_index(drop=True)
rank = df.index + 1  

is_old = df['is_old_member']

# oops limit to 30 

eligible_new = (~is_old) & (rank <= 240) 
must_out = is_old & (rank > 360)      


swaps = min(int(eligible_new.sum()), int(must_out.sum()))

old_sorted = df[is_old].sort_values(by='avg_market_cap', ascending=False)
new_sorted = df[~is_old].sort_values(by='avg_market_cap', ascending=False)

keep_old = old_sorted.head(300 - swaps)  
add_new = new_sorted.head(swaps)   

df = pd.concat([keep_old, add_new]).sort_values(by='avg_market_cap', ascending=False).reset_index(drop=True)
df.to_csv(OUTPUT, index=False)
print("Saved final constituents to", OUTPUT)
print(df)

old_codes = original_old_codes
new_codes = set(df["code"])
added = new_codes - old_codes
removed = old_codes - new_codes
print("added", len(added))
print("removed", len(removed))