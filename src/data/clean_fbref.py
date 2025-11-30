## This function goes through the raw fbref data and cleans it into a queryable dataset.
## The resulting tables are as follows:
##      games.csv: granularity is (match_id). Has information about each premier league match from 2017-18 to 2024-2025
##      leagues.csv: granularity is (league_id). Has the league name country and tier for each league for a which a premier league player played in between 2017-2018 and 2024-2025
##      player_games.csv: granularity is (player_id, match_id). Contains game level player stats from 2017-2018 to 2024-2025
##      player_seasons.csv: granularity is (player_id, team_id). Contains yearly player stats from 2017-2018 to 2024-2025
##      players.csv: granularity is (player_id). Contains information about player such as name, position and nationality.
##      team_seasons.csv: granularity is (team_id, season). Contains yearly team stats.
##      teams.csv: granularity is (team_id). Contains a mapping from team_id to team name.

import os, pandas as pd
from datetime import datetime
from glob import glob
import warnings

ROOT = "./data/raw"
OUT = "./data/dataset"

os.makedirs(OUT, exist_ok=True)

warnings.filterwarnings("ignore", message="DataFrame is highly fragmented.*")

league_map, next_league_id = {}, 1
team_map, next_team_id = {}, 1
prem_team_map = {}
player_map, next_player_id = {}, 1
match_map, next_match_id = {}, 1
formation_map = {}
team_season_set = set()

leagues = []
teams = []
players = []
player_season = []
player_game = []
game = []
league_season = []

# load league information
info_files = glob(f"{ROOT}/leagues/league_info/*.csv")
for f in info_files:
    hash = os.path.basename(f).split("_")[0]
    if hash not in league_map:
        df = pd.read_csv(f)
        for _, r in df.iterrows():
            league_map[hash] = next_league_id
            leagues.append([next_league_id, r["name"], r["country"], r["level"]])
            next_league_id += 1
    else:
        print(f"Already loaded league: {f}")

pd.DataFrame(leagues, columns=["league_id", "name", "country", "tier"]).drop_duplicates(
    "league_id"
).to_csv(f"{OUT}/leagues.csv", index=False)
print(f"Exported league information to: {OUT}/leagues.csv")

# load team information
league_stat_files = glob(f"{ROOT}/leagues/league_stats/*.csv")
for f in league_stat_files:
    file = os.path.basename(f)
    hash = file.split("_")[0]
    year = file.split("_")[1]
    league_id = league_map[hash]
    df = pd.read_csv(f)
    for _, r in df.iterrows():
        team_name = r["team"]
        if pd.isna(team_name) or pd.isna(r["team_href"]):
            continue
        team_hash = r["team_href"].split("/")[5]
        if team_hash not in team_map:
            team_map[team_hash] = next_team_id
            teams.append([next_team_id, team_name])
            next_team_id += 1
        if hash == "9":
            if team_hash not in prem_team_map:
                prem_team_map[team_name] = team_map[team_hash]

pd.DataFrame(teams, columns=["team_id", "name"]).drop_duplicates("team_id").to_csv(
    f"{OUT}/teams.csv", index=False
)
print(f"Exported team information to: {OUT}/teams.csv")


