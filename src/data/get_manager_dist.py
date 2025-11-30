## This script calls the Premier League FPL API to randomly sample managers and get their average weekly points
## The average weekly points are from data from this season, however given that we calculate labels for our training, validation and test years, using the current fpl rules
## we can still compare our model's performance to these stats.

import requests
import pandas as pd
import random
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm

league_id = 314
NUM_MANAGERS = 100000
MAX_WORKERS = 10
gameWeeks_played = 12
SAVE_EVERY = 500

SAVE_PATH = "data/manager_data/managers_avg_points.csv"

bootstrap = requests.get(
    "https://fantasy.premierleague.com/api/bootstrap-static/"
).json()

total_players = bootstrap["total_players"]
print(f"Total FPL players: {total_players:,}")

manager_ids = random.sample(range(1, total_players + 1), NUM_MANAGERS)

if os.path.exists(SAVE_PATH):
    existing_df = pd.read_csv(SAVE_PATH)
    saved_ids = set(existing_df["entry_id"].tolist())
    print(f"Loaded {len(existing_df):,} existing records.")
else:
    existing_df = pd.DataFrame()
    saved_ids = set()

manager_ids = [mid for mid in manager_ids if mid not in saved_ids]
print(f"Remaining managers to process: {len(manager_ids):,}")


def fetch_manager(entry_id):
    url = f"https://fantasy.premierleague.com/api/entry/{entry_id}/"
    r = requests.get(url)
    if r.status_code != 200:
        return None

    data = r.json()

    league_info = next(
        (l for l in data["leagues"]["classic"] if l["id"] == league_id), None
    )
    if league_info is None:
        return None

    return {
        "entry_id": entry_id,
        "player_name": data["player_first_name"] + " " + data["player_last_name"],
        "entry_name": data["name"],
        "overall_points": data["summary_overall_points"],
        "overall_rank": data["summary_overall_rank"],
        "league_points": league_info["entry_last_rank"],
        "league_rank": league_info["rank"],
    }


results_batch = []
processed = 0

with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
    futures = {executor.submit(fetch_manager, mid): mid for mid in manager_ids}

    for future in tqdm(
        as_completed(futures), total=len(futures), desc="Fetching managers"
    ):
        item = future.result()
        if item:
            results_batch.append(item)

        if len(results_batch) >= SAVE_EVERY:
            batch_df = pd.DataFrame(results_batch)

            combined_df = pd.concat([existing_df, batch_df]).drop_duplicates("entry_id")

            combined_df["avg_points_per_game"] = (
                combined_df["overall_points"] / gameWeeks_played
            )
            combined_df.to_csv(SAVE_PATH, index=False)

            print(f"Saved batch. Total saved: {len(combined_df):,}")

            existing_df = combined_df
            results_batch = []


if results_batch:
    batch_df = pd.DataFrame(results_batch)
    combined_df = pd.concat([existing_df, batch_df]).drop_duplicates("entry_id")
    combined_df["avg_points_per_game"] = (
        combined_df["overall_points"] / gameWeeks_played
    )
    combined_df.to_csv(SAVE_PATH, index=False)
    print(f"Final save. Total saved: {len(combined_df):,}")

print("Done.")
