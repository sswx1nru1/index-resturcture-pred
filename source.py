import pandas as pd 


# clear for index universe first : if 688, 689, 300, 301, 302 cut at 2025-10-31 , else cut at 2026-07-31 unless the else avg_market_cap is top 30 

PERIOD = "data/2026-12"

chinext_star_pref = ("688", "689", "300", "301", "302") 
other_pref = ("600", "601", "603", "605", "000", "001", "002", "003")

df = pd.read_csv(f'{PERIOD}/market_base.csv')
list_date = pd.read_csv(f'{PERIOD}/instrument_reference.csv', usecols=['listed_date','de_listed_date', 'code'])
df = pd.merge(df, list_date, how='left', on='code')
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


# 
# 
# 
# 
# 
# 
# 