# load player information
info_files = glob(f"{ROOT}/players/player_info/*.csv")
for f in info_files:
    hash = os.path.basename(f).split("_")[0]
    if hash not in player_map:
        df = pd.read_csv(f)
        for _, r in df.iterrows():
            player_map[hash] = next_player_id
            if "footed" not in r:
                r["footed"] = ""
            if "weight_kg" not in r:
                r["weight_kg"] = 0
            if "height_cm" not in r:
                r["height_cm"] = 0

            if "dob" in r:
                date_obj = datetime.strptime(r["dob"], "%B %d, %Y")
                day = date_obj.day
                month = date_obj.month
                year = date_obj.year
            else:
                day = 0
                month = 0
                year = 0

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
                    detail_side = detail_side.strip()
                    detail_pos = detail_pos.strip()
                    detail_side = detail_side[0].upper()
                else:
                    detail_pos = detail_part
                    detail_side = ""

                details = [
                    detail_side + d.strip().upper().replace(")", "")
                    for d in detail_pos.split("-")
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
            next_player_id += 1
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

# load league season information
info_files = glob(f"{ROOT}/leagues/league_stats/*.csv")
league_season_cols = [
    {"col_name": "rank", "col_default": 0},
    {"col_name": "games", "col_default": 0},
    {"col_name": "wins", "col_default": 0},
    {"col_name": "ties", "col_default": 0},
    {"col_name": "losses", "col_default": 0},
    {"col_name": "goals_for", "col_default": 0},
    {"col_name": "goals_against", "col_default": 0},
    {"col_name": "goal_diff", "col_default": 0},
    {"col_name": "points", "col_default": 0},
    {"col_name": "points_avg", "col_default": 0.0},
    {"col_name": "attendance_per_g", "col_default": 0},
    {"col_name": "home_games", "col_default": 0},
    {"col_name": "home_wins", "col_default": 0},
    {"col_name": "home_ties", "col_default": 0},
    {"col_name": "home_losses", "col_default": 0},
    {"col_name": "home_goals_for", "col_default": 0},
    {"col_name": "home_goals_against", "col_default": 0},
    {"col_name": "home_goal_diff", "col_default": 0},
    {"col_name": "home_points", "col_default": 0},
    {"col_name": "home_points_avg", "col_default": 0.0},
    {"col_name": "away_games", "col_default": 0},
    {"col_name": "away_wins", "col_default": 0},
    {"col_name": "away_ties", "col_default": 0},
    {"col_name": "away_losses", "col_default": 0},
    {"col_name": "away_goals_for", "col_default": 0},
    {"col_name": "away_goals_against", "col_default": 0},
    {"col_name": "away_goal_diff", "col_default": 0},
    {"col_name": "away_points", "col_default": 0},
    {"col_name": "away_points_avg", "col_default": 0.0},
    {"col_name": "players_used", "col_default": 0},
    {"col_name": "avg_age", "col_default": 0.0},
    {"col_name": "possession", "col_default": 0.0},
    {"col_name": "games_starts", "col_default": 0},
    {"col_name": "minutes", "col_default": 0},
    {"col_name": "minutes_90s", "col_default": 0.0},
    {"col_name": "goals", "col_default": 0},
    {"col_name": "assists", "col_default": 0},
    {"col_name": "goals_assists", "col_default": 0},
    {"col_name": "goals_pens", "col_default": 0},
    {"col_name": "pens_made", "col_default": 0},
    {"col_name": "pens_att", "col_default": 0},
    {"col_name": "cards_yellow", "col_default": 0},
    {"col_name": "cards_red", "col_default": 0},
    {"col_name": "goals_per90", "col_default": 0.0},
    {"col_name": "assists_per90", "col_default": 0.0},
    {"col_name": "goals_assists_per90", "col_default": 0.0},
    {"col_name": "goals_pens_per90", "col_default": 0.0},
    {"col_name": "goals_assists_pens_per90", "col_default": 0.0},
    {"col_name": "avg_age_against", "col_default": 0.0},
    {"col_name": "possession_against", "col_default": 0.0},
    {"col_name": "assists_against", "col_default": 0},
    {"col_name": "goals_assists_against", "col_default": 0},
    {"col_name": "goals_pens_against", "col_default": 0},
    {"col_name": "pens_made_against", "col_default": 0},
    {"col_name": "pens_att_against", "col_default": 0},
    {"col_name": "cards_yellow_against", "col_default": 0},
    {"col_name": "cards_red_against", "col_default": 0},
    {"col_name": "goals_per90_against", "col_default": 0.0},
    {"col_name": "assists_per90_against", "col_default": 0.0},
    {"col_name": "goals_assists_per90_against", "col_default": 0.0},
    {"col_name": "goals_pens_per90_against", "col_default": 0.0},
    {"col_name": "goals_assists_pens_per90_against", "col_default": 0.0},
    {"col_name": "gk_players_used", "col_default": 0},
    {"col_name": "gk_games", "col_default": 0},
    {"col_name": "gk_games_starts", "col_default": 0},
    {"col_name": "gk_minutes", "col_default": 0},
    {"col_name": "gk_goals_against", "col_default": 0},
    {"col_name": "gk_goals_against_per90", "col_default": 0.0},
    {"col_name": "gk_shots_on_target_against", "col_default": 0},
    {"col_name": "gk_saves", "col_default": 0},
    {"col_name": "gk_save_pct", "col_default": 0.0},
    {"col_name": "gk_wins", "col_default": 0},
    {"col_name": "gk_ties", "col_default": 0},
    {"col_name": "gk_losses", "col_default": 0},
    {"col_name": "gk_clean_sheets", "col_default": 0},
    {"col_name": "gk_clean_sheets_pct", "col_default": 0.0},
    {"col_name": "gk_pens_att", "col_default": 0},
    {"col_name": "gk_pens_allowed", "col_default": 0},
    {"col_name": "gk_pens_saved", "col_default": 0},
    {"col_name": "gk_pens_missed", "col_default": 0},
    {"col_name": "gk_pens_save_pct", "col_default": 0.0},
    {"col_name": "gk_games_against", "col_default": 0},
    {"col_name": "gk_games_starts_against", "col_default": 0},
    {"col_name": "gk_minutes_against", "col_default": 0},
    {"col_name": "gk_goals_against_against", "col_default": 0},
    {"col_name": "gk_goals_against_per90_against", "col_default": 0.0},
    {"col_name": "gk_shots_on_target_against_against", "col_default": 0},
    {"col_name": "gk_saves_against", "col_default": 0},
    {"col_name": "gk_save_pct_against", "col_default": 0.0},
    {"col_name": "gk_wins_against", "col_default": 0},
    {"col_name": "gk_ties_against", "col_default": 0},
    {"col_name": "gk_losses_against", "col_default": 0},
    {"col_name": "gk_clean_sheets_against", "col_default": 0},
    {"col_name": "gk_clean_sheets_pct_against", "col_default": 0.0},
    {"col_name": "gk_pens_att_against", "col_default": 0},
    {"col_name": "gk_pens_allowed_against", "col_default": 0},
    {"col_name": "gk_pens_saved_against", "col_default": 0},
    {"col_name": "gk_pens_missed_against", "col_default": 0},
    {"col_name": "gk_pens_save_pct_against", "col_default": 0.0},
    {"col_name": "shots", "col_default": 0},
    {"col_name": "shots_on_target", "col_default": 0},
    {"col_name": "shots_on_target_pct", "col_default": 0.0},
    {"col_name": "shots_per90", "col_default": 0.0},
    {"col_name": "shots_on_target_per90", "col_default": 0.0},
    {"col_name": "goals_per_shot", "col_default": 0.0},
    {"col_name": "goals_per_shot_on_target", "col_default": 0.0},
    {"col_name": "average_shot_distance", "col_default": 0.0},
    {"col_name": "shots_against", "col_default": 0},
    {"col_name": "shots_on_target_against", "col_default": 0},
    {"col_name": "shots_on_target_pct_against", "col_default": 0.0},
    {"col_name": "shots_per90_against", "col_default": 0.0},
    {"col_name": "shots_on_target_per90_against", "col_default": 0.0},
    {"col_name": "goals_per_shot_against", "col_default": 0.0},
    {"col_name": "goals_per_shot_on_target_against", "col_default": 0.0},
    {"col_name": "average_shot_distance_against", "col_default": 0.0},
    {"col_name": "minutes_per_game", "col_default": 0.0},
    {"col_name": "minutes_pct", "col_default": 0.0},
    {"col_name": "minutes_per_start", "col_default": 0.0},
    {"col_name": "games_complete", "col_default": 0},
    {"col_name": "games_subs", "col_default": 0},
    {"col_name": "minutes_per_sub", "col_default": 0.0},
    {"col_name": "unused_subs", "col_default": 0},
    {"col_name": "points_per_game", "col_default": 0.0},
    {"col_name": "on_goals_for", "col_default": 0},
    {"col_name": "on_goals_against", "col_default": 0},
    {"col_name": "plus_minus", "col_default": 0},
    {"col_name": "plus_minus_per90", "col_default": 0.0},
    {"col_name": "minutes_per_game_against", "col_default": 0.0},
    {"col_name": "minutes_pct_against", "col_default": 0.0},
    {"col_name": "minutes_per_start_against", "col_default": 0.0},
    {"col_name": "games_complete_against", "col_default": 0},
    {"col_name": "games_subs_against", "col_default": 0},
    {"col_name": "minutes_per_sub_against", "col_default": 0.0},
    {"col_name": "unused_subs_against", "col_default": 0},
    {"col_name": "points_per_game_against", "col_default": 0.0},
    {"col_name": "on_goals_for_against", "col_default": 0},
    {"col_name": "on_goals_against_against", "col_default": 0},
    {"col_name": "plus_minus_against", "col_default": 0},
    {"col_name": "plus_minus_per90_against", "col_default": 0.0},
    {"col_name": "cards_yellow_red", "col_default": 0},
    {"col_name": "fouls", "col_default": 0},
    {"col_name": "fouled", "col_default": 0},
    {"col_name": "offsides", "col_default": 0},
    {"col_name": "crosses", "col_default": 0},
    {"col_name": "interceptions", "col_default": 0},
    {"col_name": "tackles_won", "col_default": 0},
    {"col_name": "pens_won", "col_default": 0},
    {"col_name": "pens_conceded", "col_default": 0},
    {"col_name": "own_goals", "col_default": 0},
    {"col_name": "cards_yellow_red_against", "col_default": 0},
    {"col_name": "fouls_against", "col_default": 0},
    {"col_name": "fouled_against", "col_default": 0},
    {"col_name": "offsides_against", "col_default": 0},
    {"col_name": "crosses_against", "col_default": 0},
    {"col_name": "interceptions_against", "col_default": 0},
    {"col_name": "tackles_won_against", "col_default": 0},
    {"col_name": "pens_won_against", "col_default": 0},
    {"col_name": "pens_conceded_against", "col_default": 0},
    {"col_name": "own_goals_against", "col_default": 0},
    {"col_name": "notes", "col_default": ""},
]

for f in info_files:
    file = os.path.basename(f)
    hash = file.split("_")[0]
    season = file.split("_")[1]
    if hash in league_map:
        league_id = league_map[hash]
        df = pd.read_csv(f)
        for col_info in league_season_cols:
            col = col_info["col_name"]
            default = col_info["col_default"]

            if col not in df.columns:
                df[col] = default

        for _, r in df.iterrows():
            if pd.isna(r["team_href"]):
                continue
            team_hash = r["team_href"].split("/")[5]
            team_id = team_map[team_hash]
            row = [team_id, league_id, season]
            team_season_set.add((team_id, season))

            for col_info in league_season_cols:
                col = col_info["col_name"]
                default = col_info["col_default"]

                val = r[col]
                if pd.isna(val):
                    val = default
                else:
                    if isinstance(default, int):
                        val = int(pd.to_numeric(val, errors="coerce") or 0)
                    elif isinstance(default, float):
                        val = float(pd.to_numeric(val, errors="coerce") or 0.0)
                    else:
                        val = str(val)
                row.append(val)

            if "top_team_scorers_href" in r:
                if not pd.isna(r["top_team_scorers_href"]):
                    top_scorer_hash = r["top_team_scorers_href"].split("/")[5]
                    if top_scorer_hash in player_map:
                        top_scorer_id = player_map[top_scorer_hash]
                    else:
                        top_scorer_id = 0
                else:
                    top_scorer_id = 0
            else:
                top_scorer_id = 0
            if "top_keeper_href" in r:
                if not pd.isna(r["top_keeper_href"]):
                    top_keeper_hash = r["top_keeper_href"].split("/")[5]
                    if top_keeper_hash in player_map:
                        top_keeper_id = player_map[top_keeper_hash]
                    else:
                        top_keeper_id = 0
                else:
                    top_keeper_id = 0
            else:
                top_keeper_id = 0

            row.append(top_scorer_id)
            row.append(top_keeper_id)
            league_season.append(row)
    else:
        print(f"Cannot find league information: {f}")

pd.DataFrame(
    league_season,
    columns=["team_id", "league_id", "season"]
    + [c["col_name"] for c in league_season_cols]
    + ["top_scorer_id", "top_keeper_id"],
).drop_duplicates(subset=["team_id", "league_id", "season"]).to_csv(
    f"{OUT}/team_seasons.csv", index=False
)
print(f"Exported team season information to: {OUT}/team_seasons.csv")

# load player season information
info_files = glob(f"{ROOT}/players/player_stats/*.csv")
player_season_cols = [
    {"col_name": "age", "col_default": 0},
    {"col_name": "games", "col_default": 0},
    {"col_name": "games_starts", "col_default": 0},
    {"col_name": "minutes", "col_default": 0},
    {"col_name": "minutes_90s", "col_default": 0.0},
    {"col_name": "goals", "col_default": 0},
    {"col_name": "assists", "col_default": 0},
    {"col_name": "goals_assists", "col_default": 0},
    {"col_name": "goals_pens", "col_default": 0},
    {"col_name": "pens_made", "col_default": 0},
    {"col_name": "pens_att", "col_default": 0},
    {"col_name": "cards_yellow", "col_default": 0},
    {"col_name": "cards_red", "col_default": 0},
    {"col_name": "xg", "col_default": 0.0},
    {"col_name": "npxg", "col_default": 0.0},
    {"col_name": "xg_assist", "col_default": 0.0},
    {"col_name": "npxg_xg_assist", "col_default": 0.0},
    {"col_name": "progressive_carries", "col_default": 0},
    {"col_name": "progressive_passes", "col_default": 0},
    {"col_name": "progressive_passes_received", "col_default": 0},
    {"col_name": "goals_per90", "col_default": 0.0},
    {"col_name": "assists_per90", "col_default": 0.0},
    {"col_name": "goals_assists_per90", "col_default": 0.0},
    {"col_name": "goals_pens_per90", "col_default": 0.0},
    {"col_name": "goals_assists_pens_per90", "col_default": 0.0},
    {"col_name": "xg_per90", "col_default": 0.0},
    {"col_name": "xg_assist_per90", "col_default": 0.0},
    {"col_name": "xg_xg_assist_per90", "col_default": 0.0},
    {"col_name": "npxg_per90", "col_default": 0.0},
    {"col_name": "npxg_xg_assist_per90", "col_default": 0.0},
    {"col_name": "shots", "col_default": 0},
    {"col_name": "shots_on_target", "col_default": 0},
    {"col_name": "shots_on_target_pct", "col_default": 0.0},
    {"col_name": "shots_per90", "col_default": 0.0},
    {"col_name": "shots_on_target_per90", "col_default": 0.0},
    {"col_name": "goals_per_shot", "col_default": 0.0},
    {"col_name": "goals_per_shot_on_target", "col_default": 0.0},
    {"col_name": "average_shot_distance", "col_default": 0.0},
    {"col_name": "shots_free_kicks", "col_default": 0},
    {"col_name": "npxg_per_shot", "col_default": 0.0},
    {"col_name": "xg_net", "col_default": 0.0},
    {"col_name": "npxg_net", "col_default": 0.0},
    {"col_name": "passes_completed", "col_default": 0},
    {"col_name": "passes", "col_default": 0},
    {"col_name": "passes_pct", "col_default": 0.0},
    {"col_name": "passes_total_distance", "col_default": 0.0},
    {"col_name": "passes_progressive_distance", "col_default": 0.0},
    {"col_name": "passes_completed_short", "col_default": 0},
    {"col_name": "passes_short", "col_default": 0},
    {"col_name": "passes_pct_short", "col_default": 0.0},
    {"col_name": "passes_completed_medium", "col_default": 0},
    {"col_name": "passes_medium", "col_default": 0},
    {"col_name": "passes_pct_medium", "col_default": 0.0},
    {"col_name": "passes_completed_long", "col_default": 0},
    {"col_name": "passes_long", "col_default": 0},
    {"col_name": "passes_pct_long", "col_default": 0.0},
    {"col_name": "pass_xa", "col_default": 0.0},
    {"col_name": "xg_assist_net", "col_default": 0.0},
    {"col_name": "assisted_shots", "col_default": 0},
    {"col_name": "passes_into_final_third", "col_default": 0},
    {"col_name": "passes_into_penalty_area", "col_default": 0},
    {"col_name": "crosses_into_penalty_area", "col_default": 0},
    {"col_name": "passes_live", "col_default": 0},
    {"col_name": "passes_dead", "col_default": 0},
    {"col_name": "passes_free_kicks", "col_default": 0},
    {"col_name": "through_balls", "col_default": 0},
    {"col_name": "passes_switches", "col_default": 0},
    {"col_name": "crosses", "col_default": 0},
    {"col_name": "throw_ins", "col_default": 0},
    {"col_name": "corner_kicks", "col_default": 0},
    {"col_name": "corner_kicks_in", "col_default": 0},
    {"col_name": "corner_kicks_out", "col_default": 0},
    {"col_name": "corner_kicks_straight", "col_default": 0},
    {"col_name": "passes_offsides", "col_default": 0},
    {"col_name": "passes_blocked", "col_default": 0},
    {"col_name": "sca", "col_default": 0},
    {"col_name": "sca_per90", "col_default": 0.0},
    {"col_name": "sca_passes_live", "col_default": 0},
    {"col_name": "sca_passes_dead", "col_default": 0},
    {"col_name": "sca_take_ons", "col_default": 0},
    {"col_name": "sca_shots", "col_default": 0},
    {"col_name": "sca_fouled", "col_default": 0},
    {"col_name": "sca_defense", "col_default": 0},
    {"col_name": "gca", "col_default": 0},
    {"col_name": "gca_per90", "col_default": 0.0},
    {"col_name": "gca_passes_live", "col_default": 0},
    {"col_name": "gca_passes_dead", "col_default": 0},
    {"col_name": "gca_take_ons", "col_default": 0},
    {"col_name": "gca_shots", "col_default": 0},
    {"col_name": "gca_fouled", "col_default": 0},
    {"col_name": "gca_defense", "col_default": 0},
    {"col_name": "tackles", "col_default": 0},
    {"col_name": "tackles_won", "col_default": 0},
    {"col_name": "tackles_def_3rd", "col_default": 0},
    {"col_name": "tackles_mid_3rd", "col_default": 0},
    {"col_name": "tackles_att_3rd", "col_default": 0},
    {"col_name": "challenge_tackles", "col_default": 0},
    {"col_name": "challenges", "col_default": 0},
    {"col_name": "challenge_tackles_pct", "col_default": 0.0},
    {"col_name": "challenges_lost", "col_default": 0},
    {"col_name": "blocks", "col_default": 0},
    {"col_name": "blocked_shots", "col_default": 0},
    {"col_name": "blocked_passes", "col_default": 0},
    {"col_name": "interceptions", "col_default": 0},
    {"col_name": "tackles_interceptions", "col_default": 0},
    {"col_name": "clearances", "col_default": 0},
    {"col_name": "errors", "col_default": 0},
    {"col_name": "touches", "col_default": 0},
    {"col_name": "touches_def_pen_area", "col_default": 0},
    {"col_name": "touches_def_3rd", "col_default": 0},
    {"col_name": "touches_mid_3rd", "col_default": 0},
    {"col_name": "touches_att_3rd", "col_default": 0},
    {"col_name": "touches_att_pen_area", "col_default": 0},
    {"col_name": "touches_live_ball", "col_default": 0},
    {"col_name": "take_ons", "col_default": 0},
    {"col_name": "take_ons_won", "col_default": 0},
    {"col_name": "take_ons_won_pct", "col_default": 0.0},
    {"col_name": "take_ons_tackled", "col_default": 0},
    {"col_name": "take_ons_tackled_pct", "col_default": 0.0},
    {"col_name": "carries", "col_default": 0},
    {"col_name": "carries_distance", "col_default": 0.0},
    {"col_name": "carries_progressive_distance", "col_default": 0.0},
    {"col_name": "carries_into_final_third", "col_default": 0},
    {"col_name": "carries_into_penalty_area", "col_default": 0},
    {"col_name": "miscontrols", "col_default": 0},
    {"col_name": "dispossessed", "col_default": 0},
    {"col_name": "passes_received", "col_default": 0},
    {"col_name": "minutes_per_game", "col_default": 0.0},
    {"col_name": "minutes_pct", "col_default": 0.0},
    {"col_name": "minutes_per_start", "col_default": 0.0},
    {"col_name": "games_complete", "col_default": 0},
    {"col_name": "games_subs", "col_default": 0},
    {"col_name": "minutes_per_sub", "col_default": 0.0},
    {"col_name": "unused_subs", "col_default": 0},
    {"col_name": "points_per_game", "col_default": 0.0},
    {"col_name": "on_goals_for", "col_default": 0},
    {"col_name": "on_goals_against", "col_default": 0},
    {"col_name": "plus_minus", "col_default": 0.0},
    {"col_name": "plus_minus_per90", "col_default": 0.0},
    {"col_name": "plus_minus_wowy", "col_default": 0.0},
    {"col_name": "on_xg_for", "col_default": 0.0},
    {"col_name": "on_xg_against", "col_default": 0.0},
    {"col_name": "xg_plus_minus", "col_default": 0.0},
    {"col_name": "xg_plus_minus_per90", "col_default": 0.0},
    {"col_name": "xg_plus_minus_wowy", "col_default": 0.0},
    {"col_name": "cards_yellow_red", "col_default": 0},
    {"col_name": "fouls", "col_default": 0},
    {"col_name": "fouled", "col_default": 0},
    {"col_name": "offsides", "col_default": 0},
    {"col_name": "pens_won", "col_default": 0},
    {"col_name": "pens_conceded", "col_default": 0},
    {"col_name": "own_goals", "col_default": 0},
    {"col_name": "ball_recoveries", "col_default": 0},
    {"col_name": "aerials_won", "col_default": 0},
    {"col_name": "aerials_lost", "col_default": 0},
    {"col_name": "aerials_won_pct", "col_default": 0.0},
    {"col_name": "dom_lg_games", "col_default": 0},
    {"col_name": "dom_lg_minutes", "col_default": 0},
    {"col_name": "dom_lg_goals", "col_default": 0},
    {"col_name": "dom_lg_assists", "col_default": 0},
    {"col_name": "dom_cup_games", "col_default": 0},
    {"col_name": "dom_cup_minutes", "col_default": 0},
    {"col_name": "dom_cup_goals", "col_default": 0},
    {"col_name": "dom_cup_assists", "col_default": 0},
    {"col_name": "intl_cup_games", "col_default": 0},
    {"col_name": "intl_cup_minutes", "col_default": 0},
    {"col_name": "intl_cup_goals", "col_default": 0},
    {"col_name": "intl_cup_assists", "col_default": 0},
    {"col_name": "all_games", "col_default": 0},
    {"col_name": "all_minutes", "col_default": 0},
    {"col_name": "all_goals", "col_default": 0},
    {"col_name": "all_assists", "col_default": 0},
]

for f in info_files:
    hash = os.path.basename(f).split("_")[0]
    if hash in player_map:
        player_id = player_map[hash]
        df = pd.read_csv(f)
        for col_info in player_season_cols:
            col = col_info["col_name"]
            default = col_info["col_default"]

            if col not in df.columns:
                df[col] = default

        for _, r in df.iterrows():
            season = r["season"]
            if int(season.split("-")[0]) < 2017 or int(season.split("-")[0]) > 2024:
                continue
            team_hash = r["team_href"].split("/")[5]
            if team_hash not in team_map:
                continue
            team_id = team_map[team_hash]
            if (team_id, season) in team_season_set:
                row = [player_id, team_id, season]
                for col_info in player_season_cols:
                    col = col_info["col_name"]
                    default = col_info["col_default"]

                    val = r[col]
                    if pd.isna(val):
                        val = default
                    else:
                        if isinstance(default, int):
                            val = int(pd.to_numeric(val, errors="coerce") or 0)
                        elif isinstance(default, float):
                            val = float(pd.to_numeric(val, errors="coerce") or 0.0)
                        else:
                            val = str(val)
                    row.append(val)
                if "weekly_wages" in r:
                    weekly_wages = r["weekly_wages"]
                    if not pd.isna(weekly_wages) and weekly_wages:
                        cleaned = weekly_wages.replace("(", " ").replace(")", " ")
                        parts = cleaned.split()

                        for i in range(len(parts)):
                            if "£" in parts[i] and len(parts[i]) == 1:
                                if (
                                    parts[i + 1] == "€"
                                    or parts[i + 1] == "$"
                                    or parts[i + 1].replace(",", "").strip() == ""
                                ):
                                    weekly_wages = 0
                                else:
                                    weekly_wages = int(
                                        parts[i + 1].replace(",", "").strip()
                                    )
                                break
                            elif "£" in parts[i] and len(parts[i]) > 1:
                                weekly_wages = int(
                                    parts[i].replace("£", "").replace(",", "").strip()
                                )
                            else:
                                weekly_wages = 0
                    else:
                        weekly_wages = 0
                else:
                    weekly_wages = 0
                if "annual_wages" in r:
                    yearly_wages = r["annual_wages"]
                    if not pd.isna(yearly_wages) and weekly_wages:
                        cleaned = yearly_wages.replace("(", " ").replace(")", " ")
                        parts = cleaned.split()
                        for i in range(len(parts)):
                            if "£" in parts[i].strip() and len(parts[i].strip()) == 1:
                                if (
                                    parts[i + 1] == "€"
                                    or parts[i + 1] == "$"
                                    or parts[i + 1].replace(",", "").strip() == ""
                                ):
                                    yearly_wages = 0
                                else:
                                    yearly_wages = int(
                                        parts[i + 1].replace(",", "").strip()
                                    )
                                break
                            elif "£" in parts[i] and len(parts[i]) > 1:
                                yearly_wages = int(
                                    parts[i].replace("£", "").replace(",", "").strip()
                                )
                            else:
                                yearly_wages = 0
                    else:
                        yearly_wages = 0
                else:
                    yearly_wages = 0
                row.append(weekly_wages)
                row.append(yearly_wages)
                player_season.append(row)
            else:
                print(f"Team {team_id} during season {season} doesn't exist")
    else:
        print(f"Cannot find player information: {f}")

pd.DataFrame(
    player_season,
    columns=["player_id", "team_id", "season"]
    + [c["col_name"] for c in player_season_cols]
    + ["weekly_wages", "yearly_wages"],
).drop_duplicates(subset=["player_id", "team_id", "season"]).to_csv(
    f"{OUT}/player_seasons.csv", index=False
)
print(f"Exported player season information to: {OUT}/player_seasons.csv")

player_game_cols = [
    {"col_name": "shirtnumber", "col_default": 0},
    {"col_name": "position", "col_default": ""},
    {"col_name": "age", "col_default": 0},
    {"col_name": "minutes", "col_default": 0},
    {"col_name": "goals", "col_default": 0},
    {"col_name": "assists", "col_default": 0},
    {"col_name": "pens_made", "col_default": 0},
    {"col_name": "pens_att", "col_default": 0},
    {"col_name": "shots", "col_default": 0},
    {"col_name": "shots_on_target", "col_default": 0},
    {"col_name": "cards_yellow", "col_default": 0},
    {"col_name": "cards_red", "col_default": 0},
    {"col_name": "touches", "col_default": 0},
    {"col_name": "tackles", "col_default": 0},
    {"col_name": "interceptions", "col_default": 0},
    {"col_name": "blocks", "col_default": 0},
    {"col_name": "xg", "col_default": 0.0},
    {"col_name": "npxg", "col_default": 0.0},
    {"col_name": "xg_assist", "col_default": 0.0},
    {"col_name": "sca", "col_default": 0},
    {"col_name": "gca", "col_default": 0},
    {"col_name": "passes_completed", "col_default": 0},
    {"col_name": "passes", "col_default": 0},
    {"col_name": "passes_pct", "col_default": 0.0},
    {"col_name": "progressive_passes", "col_default": 0},
    {"col_name": "carries", "col_default": 0},
    {"col_name": "progressive_carries", "col_default": 0},
    {"col_name": "take_ons", "col_default": 0},
    {"col_name": "take_ons_won", "col_default": 0},
    {"col_name": "passes_total_distance", "col_default": 0},
    {"col_name": "passes_progressive_distance", "col_default": 0},
    {"col_name": "passes_completed_short", "col_default": 0},
    {"col_name": "passes_short", "col_default": 0},
    {"col_name": "passes_pct_short", "col_default": 0.0},
    {"col_name": "passes_completed_medium", "col_default": 0},
    {"col_name": "passes_medium", "col_default": 0},
    {"col_name": "passes_pct_medium", "col_default": 0.0},
    {"col_name": "passes_completed_long", "col_default": 0},
    {"col_name": "passes_long", "col_default": 0},
    {"col_name": "passes_pct_long", "col_default": 0.0},
    {"col_name": "pass_xa", "col_default": 0.0},
    {"col_name": "assisted_shots", "col_default": 0},
    {"col_name": "passes_into_final_third", "col_default": 0},
    {"col_name": "passes_into_penalty_area", "col_default": 0},
    {"col_name": "crosses_into_penalty_area", "col_default": 0},
    {"col_name": "passes_live", "col_default": 0},
    {"col_name": "passes_dead", "col_default": 0},
    {"col_name": "passes_free_kicks", "col_default": 0},
    {"col_name": "through_balls", "col_default": 0},
    {"col_name": "passes_switches", "col_default": 0},
    {"col_name": "crosses", "col_default": 0},
    {"col_name": "throw_ins", "col_default": 0},
    {"col_name": "corner_kicks", "col_default": 0},
    {"col_name": "corner_kicks_in", "col_default": 0},
    {"col_name": "corner_kicks_out", "col_default": 0},
    {"col_name": "corner_kicks_straight", "col_default": 0},
    {"col_name": "passes_offsides", "col_default": 0},
    {"col_name": "passes_blocked", "col_default": 0},
    {"col_name": "tackles_won", "col_default": 0},
    {"col_name": "tackles_def_3rd", "col_default": 0},
    {"col_name": "tackles_mid_3rd", "col_default": 0},
    {"col_name": "tackles_att_3rd", "col_default": 0},
    {"col_name": "challenge_tackles", "col_default": 0},
    {"col_name": "challenges", "col_default": 0},
    {"col_name": "challenge_tackles_pct", "col_default": 0.0},
    {"col_name": "challenges_lost", "col_default": 0},
    {"col_name": "blocked_shots", "col_default": 0},
    {"col_name": "blocked_passes", "col_default": 0},
    {"col_name": "tackles_interceptions", "col_default": 0},
    {"col_name": "clearances", "col_default": 0},
    {"col_name": "errors", "col_default": 0},
    {"col_name": "touches_def_pen_area", "col_default": 0},
    {"col_name": "touches_def_3rd", "col_default": 0},
    {"col_name": "touches_mid_3rd", "col_default": 0},
    {"col_name": "touches_att_3rd", "col_default": 0},
    {"col_name": "touches_att_pen_area", "col_default": 0},
    {"col_name": "touches_live_ball", "col_default": 0},
    {"col_name": "take_ons_won_pct", "col_default": 0.0},
    {"col_name": "take_ons_tackled", "col_default": 0},
    {"col_name": "take_ons_tackled_pct", "col_default": 0.0},
    {"col_name": "carries_distance", "col_default": 0},
    {"col_name": "carries_progressive_distance", "col_default": 0},
    {"col_name": "carries_into_final_third", "col_default": 0},
    {"col_name": "carries_into_penalty_area", "col_default": 0},
    {"col_name": "miscontrols", "col_default": 0},
    {"col_name": "dispossessed", "col_default": 0},
    {"col_name": "passes_received", "col_default": 0},
    {"col_name": "progressive_passes_received", "col_default": 0},
    {"col_name": "cards_yellow_red", "col_default": 0},
    {"col_name": "fouls", "col_default": 0},
    {"col_name": "fouled", "col_default": 0},
    {"col_name": "offsides", "col_default": 0},
    {"col_name": "pens_won", "col_default": 0},
    {"col_name": "pens_conceded", "col_default": 0},
    {"col_name": "own_goals", "col_default": 0},
    {"col_name": "ball_recoveries", "col_default": 0},
    {"col_name": "aerials_won", "col_default": 0},
    {"col_name": "aerials_lost", "col_default": 0},
    {"col_name": "aerials_won_pct", "col_default": 0.0},
    {"col_name": "gk_shots_on_target_against", "col_default": 0},
    {"col_name": "gk_goals_against", "col_default": 0},
    {"col_name": "gk_saves", "col_default": 0},
    {"col_name": "gk_save_pct", "col_default": 0.0},
    {"col_name": "gk_psxg", "col_default": 0.0},
    {"col_name": "gk_passes_completed_launched", "col_default": 0},
    {"col_name": "gk_passes_launched", "col_default": 0},
    {"col_name": "gk_passes_pct_launched", "col_default": 0.0},
    {"col_name": "gk_passes", "col_default": 0},
    {"col_name": "gk_passes_throws", "col_default": 0},
    {"col_name": "gk_pct_passes_launched", "col_default": 0.0},
    {"col_name": "gk_passes_length_avg", "col_default": 0.0},
    {"col_name": "gk_goal_kicks", "col_default": 0},
    {"col_name": "gk_pct_goal_kicks_launched", "col_default": 0.0},
    {"col_name": "gk_goal_kick_length_avg", "col_default": 0.0},
    {"col_name": "gk_crosses", "col_default": 0},
    {"col_name": "gk_crosses_stopped", "col_default": 0},
    {"col_name": "gk_crosses_stopped_pct", "col_default": 0.0},
    {"col_name": "gk_def_actions_outside_pen_area", "col_default": 0},
    {"col_name": "gk_avg_distance_def_actions", "col_default": 0.0},
]

# load premier league playergame information
for year in range(2017, 2025):
    for week in range(1, 39):
        matches = glob(
            f"{ROOT}/single_matches/{year}_{year+1}_matches/week_{week}/*.csv"
        )
        for f in matches:
            df = pd.read_csv(f)
            teams = set(df["team"].to_list())
            team_1 = teams.pop()
            team_2 = teams.pop()
            match_map[(f"{year}-{year+1}", str(week), (team_1, team_2))] = next_match_id
            match_id = next_match_id
            next_match_id += 1
            formation_1 = df[df["team"] == team_1].head(1).iloc[0]["formation"]
            formation_2 = df[df["team"] == team_2].head(1).iloc[0]["formation"]
            formation_map[(f"{year}-{year+1}", str(week), team_1)] = formation_1
            formation_map[(f"{year}-{year+1}", str(week), team_2)] = formation_2

            for col_info in player_game_cols:
                col = col_info["col_name"]
                default = col_info["col_default"]

                if col not in df.columns:
                    df[col] = default

            for _, r in df.iterrows():
                team_id = prem_team_map[r["team"]]
                player_hash = r["player_href"].split("/")[5]
                player_id = player_map[player_hash]
                row = [player_id, team_id, match_id]

                for col_info in player_game_cols:
                    col = col_info["col_name"]
                    default = col_info["col_default"]
                    val = r[col]
                    if pd.isna(val):
                        val = default
                    else:
                        if isinstance(default, int):
                            val_numeric = pd.to_numeric(val, errors="coerce")
                            if pd.isna(val_numeric):
                                val_numeric = 0
                            val = int(val_numeric)
                        elif isinstance(default, float):
                            val = float(pd.to_numeric(val, errors="coerce") or 0.0)
                        else:
                            val = str(val)
                    row.append(val)
                player_game.append(row)

pd.DataFrame(
    player_game,
    columns=["player_id", "team_id", "match_id"]
    + [c["col_name"] for c in player_game_cols],
).drop_duplicates(subset=["player_id", "team_id", "match_id"]).to_csv(
    f"{OUT}/player_games.csv", index=False
)
print(f"Exported player game information to: {OUT}/player_games.csv")

game_cols = [
    {"col_name": "date", "col_default": ""},
    {"col_name": "home_xg", "col_default": 0.0},
    {"col_name": "home_score", "col_default": 0},
    {"col_name": "away_xg", "col_default": 0.0},
    {"col_name": "away_score", "col_default": 0},
    {"col_name": "attendance", "col_default": 0},
    {"col_name": "venue", "col_default": ""},
    {"col_name": "referee", "col_default": ""},
]
# load premier league game information
files = glob(f"{ROOT}/season_matches/*.csv")

for f in files:
    season = "-".join(os.path.basename(f).split("_")[:2])
    if int(season.split("-")[0]) < 2017:
        continue

    df = pd.read_csv(f)
    for col_info in game_cols:
        col = col_info["col_name"]
        default = col_info["col_default"]

        if col not in df.columns:
            df[col] = default

    for _, r in df.iterrows():
        home_team = r["home_team"]
        away_team = r["away_team"]
        home_team_id = prem_team_map[home_team]
        away_team_id = prem_team_map[away_team]
        week = r["gameweek"]
        if (season, str(week), (home_team, away_team)) in match_map:
            match_id = match_map[(season, str(week), (home_team, away_team))]
        else:
            match_id = match_map[(season, str(week), (away_team, home_team))]
        home_team_formation = formation_map[(season, str(week), home_team)]
        away_team_formation = formation_map[(season, str(week), away_team)]
        start_time = r["start_time"].split(" ")[0]

        row = [
            season,
            match_id,
            home_team_id,
            away_team_id,
            home_team_formation,
            away_team_formation,
            week,
            start_time,
        ]

        for col_info in game_cols:
            col = col_info["col_name"]
            default = col_info["col_default"]

            val = r[col]
            if pd.isna(val):
                val = default
            else:
                if isinstance(default, int):
                    val = int(pd.to_numeric(val, errors="coerce") or 0)
                elif isinstance(default, float):
                    val = float(pd.to_numeric(val, errors="coerce") or 0.0)
                else:
                    val = str(val)
            row.append(val)
        game.append(row)

pd.DataFrame(
    game,
    columns=[
        "season",
        "match_id",
        "home_team_id",
        "away_team_id",
        "home_team_formation",
        "away_team_formation",
        "week",
        "start_time",
    ]
    + [c["col_name"] for c in game_cols],
).drop_duplicates(subset=["match_id"]).to_csv(f"{OUT}/games.csv", index=False)
print(f"Exported game information to: {OUT}/player_games.csv")
