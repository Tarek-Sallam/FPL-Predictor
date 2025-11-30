## This script creates the features for the point prediction model

import pandas as pd
import numpy as np
import warnings

ROOT = "./data/dataset"
warnings.filterwarnings("ignore", message="DataFrame is highly fragmented.*")


# load the data and sort the games by season and week
def load_data():
    games = pd.read_csv(f"{ROOT}/games.csv")
    player_games = pd.read_csv(f"{ROOT}/player_games.csv")
    player_season = pd.read_csv(f"{ROOT}/player_seasons.csv")
    team_seasons = pd.read_csv(f"{ROOT}/team_seasons.csv")
    players = pd.read_csv(f"{ROOT}/players.csv")

    games = games.sort_values(["season", "week", "match_id"])

    return games, player_games, player_season, team_seasons, players


# utility function that moves a season forward in a series
def shift_season_forward(season_series):
    df = season_series.str.split("-", expand=True)

    df[0] = pd.to_numeric(df[0], errors="coerce") + 1

    if df.shape[1] > 1:
        df[1] = pd.to_numeric(df[1], errors="coerce") + 1

    return df.apply(
        lambda row: (
            f"{int(row[0])}-{int(row[1])}" if pd.notnull(row[1]) else str(int(row[0]))
        ),
        axis=1,
    )


# gets the is_home, team_id, opp_team_id features
def prepare_base_data(player_games, games):

    # copy games
    game_info = games[
        [
            "match_id",
            "week",
            "season",
            "home_team_id",
            "away_team_id",
        ]
    ].copy()
    pg = player_games[["player_id", "team_id", "match_id", "fpl_points"]].copy()

    # left join player_games and game_info on match id
    pg = pg.merge(game_info, on="match_id", how="left")

    # sort by the season and week after the merge
    pg = pg.sort_values(["player_id", "season", "week", "match_id"])

    # get the opponent team id
    pg["opponent_team_id"] = np.where(
        pg["team_id"] == pg["home_team_id"],
        pg["away_team_id"],
        pg["home_team_id"],
    )

    # is player on home team feature
    pg["is_home"] = (pg["team_id"] == pg["home_team_id"]).astype(int)

    # rename the week to the target week
    pg = pg.rename(columns={"week": "target_week"})

    # get the season start
    pg["season_start"] = pg["season"].str.split("-", expand=True)[0].astype(int)
    return pg


# add the player information to the player in target game features
# adds info such as, position, detailed_position (both one hots), footed, height and weight
def add_player_info(pg, players):
    players_info = players[
        ["player_id", "position", "detailed_position", "footed", "height", "weight"]
    ].copy()

    # merge on the player id
    pg = pg.merge(players_info, on="player_id", how="left")

    def clean_list_string(x):
        if isinstance(x, (list, tuple)):
            return ",".join(map(str, x))
        return (
            str(x)
            .replace("[", "")
            .replace("]", "")
            .replace("'", "")
            .replace('"', "")
            .replace(" ", "")
        )

    position_clean = pg["position"].apply(clean_list_string)
    detailed_position_clean = pg["detailed_position"].apply(clean_list_string)

    position_dummies = position_clean.str.get_dummies(sep=",")
    position_dummies.columns = [f"pos_{col}" for col in position_dummies.columns]

    detailed_position_dummies = detailed_position_clean.str.get_dummies(sep=",")
    detailed_position_dummies.columns = [
        f"pos_detailed_{col}" for col in detailed_position_dummies.columns
    ]

    # Remove duplicate columns if any
    position_dummies = position_dummies.loc[:, ~position_dummies.columns.duplicated()]

    footed_dummies = pd.get_dummies(pg["footed"], prefix="footed")

    detailed_position_dummies = detailed_position_dummies.loc[
        :, ~detailed_position_dummies.columns.duplicated()
    ]

    pg = pg.drop(columns=["position", "detailed_position", "footed"])

    # add the positon and detailed position one hots
    pg = pd.concat(
        [pg, position_dummies, detailed_position_dummies, footed_dummies], axis=1
    )

    return pg


