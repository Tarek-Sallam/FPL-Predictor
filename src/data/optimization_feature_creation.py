import glob
import os
import pandas as pd
import unicodedata

PRICE_GLOB = "./data/prices/prices_*.csv"
PRED_PATH = "./data/predictions/predictions.csv"
PLAYER_PATH = "./data/dataset/players.csv"
OUTPUT_PATH = "./data/optim_features/features.csv"

NAME_MAPPINGS = {
    "Carlos Henrique Casimiro": "Casemiro",
    "Jorge Luiz Frello Filho": "Jorginho",
    "Diogo Dalot Teixeira": "Diogo Dalot",
    "Diogo Teixeira da Silva": "Diogo Jota",
}


def fix_unicode(s):
    if pd.isna(s):
        return ""
    try:
        s = s.encode("latin1").decode("utf8")
    except Exception:
        pass
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    s = s.replace("'", "").replace('"', "")
    return s.strip()


def normalize_token(token):
    return token.lower().replace("-", "")


def extract_tokens(name):
    return [normalize_token(t) for t in str(name).split() if t]


def build_merge_keys(df, name_col="name"):
    df = df.copy()
    df["tokens"] = df[name_col].apply(extract_tokens)

    df["full"] = df[name_col].apply(
        lambda x: str(x).lower().replace("-", "").replace(" ", "")
    )
    df["first_last"] = df["tokens"].apply(
        lambda t: "".join(t[0] + t[-1]) if len(t) >= 2 else "".join(t)
    )
    df["second"] = df["tokens"].apply(
        lambda t: "".join(t[1]) if len(t) >= 2 else "".join(t)
    )
    df["first_second_last"] = df["tokens"].apply(
        lambda t: "".join(t[:2] + t[-1:]) if len(t) >= 3 else "".join(t)
    )
    df["first_second_last_alt"] = df["tokens"].apply(
        lambda t: "".join(t[0:2] + t[-1:]) if len(t) >= 3 else "".join(t)
    )
    df["last_two"] = df["tokens"].apply(
        lambda t: "".join(t[-2:]) if len(t) >= 2 else "".join(t)
    )
    df["first_two"] = df["tokens"].apply(
        lambda t: "".join(t[:2]) if len(t) >= 2 else "".join(t)
    )
    df["last"] = df["tokens"].apply(lambda t: t[-1] if t else "")
    df["first"] = df["tokens"].apply(lambda t: t[0] if t else "")
    return df


def extract_season_from_filename(path):
    filename = os.path.basename(path)
    parts = filename.replace(".", "_").split("_")
    for p in parts:
        if len(p) == 4 and p.isdigit():
            return int(p)
    return None


print("Loading predictions and player metadata...")
pred_df = pd.read_csv(PRED_PATH)
players_df = pd.read_csv(PLAYER_PATH)
pred_df = pred_df.merge(
    players_df[["player_id", "name"]],
    on="player_id",
    how="left",
)

pred_df["name"] = pred_df["name"].apply(fix_unicode)

print("Discovering price files with glob:", PRICE_GLOB)
price_files = sorted(glob.glob(PRICE_GLOB))
price_dfs = []
for path in price_files:
    print("Loading:", path)
    df = pd.read_csv(path)
    season = extract_season_from_filename(path)
    df["season"] = f"{season}-{season+1}"
    df["name"] = df["name"].apply(fix_unicode)
    df["name"] = df["name"].replace(NAME_MAPPINGS)
    price_dfs.append(df)

all_prices = pd.concat(price_dfs, ignore_index=True, sort=False)
print("Total price rows loaded:", len(all_prices))

print("Building merge keys for predictions and prices...")
pred_df = build_merge_keys(pred_df, name_col="name")
all_prices = build_merge_keys(all_prices, name_col="name")

merge_passes = [
    ("full", "full"),
    ("first_last", "first_last"),
    ("first_second_last", "first_second_last"),
    ("first_second_last_alt", "first_second_last_alt"),
    ("last_two", "last_two"),
    ("first_two", "first_two"),
    ("last", "last"),
    ("first", "first"),
    ("second", "second"),
    ("first", "last"),
    ("last", "first"),
]

merged = pred_df.copy().reset_index(drop=True)
merged["price"] = pd.NA
merged["position_price"] = pd.NA  # position from price file (if available)
merged["matched_by"] = pd.NA
remaining_price = all_prices.copy()

