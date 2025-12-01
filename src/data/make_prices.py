import pandas as pd

# Base URL pattern
base_url = "https://raw.githubusercontent.com/vaastav/Fantasy-Premier-League/master/data/{season}/gws/gw{gw}.csv"

seasons_config = {
    "2018-19": {"cols": ["name", "value"], "needs_name_fix": True},
    "2019-20": {"cols": ["name", "value"], "needs_name_fix": True},
    "2020-21": {"cols": ["name", "position", "team", "value"], "needs_name_fix": False},
    "2021-22": {"cols": ["name", "position", "team", "value"], "needs_name_fix": False},
    "2022-23": {"cols": ["name", "position", "team", "value"], "needs_name_fix": False},
    "2023-24": {"cols": ["name", "position", "team", "value"], "needs_name_fix": False},
    "2024-25": {"cols": ["name", "position", "team", "value"], "needs_name_fix": False},
}

for season, config in seasons_config.items():
    print(f"Processing season {season}...")
    all_gameweeks = []

    for gw in range(1, 39):
        try:
            url = base_url.format(season=season, gw=gw)
            df = pd.read_csv(url, usecols=config["cols"], encoding="ISO-8859-1")
            df["value"] = df["value"] / 10
            if config["needs_name_fix"]:
                df["name"] = df["name"].str.replace("_", " ")
            df["gameweek"] = gw
            all_gameweeks.append(df)

        except Exception as e:
            print(f"  Error loading GW{gw} for {season}: {e}")
            continue

    if all_gameweeks:
        season_df = pd.concat(all_gameweeks, ignore_index=True)
        year = season.split("-")[0]
        output_file = f"./data/prices/prices_{year}.csv"
        season_df.to_csv(output_file, index=False)
        print(f"Saved {len(all_gameweeks)} gameweeks to {output_file}")
    else:
        print(f"No data collected for {season}")

print("\nAll seasons processed!")
