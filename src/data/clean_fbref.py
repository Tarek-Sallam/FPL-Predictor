import os, pandas as pd
from datetime import datetime
from glob import glob

ROOT = "./data/raw"
OUT = "./data/clean"

os.makedirs(OUT, exist_ok=True)


league_map, next_league_id = {}, 1
team_map, next_team_id = {}, 1
player_map, next_player_id = {}, 1

leagues = []
teams = []
players = []

# load league information
info_files = glob(f"{ROOT}/leagues/league_info/*.csv")
for f in info_files:
    hash = f.split("_")[0]
    if hash not in league_map:
        df = pd.read_csv(f)
        for _, r in df.iterrows():
            league_map[hash] = next_league_id
            leagues.append([next_league_id, r["name"], r["country"], r["level"]])
            next_league_id += 1
    else:
        print(f"Already loaded league: {f}")

pd.DataFrame(
    leagues, columns=["league_id", "name", "country", "level"]
).drop_duplicates("league_id").to_csv(f"{OUT}/leagues.csv", index=False)
print(f"Exported league information to: {OUT}/leagues.csv")

# load team information
league_stat_files = glob(f"{ROOT}/leagues/league_stats/*.csv")
for f in league_stat_files:
    hash = f.split("_")[0]
    year = f.split("_")[1]
    league_id = league_map(hash)
    df = pd.read_csv(f)
    for _, r in df.iterrows():
        team_name = r["team"]
        team_hash = r["team_href"].split("/")[5]
        if team_hash not in team_map:
            team_map[hash] = next_team_id
            teams.append([next_team_id, team_name])
            next_team_id += 1

pd.DataFrame(teams, columns=["team_id", "name"]).drop_duplicates("team_id").to_csv(
    f"{OUT}/teams.csv", index=False
)
print(f"Exported team information to: {OUT}/teams.csv")


# load player information
info_files = glob(f"{ROOT}/players/player_info/*.csv")
for f in info_files:
    hash = f.split("_")[0]
    if hash not in player_map:
        df = pd.read_csv(f)
        for _, r in df.iterrows():
            player_map[hash] = (
                next_player_id  # name,position,footed,height_cm,weight_kg,dob,birth_place,national_team
            )
            if "footed" not in r:
                r["footed"] = ""
            if "weight_kg" not in r:
                r["weight_kg"] = 0

            date_obj = datetime.strptime(r["dob"], "%B %d, %Y")
            day = date_obj.day
            month = date_obj.month
            year = date_obj.year

            position_str = r["position"]
            if "(" in position_str:
                main_part, detail_part = position_str.split("(", 1)
            else:
                main_part = position_str
                detail_part = ""

            main_positions = [p.strip().upper() for p in main_part.split("-")]
            if detail_part:
                if "right" in detail_part or "left" in detail_part:
                    detail_pos, detail_side = detail_part.split(",", 1)
                    detail_side.strip()
                    detail_side = detail_side[0].upper()
                else:
                    detail_pos = detail_part
                    detail_side = ""

                details = [
                    detail_side + d.strip().upper() for d in detail_pos.split("-")
                ]
            else:
                details = []

            players.append(
                [
                    next_player_id,
                    r["name"],
                    main_positions,
                    details,
                    r["footed"],
                    r["height_cm"],
                    r["weight_kg"],
                    day,
                    month,
                    year,
                ]
            )
            next_league_id += 1
    else:
        print(f"Already loaded player: {f}")

pd.DataFrame(
    players,
    columns=[
        "player_id",
        "name",
        "position",
        "detailed_position",
        "footed",
        "height",
        "weight",
        "dob_day",
        "dob_month",
        "dob_year",
    ],
).drop_duplicates("player_id").to_csv(f"{OUT}/players.csv", index=False)
print(f"Exported player information to: {OUT}/players.csv")
