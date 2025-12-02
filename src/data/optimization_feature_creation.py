import glob
import os
import pandas as pd
import unicodedata

PRICE_GLOB = "./data/prices/prices_*.csv"
PRED_PATH = "./data/predictions/predictions.csv"
PLAYER_PATH = "./data/dataset/players.csv"
OUTPUT_PATH = "./data/optim_features/features.csv"

DO_NOT_INCLUDE_IDS = [1621]
NAME_MAPPINGS = {
    "Carlos Henrique Casimiro": "Casemiro",
    "Jorge Luiz Frello Filho": "Jorginho",
    "Diogo Dalot Teixeira": "Diogo Dalot",
    "Diogo Teixeira da Silva": "Diogo Jota",
    "Bernardo Mota Veiga de Carvalho e Silva": "Bernardo Silva",
    "Richarlison de Andrade": "Richarlison",
    "Maximillian Aarons": "Max Aarons",
    "Pierre-Emile Hjbjerg": "Pierre Hjbjerg",
    "Ederson Santana de Moraes": "Ederson",
    "Ezri Konsa Ngoyo": "Ezri Konsa",
    "Daniel Drinkwater": "Danny Drinkwater",
    "Joseph Willock": "Joe Willock",
    "Heurelho da Silva Gomes": "Heurelho Gomes",
    "Pedro Lomba Neto": "Pedro Neto",
    "Gylfi Sigurdsson": "Gylfi Sigursson",
    "Joao Filipe Iria Santos Moutinho": "Joao Moutinho",
    "Joao Pedro Cavaco Cancelo": "Joao Cancelo",
    "Oriol Romeu Vidal": "Oriol Romeu",
    "David Luiz Moreira Marinho": "David Luiz",
    "Ruben Goncalo Silva Nascimento Vinagre": "Ruben Vinagre",
    "Bernardo Fernandes da Silva Junior": "Bernardo",
    "Joseph Gomez": "Joe Gomez",
    "Ruben Diogo da Silva Neves": "Ruben Neves",
    "Joelinton Cassio Apolinario de Lira": "Joelinton",
    "Alisson Ramses Becker": "Alisson",
    "Bamidele Alli": "Dele Alli",
    "Emiliano Buendia Stati": "Emi Beundia",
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


pred_df = pd.read_csv(PRED_PATH)
players_df = pd.read_csv(PLAYER_PATH)
pred_df = pred_df.merge(players_df[["player_id", "name"]], on="player_id", how="left")
pred_df["name"] = pred_df["name"].apply(fix_unicode)
pred_df = pred_df[~pred_df["player_id"].isin(DO_NOT_INCLUDE_IDS)].reset_index(drop=True)
price_files = sorted(glob.glob(PRICE_GLOB))
price_dfs = []
for path in price_files:
    df = pd.read_csv(path)
    season = extract_season_from_filename(path)
    df["season"] = f"{season}-{season+1}"
    df["name"] = df["name"].apply(fix_unicode).replace(NAME_MAPPINGS)
    df["position"] = df["position"] if "position" in df.columns else pd.NA
    df = df.rename({"value": "price"}, axis=1)
    price_dfs.append(df)

all_prices = pd.concat(price_dfs, ignore_index=True, sort=False)

pred_df = build_merge_keys(pred_df, "name")
all_prices = build_merge_keys(all_prices, "name")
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

merged = pred_df.copy()
merged["price"] = pd.NA
merged["matched_by"] = pd.NA
remaining_price = all_prices.copy()

for key1, key2 in merge_passes:
    missing_mask = merged["price"].isna()
    if not missing_mask.any():
        break

    price_map = (
        remaining_price[[key2, "season", "gameweek", "price", "position"]]
        .drop_duplicates()
        .rename(
            columns={
                key2: key1,
                "gameweek": "current_week",
                "price": "price_p",
                "position": "position_p",
            }
        )
    )

    merged_missing = (
        merged.loc[missing_mask]
        .copy()
        .reset_index()
        .merge(price_map, on=[key1, "season", "current_week"], how="left")
    )

    merged_missing = merged_missing[merged_missing["price_p"].notna()]

    if merged_missing.empty:
        continue

    merged_missing = merged_missing.drop_duplicates(subset="index", keep="first")

    original_idx = merged_missing["index"]

    merged.loc[original_idx, "price"] = merged_missing["price_p"].values
    merged.loc[original_idx, "position"] = (
        merged_missing["position_p"].fillna(merged.loc[original_idx, "position"]).values
    )
    merged.loc[original_idx, "matched_by"] = f"{key1}_{key2}"

    matched_triplets = merged_missing[[key1, "season", "current_week"]].copy()
    matched_triplets = matched_triplets.rename(
        columns={key1: key2, "current_week": "gameweek"}
    ).drop_duplicates()

    remaining_price = remaining_price.merge(
        matched_triplets, on=[key2, "season", "gameweek"], how="left", indicator=True
    )
    remaining_price = remaining_price[remaining_price["_merge"] == "left_only"].drop(
        columns="_merge"
    )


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
merged_clean = merged.drop(columns=[c for c in cols_to_drop])
merged_clean = merged_clean[merged_clean["price"].notna()].copy()
merged_clean = merged_clean.rename({"current_week": "week"}, axis=1)

correct_team = (
    merged_clean[merged_clean["target_week"] == merged_clean["week"]]
    .loc[:, ["player_id", "season", "week", "team_id"]]
    .rename(columns={"team_id": "team_id_correct"})
)

merged_clean = merged_clean.merge(
    correct_team, on=["player_id", "season", "week"], how="left"
)

merged_clean["team_id"] = merged_clean["team_id_correct"]
merged_clean = merged_clean[~merged_clean["team_id_correct"].isna()]
merged_clean = merged_clean.drop(columns=["team_id_correct"])
merged_clean["team_id"] = merged_clean["team_id"].astype(int)

static_cols = ["player_id", "season", "week", "team_id", "price", "position", "name"]
value_cols = ["fpl_points", "fpl_points_pred"]
pivot = merged_clean.pivot_table(
    index=static_cols,
    columns="target_week",
    values=value_cols,
    fill_value=0,
)

pivot.columns = [f"week_{tw}_{metric}" for metric, tw in pivot.columns]

pivot = pivot.reset_index().drop_duplicates(subset=["season", "week", "player_id"])
pivot.to_csv(OUTPUT_PATH, index=False)
