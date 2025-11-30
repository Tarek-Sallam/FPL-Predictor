import pandas as pd
import unicodedata

PRICE_DIR = "./data/prices/prices_2024.csv"
PRED_DIR = "./data/predictions/predictions.csv"
PLAYER_DIR = "./data/dataset/players.csv"
OUTPUT_DIR = "./data/optim_features/features.csv"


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
    return [normalize_token(t) for t in name.split() if t]


def build_merge_keys(df):
    df["tokens"] = df["name"].apply(extract_tokens)

    # Multi-pass keys
    df["full"] = df["name"].apply(lambda x: x.lower().replace("-", "").replace(" ", ""))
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


price_df = pd.read_csv(PRICE_DIR)
pred_df = pd.read_csv(PRED_DIR)
players_df = pd.read_csv(PLAYER_DIR)

# Merge player names
pred_df = pred_df.merge(
    players_df[["player_id", "name"]],
    on="player_id",
    how="left",
)
pred_df = pred_df[pred_df["current_week"] == 1]
pred_df["name"] = pred_df["name"].apply(fix_unicode)
price_df["name"] = price_df["name"].apply(fix_unicode)

name_mappings = {
    "Carlos Henrique Casimiro": "Casemiro",
    "Jorge Luiz Frello Filho": "Jorginho",
    "Diogo Dalot Teixeira": "Diogo Dalot",
    "Diogo Teixeira da Silva": "Diogo Jota",
}

price_df["name"] = price_df["name"].replace(name_mappings)
pred_df = build_merge_keys(pred_df)
price_df = build_merge_keys(price_df)
merged = pred_df.copy()
merged["value"] = None
merged["position"] = None
merged["matched_by"] = None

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

remaining_price = price_df.copy()

for key1, key2 in merge_passes:
    missing = merged["value"].isna()
    if missing.sum() == 0:
        break

    price_map = remaining_price.drop_duplicates(subset=[key2]).set_index(key2)[
        ["value", "position"]
    ]
    matched_keys = merged.loc[missing, key1]
    matched_data = matched_keys.map(
        lambda k: (
            price_map.loc[k]
            if k in price_map.index
            else pd.Series({"value": None, "position": None})
        )
    )

    matched_values = matched_data.apply(lambda x: x["value"])
    matched_positions = matched_data.apply(lambda x: x["position"])
    matched_mask = matched_values.notna()

    merged.loc[missing[missing].index[matched_mask], "value"] = matched_values[
        matched_mask
    ]
    merged.loc[missing[missing].index[matched_mask], "position"] = matched_positions[
        matched_mask
    ]
    merged.loc[missing[missing].index[matched_mask], "matched_by"] = key1 + "_" + key2

    matched_keys_to_remove = merged.loc[missing[missing].index[matched_mask], key1]
    remaining_price = remaining_price[
        ~remaining_price[key2].isin(matched_keys_to_remove)
    ]

### All these players either come or leave after week 1 so we don't consider them
print("\n=== PRICE NAMES NOT USED (value>2) ===")
print(remaining_price[remaining_price["value"] > 5][["name", "value"]])

final_unmatched = merged[merged["value"].isna()]
final_unmatched = final_unmatched.drop_duplicates(subset="player_id")
print("\n=== UNMATCHED PREDICTED PLAYERS ===")
print(final_unmatched[["player_id", "name"]])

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
]

merged_clean = merged.drop(columns=cols_to_drop)
merged_clean = merged_clean[merged_clean["value"].notna()]
merged_clean["value"] = merged_clean["value"]

static_cols = ["player_id", "name", "position", "team_id", "value", "season"]
week_cols = ["fpl_points", "fpl_points_pred"]
merged_clean["week"] = merged_clean["target_week"]
merged_pivot = merged_clean.pivot_table(
    index=static_cols, columns="week", values=week_cols
)
merged_pivot.columns = [f"week_{week}_{val}" for val, week in merged_pivot.columns]
merged_pivot = merged_pivot.reset_index()
merged_pivot = merged_pivot.fillna(0)
merged_pivot.to_csv(OUTPUT_DIR, index=False)
