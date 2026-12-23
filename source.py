import pandas as pd 


# clear for index universe first : if 688, 689, 300, 301, 302 cut at 2025-10-31 , else cut at 2026-07-31 unless the else avg_market_cap is top 30 

# 已由 prepare_inputs.py 按 code 拼好的单期汇总表
INPUT = "2026-12_inputs.csv"

chinext_star_pref = ("688", "689", "300", "301", "302") 
other_pref = ("600", "601", "603", "605", "000", "001", "002", "003")

df = pd.read_csv(INPUT, dtype={"code": "string"})
df['listed_date'] = pd.to_datetime(df['listed_date'], format='%Y-%m-%d')

codes = df['code'].astype(str)
is_chinext_star = codes.str.startswith(chinext_star_pref)
is_other = codes.str.startswith(other_pref)

rank_others = df.loc[is_other].sort_values(by='avg_market_cap', ascending=False).head(30)
in_rank_others = df.index.isin(rank_others.index)

cut_chinext_star = is_chinext_star & (df['listed_date'] > pd.to_datetime('2025-10-31'))
cut_other = is_other & (df['listed_date'] > pd.to_datetime('2026-07-31')) & (~in_rank_others)
cut_delisted = df['is_exited'].astype(str).str.upper().eq('TRUE')

universe_cut = cut_chinext_star | cut_other | cut_delisted

df = df[~universe_cut]

print("Cut by chinext/star:", cut_chinext_star.sum())
print("Cut by other:", cut_other.sum())
print("Cut delisted:", cut_delisted.sum())
print("Missing listed_date:", df["listed_date"].isna().sum())


# now we rank by avg daily trading value 
# make an existing_df for alr in 300 
# existing_Df = existingdf in top 60%
# remove lower 50% unless in existing_df

df = df.sort_values(by='avg_turnover', ascending=False).reset_index(drop=True)
existing_df = df['is_old_member'] & (df.index >= int(len(df) * 0.6))
df = df[existing_df | (df.index < int(len(df) * 0.5))]
df = df[(df.index < int(len(df) * 0.5)) | (df['is_old_member'] & (df.index < int(len(df) * 0.6)))]

# 
# 
# 
# 
# 
# 