# get the last season's stats for the player
def add_last_season_player_stats(pg, player_season):
    player_stats_cols = [
        "player_id",
        "season",
        "games",
        "games_starts",
        "minutes",
        "minutes_90s",
        "goals",
        "assists",
        "goals_per90",
        "assists_per90",
        "xg",
        "npxg",
        "xg_assist",
        "xg_per90",
        "npxg_per90",
        "progressive_passes",
        "progressive_carries",
        "progressive_passes_received",
        "shots",
        "shots_on_target",
        "shots_on_target_pct",
        "goals_per_shot",
        "goals_per_shot_on_target",
        "passes",
        "passes_completed",
        "passes_pct",
        "pass_xa",
        "sca",
        "sca_per90",
        "gca",
        "gca_per90",
        "tackles",
        "tackles_won",
        "interceptions",
        "blocks",
        "touches",
        "touches_att_3rd",
        "touches_att_pen_area",
        "take_ons",
        "take_ons_won",
        "take_ons_won_pct",
        "carries",
        "carries_progressive_distance",
        "aerials_won",
        "aerials_won_pct",
        "fouls",
        "fouled",
        "cards_yellow",
        "cards_red",
    ]

    player_season_prev = player_season[player_stats_cols].copy()
    player_season_prev["season"] = shift_season_forward(player_season_prev["season"])
    player_season_prev = player_season_prev.add_prefix("last_season_")

    # left join on the player_id and the season (it's last season since we shifted the season)
    player_season_prev["last_season_start"] = (
        player_season_prev["last_season_season"]
        .str.split("-", expand=True)[0]
        .astype(int)
    )

    # Merge on start year
    pg = pg.merge(
        player_season_prev,
        left_on=["player_id", "season_start"],
        right_on=["last_season_player_id", "last_season_start"],
        how="left",
    )

    return pg


# get the last season's stats for the player's team and opponents team
def add_last_season_team_stats(pg, team_seasons):
    team_stats_cols = [
        "team_id",
        "season",
        "rank",
        "games",
        "wins",
        "ties",
        "losses",
        "goals_for",
        "goals_against",
        "goal_diff",
        "points",
        "points_avg",
        "possession",
        "goals_per90",
        "assists_per90",
        "shots",
        "shots_on_target",
        "shots_on_target_pct",
        "goals_per_shot",
        "average_shot_distance",
        "gk_save_pct",
        "gk_clean_sheets_pct",
        "cards_yellow",
        "cards_red",
        "fouls",
        "fouled",
        "tackles_won",
        "interceptions",
    ]

    team_last_season = team_seasons[team_stats_cols].copy()
    team_last_season["season"] = shift_season_forward(team_last_season["season"])
    team_last_season = team_last_season.add_prefix("last_season_team_")

    # left join on the team_id and the season (it's last season since we shifted the season)
    team_last_season["last_season_start"] = (
        team_last_season["last_season_team_season"]
        .str.split("-", expand=True)[0]
        .astype(int)
    )

    # Merge on start year
    pg = pg.merge(
        team_last_season,
        left_on=["team_id", "season_start"],
        right_on=["last_season_team_team_id", "last_season_start"],
        how="left",
    )

    opp_last_season = team_seasons[team_stats_cols].copy()
    opp_last_season["season"] = shift_season_forward(opp_last_season["season"])
    opp_last_season = opp_last_season.add_prefix("last_season_opp_")

    # left join on the team_id and the season (it's last season since we shifted the season)
    opp_last_season["last_season_start"] = (
        opp_last_season["last_season_opp_season"]
        .str.split("-", expand=True)[0]
        .astype(int)
    )
    pg = pg.merge(
        opp_last_season,
        left_on=["opponent_team_id", "season_start"],
        right_on=["last_season_opp_team_id", "last_season_start"],
        how="left",
    )

    return pg