for key1, key2 in merge_passes:
    missing_mask = merged["price"].isna()
    missing_count = missing_mask.sum()
    print(f"Pass {key1} vs {key2} — remaining to match: {missing_count}")
    if missing_count == 0:
        break

    price_map_df = remaining_price.drop_duplicates(
        subset=[key2, "season", "game_week"]
    ).set_index([key2, "season", "game_week"])[["price", "position"]]

    idx_missing = merged.loc[missing_mask].index
    lookups = []
    for i in idx_missing:
        key_val = merged.at[i, key1]
        season = int(merged.at[i, "season"]) if "season" in merged.columns else None
        week = int(merged.at[i, "target_week"])
        lookups.append((key_val, season, week))

    fetched_prices = []
    fetched_positions = []
    fetched_matched = []
    for tup in lookups:
        try:
            res = price_map_df.loc[tup]
            if isinstance(res, pd.DataFrame):
                res = res.iloc[0]
            price_val = res["price"]
            pos_val = res.get("position", pd.NA)
            fetched_prices.append(price_val)
            fetched_positions.append(pos_val)
            fetched_matched.append(True)
        except KeyError:
            fetched_prices.append(pd.NA)
            fetched_positions.append(pd.NA)
            fetched_matched.append(False)

    for k_idx, df_idx in enumerate(idx_missing):
        if fetched_matched[k_idx]:
            merged.at[df_idx, "price"] = fetched_prices[k_idx]
            merged.at[df_idx, "position_price"] = fetched_positions[k_idx]
            merged.at[df_idx, "matched_by"] = f"{key1}_{key2}"
    matched_rows = merged.loc[
        merged["matched_by"].notna() & merged["matched_by"].str.startswith(key1 + "_"),
        :,
    ]
    if not matched_rows.empty:
        matched_keys_to_remove = matched_rows[key1].dropna().unique().tolist()
        to_remove_mask = remaining_price.apply(
            lambda r: (r[key2] in matched_keys_to_remove)
            and (r["season"] in matched_rows["season"].unique())
            and (r["game_week"] in matched_rows["target_week"].unique()),
            axis=1,
        )
        remaining_price = remaining_price[~to_remove_mask]


print("\n=== PRICE NAMES NOT USED (price > 5) ===")
try:
    print(
        remaining_price[remaining_price["price"] > 5][["name", "price"]]
        .drop_duplicates()
        .to_string(index=False)
    )
except Exception:
    print("No high-price leftovers or 'price' column missing.")

final_unmatched = merged[merged["price"].isna()].drop_duplicates(subset="player_id")
print("\n=== UNMATCHED PREDICTED PLAYERS ===")
if "player_id" in final_unmatched.columns:
    print(final_unmatched[["player_id", "name"]].to_string(index=False))
else:
    print(final_unmatched[["name"]].to_string(index=False))

cols_to_drop = [
    "tokens",
    "full",
    "first_last",
    "second",
    "first_second_last",
    "first_second_last_alt",
    "last_two",
    "first_two",
    "last",
    "first",
    "matched_by",
    "position_price",
]
for c in cols_to_drop:
    if c in merged.columns:
        merged = merged.drop(columns=[c])

merged_clean = merged[merged["price"].notna()].copy()

static_cols = [
    "player_id",
    "name",
    "position",
    "team_id",
    "season",
    "current_week" if "current_week" in merged_clean.columns else "target_week",
]

static_cols = [c for c in static_cols if c in merged_clean.columns]

value_columns = []
for expected in ["fpl_points", "fpl_points_pred"]:
    if expected in merged_clean.columns:
        value_columns.append(expected)
    else:
        merged_clean[expected] = 0
        value_columns.append(expected)

merged_clean["price"] = merged_clean["price"].astype(float)
value_columns.append("price")

merged_clean["week"] = merged_clean["target_week"].astype(int)

print("Pivoting merged table into wide format...")
merged_pivot = merged_clean.pivot_table(
    index=static_cols,
    columns="week",
    values=value_columns,
    aggfunc="first",
    fill_value=0,
)

if isinstance(merged_pivot.columns, pd.MultiIndex):
    merged_pivot.columns = [
        f"week_{week}_{metric}" for metric, week in merged_pivot.columns
    ]
else:
    merged_pivot.columns = [f"week_{col}" for col in merged_pivot.columns]

merged_pivot = merged_pivot.reset_index()
merged_pivot = merged_pivot.fillna(0)

os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
merged_pivot.to_csv(OUTPUT_PATH, index=False)
print("Saved pivoted features to:", OUTPUT_PATH)