# rolling features only for weeks up to current_week (last 3, 5, 10), cumulative and average stats
def compute_rolling_features_at_week(player_games, games, current_week):
    player_roll_cols = [
        "minutes",
        "goals",
        "assists",
        "xg",
        "npxg",
        "xg_assist",
        "shots",
        "shots_on_target",
        "touches",
        "touches_att_3rd",
        "touches_att_pen_area",
        "passes_completed",
        "passes",
        "passes_pct",
        "progressive_passes",
        "carries",
        "progressive_carries",
        "carries_into_final_third",
        "sca",
        "gca",
        "tackles",
        "interceptions",
        "blocks",
        "take_ons_won",
        "aerials_won",
        "fouls",
        "fouled",
        "cards_yellow",
        "cards_red",
    ]
    pg = player_games.merge(
        games[["match_id", "season", "week"]], on="match_id", how="left"
    )
    pg_filtered = pg[pg["week"] <= current_week].copy()

    # calculate rolling metrics over last 3, 5, and 10 weeks for the player
    for w in [3, 5, 10]:
        for c in player_roll_cols:
            pg_filtered[f"{c}_roll_{w}"] = (
                pg_filtered.groupby(["player_id", "season"])[c]
                .rolling(w, min_periods=1)
                .mean()
                .reset_index(level=[0, 1], drop=True)
            )

    # calculate the cummulative metrics and average metrics
    for c in player_roll_cols:
        pg_filtered[f"{c}_cum"] = pg_filtered.groupby(["player_id", "season"])[
            c
        ].cumsum()
        pg_filtered[f"{c}_mean"] = (
            pg_filtered.groupby(["player_id", "season"])[c]
            .expanding()
            .mean()
            .reset_index(level=[0, 1], drop=True)
        )

    roll_cols = [f"{c}_roll_{w}" for c in player_roll_cols for w in [3, 5, 10]]
    cum_cols = [f"{c}_cum" for c in player_roll_cols]
    mean_cols = [f"{c}_mean" for c in player_roll_cols]

    # get the latest features (only the new roll_cols, cum_cols, and mean_cols)
    latest_features = (
        pg_filtered.sort_values(["player_id", "season", "week"])
        .groupby(["player_id", "season"])
        .last()[roll_cols + cum_cols + mean_cols]
        .reset_index()
    )

    return latest_features


# rolling features only for weeks up to current_week (last 3, 5, 10), cumulative and average stats
# specifically for current team and opposition team stats
def compute_team_features_at_week(games, current_week):
    games_filtered = games[games["week"] <= current_week].copy()

    games_filtered["home_points"] = 3 * (
        games_filtered["home_score"] > games_filtered["away_score"]
    ) + 1 * (games_filtered["home_score"] == games_filtered["away_score"])
    games_filtered["away_points"] = 3 * (
        games_filtered["away_score"] > games_filtered["home_score"]
    ) + 1 * (games_filtered["away_score"] == games_filtered["home_score"])

    home_cols = [
        "home_team_id",
        "week",
        "season",
        "home_score",
        "away_score",
        "home_xg",
        "away_xg",
        "home_points",
    ]
    away_cols = [
        "away_team_id",
        "week",
        "season",
        "away_score",
        "home_score",
        "away_xg",
        "home_xg",
        "away_points",
    ]

    home_df = games_filtered[home_cols].copy()
    home_df.columns = [
        "team_id",
        "week",
        "season",
        "goals_for",
        "goals_against",
        "xg_for",
        "xg_against",
        "points",
    ]

    away_df = games_filtered[away_cols].copy()
    away_df.columns = home_df.columns

    team_games = pd.concat([home_df, away_df], ignore_index=True).sort_values(
        ["team_id", "season", "week"]
    )

    team_metrics = ["points", "goals_for", "goals_against", "xg_for", "xg_against"]

    for c in team_metrics:
        team_games[f"{c}_cum"] = team_games.groupby(["team_id", "season"])[c].cumsum()
        team_games[f"{c}_mean"] = (
            team_games.groupby(["team_id", "season"])[c]
            .expanding()
            .mean()
            .reset_index(level=[0, 1], drop=True)
        )

    # Compute rolling metrics for last 3, 5, 10 games
    for w in [3, 5, 10]:
        for c in team_metrics:
            team_games[f"{c}_roll_{w}"] = (
                team_games.groupby(["team_id", "season"])[c]
                .rolling(w, min_periods=1)
                .mean()
                .reset_index(level=[0, 1], drop=True)
            )

    team_games["goals_for_per_game"] = team_games["goals_for_cum"] / team_games.groupby(
        ["team_id", "season"]
    ).cumcount().add(1)
    team_games["goals_against_per_game"] = team_games[
        "goals_against_cum"
    ] / team_games.groupby(["team_id", "season"]).cumcount().add(1)
    team_games["xg_for_per_game"] = team_games["xg_for_cum"] / team_games.groupby(
        ["team_id", "season"]
    ).cumcount().add(1)
    team_games["xg_against_per_game"] = team_games[
        "xg_against_cum"
    ] / team_games.groupby(["team_id", "season"]).cumcount().add(1)

    # Rolling per-game metrics
    for w in [3, 5, 10]:
        team_games[f"goals_for_per_game_roll_{w}"] = (
            team_games.groupby(["team_id", "season"])["goals_for"]
            .rolling(w, min_periods=1)
            .mean()
            .reset_index(level=[0, 1], drop=True)
        )
        team_games[f"goals_against_per_game_roll_{w}"] = (
            team_games.groupby(["team_id", "season"])["goals_against"]
            .rolling(w, min_periods=1)
            .mean()
            .reset_index(level=[0, 1], drop=True)
        )
        team_games[f"xg_for_per_game_roll_{w}"] = (
            team_games.groupby(["team_id", "season"])["xg_for"]
            .rolling(w, min_periods=1)
            .mean()
            .reset_index(level=[0, 1], drop=True)
        )
        team_games[f"xg_against_per_game_roll_{w}"] = (
            team_games.groupby(["team_id", "season"])["xg_against"]
            .rolling(w, min_periods=1)
            .mean()
            .reset_index(level=[0, 1], drop=True)
        )

    # Take only the latest game per team
    latest_features = (
        team_games.sort_values(["team_id", "season", "week"])
        .groupby(["team_id", "season"])
        .last()
        .reset_index()
    )

    return latest_features


# constructs the feature vector
def create_panel_with_team(pg, player_games, games, max_week=38):
    panel_rows = []

    for current_week in range(1, max_week + 1):
        print(f"Computing week {current_week}")
        # Rolling features up to current_week
        player_rolling = compute_rolling_features_at_week(
            player_games, games, current_week
        )
        team_rolling = compute_team_features_at_week(games, current_week)

        # Add season_start once
        player_rolling["season_start"] = (
            player_rolling["season"].str.split("-", expand=True)[0].astype(int)
        )
        team_rolling["season_start"] = (
            team_rolling["season"].str.split("-", expand=True)[0].astype(int)
        )

        # Base data for prediction week > current_week
        for prediction_week in range(current_week, max_week + 1):
            pred_base = pg[pg["target_week"] == prediction_week].copy()

            merged = pred_base.merge(
                player_rolling,
                on=["player_id", "season_start"],
                how="left",
                suffixes=("", "_player_roll"),
            )

            merged = merged.merge(
                team_rolling.add_prefix("team_"),
                left_on=["team_id", "season_start"],
                right_on=["team_team_id", "team_season_start"],
                how="left",
            )

            # Merge team rolling features for opponent team
            merged = merged.merge(
                team_rolling.add_prefix("opp_team_"),
                left_on=["opponent_team_id", "season_start"],
                right_on=["opp_team_team_id", "opp_team_season_start"],
                how="left",
            )

            # Add current_week columns
            merged["current_week"] = current_week
            merged["prediction_distance"] = merged["target_week"] - current_week
            panel_rows.append(merged)

    cols_to_drop = [
        "season_player_roll",  # if it exists from suffixes
        "team_team_id",
        "team_season_start",
        "team_week",
        "opp_team_team_id",
        "opp_team_season_start",
        "opp_team_week",
        "last_season_player_id",
        "last_season_start",
        "last_season_season",
        "last_season_team_team_id",
        "last_season_team_season",
        "last_season_opp_team_id",
        "last_season_opp_season",
        "home_team_id",
        "away_team_id",
        "season_start",
        "last_season_start_y",
        "team_season",
        "opp_team_season",
        "team_goals_for",
        "team_goals_against",
        "team_xg_for",
        "team_xg_against",
        "team_points",
        "opp_team_goals_for",
        "opp_team_goals_against",
        "opp_team_xg_for",
        "opp_team_xg_against",
        "opp_team_points",
    ]
    final_df = pd.concat(panel_rows, ignore_index=True)
    # Only drop columns that actually exist
    cols_to_drop = [col for col in cols_to_drop if col in final_df.columns]
    final_df = final_df.drop(columns=cols_to_drop)
    return final_df


# calculates the label (actual outputted fpl points)
def calculate_fpl_points(row, position):
    points = 0

    # Minutes played points
    minutes = row.get("minutes", 0)
    if minutes > 0 and minutes < 60:
        points += 1
    elif minutes >= 60:
        points += 2

    # Goals scored
    goals = row.get("goals", 0)
    if position == "GK":
        points += goals * 10
    elif position == "DEF":
        points += goals * 6
    elif position == "MID":
        points += goals * 5
    elif position == "FWD":
        points += goals * 4

    # Assists
    assists = row.get("assists", 0)
    points += assists * 3

    # Clean sheet (need to check if team conceded 0 goals)
    if minutes >= 60:
        goals_conceded = row.get("goals_conceded", None)
        if goals_conceded is not None and goals_conceded == 0:
            if position in ["GK", "DEF"]:
                points += 4
            elif position == "MID":
                points += 1

    # Goalkeeper saves (1 point per 3 saves)
    if position == "GK":
        saves = row.get("gk_saves", 0)
        points += saves // 3

        # Penalty saves (if minutes > 45)
        if minutes > 45:
            penalty_saves = row.get("penalty_saves", 0)
            points += penalty_saves * 5

    # Defensive contributions (tackles + interceptions + blocks + clearances)
    defensive_contributions = (
        row.get("tackles", 0)
        + row.get("interceptions", 0)
        + row.get("blocks", 0)
        + row.get("clearances", 0)
    )

    if position == "DEF":
        points += (defensive_contributions // 10) * 2
    elif position in ["MID", "FWD"]:
        points += (defensive_contributions // 12) * 2

    # Penalty misses (pens_att - pens_made)
    pens_att = row.get("pens_att", 0)
    pens_made = row.get("pens_made", 0)
    penalty_misses = max(0, pens_att - pens_made)
    points -= penalty_misses * 2

    # Goals conceded (for GK and DEF only)
    if position in ["GK", "DEF"]:
        goals_conceded = row.get("goals_conceded", 0)
        points -= goals_conceded // 2

    # Cards
    yellow_cards = row.get("cards_yellow", 0)
    red_cards = row.get("cards_red", 0)
    points -= yellow_cards * 1
    points -= red_cards * 3

    # Own goals
    own_goals = row.get("own_goals", 0)
    points -= own_goals * 2

    return points


# adds the fpl points, based on position to the feature vector
def add_fpl_points(player_games, players, games):
    pg = player_games.drop("position", axis=1)
    pg = pg.merge(players[["player_id", "position"]], on="player_id", how="left")

    game_info = games[
        ["match_id", "home_team_id", "away_team_id", "home_score", "away_score"]
    ].copy()

    pg = pg.merge(game_info, on="match_id", how="left")

    pg["goals_conceded"] = np.where(
        pg["team_id"] == pg["home_team_id"], pg["away_score"], pg["home_score"]
    )

    def map_position(pos):
        if pd.isna(pos):
            return "FWD"
        pos_str = str(pos).upper()
        if "GK" in pos_str:
            return "GK"
        elif any(x in pos_str for x in ["DF", "DEF", "CB", "LB", "RB", "WB"]):
            return "DEF"
        elif any(x in pos_str for x in ["FW", "FWD"]):
            return "FWD"
        else:
            return "MID"

    pg["fpl_position"] = pg["position"].apply(map_position)

    # Calculate penalty saves for goalkeepers
    opponent_pens = (
        pg.groupby("match_id")
        .apply(
            lambda x: pd.Series(
                {
                    "home_opp_pens_att": x[x["team_id"] == x["away_team_id"].iloc[0]][
                        "pens_att"
                    ].sum(),
                    "home_opp_pens_made": x[x["team_id"] == x["away_team_id"].iloc[0]][
                        "pens_made"
                    ].sum(),
                    "away_opp_pens_att": x[x["team_id"] == x["home_team_id"].iloc[0]][
                        "pens_att"
                    ].sum(),
                    "away_opp_pens_made": x[x["team_id"] == x["home_team_id"].iloc[0]][
                        "pens_made"
                    ].sum(),
                }
            )
        )
        .reset_index()
    )

    pg = pg.merge(opponent_pens, on="match_id", how="left")

    pg["penalty_saves"] = np.where(
        pg["team_id"] == pg["home_team_id"],
        pg["home_opp_pens_att"] - pg["home_opp_pens_made"],
        pg["away_opp_pens_att"] - pg["away_opp_pens_made"],
    )

    pg["fpl_points"] = pg.apply(
        lambda row: calculate_fpl_points(row, row["fpl_position"]), axis=1
    )

    return player_games.merge(
        pg[["player_id", "match_id", "fpl_points"]],
        on=["player_id", "match_id"],
        how="left",
    )


## calls functions sequentially to construct feature dataset, and outputs to features.csv
def main():
    print("Loading data...")
    games, player_games, player_season, team_seasons, players = load_data()
    print("Adding fpl points...")
    player_games = add_fpl_points(player_games, players, games)
    print("Preparing base data...")
    pg = prepare_base_data(player_games, games)
    pg = add_player_info(pg, players)
    pg = add_last_season_player_stats(pg, player_season)
    pg = add_last_season_team_stats(pg, team_seasons)
    features = create_panel_with_team(pg, player_games, games)
    features.to_csv("./data/features/features.csv", index=False)


if __name__ == "__main__":
    main()
