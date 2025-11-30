##
## This file scrapes raw data from fbref.com
## There are various utlitity functions to scrape the data, and alot of tedious code
## It gets player information and stats from 2017-18 season through 2024-2025 season
## It gets team information from the 2017-18 season through 2024-2025 season
##      for any team that any play who player who played on a prem team during those years, played for
## Turns out due to players transferring from and to various clubs across europe and the world, there are several
##      leagues and teams that get scraped from across the world
##

import pandas as pd
import time
import os
import re
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
import unicodedata
from bs4 import BeautifulSoup
import traceback


def get_cell_by_stat(row, stat_name):
    try:
        cell = row.find_element(By.CSS_SELECTOR, f"td[data-stat='{stat_name}']")
        return cell
    except:
        return None


def get_int(cell):
    if cell is None:
        return 0
    text = cell.text.strip()
    if not text:
        return 0
    text = text.replace(",", "")
    return int(text or 0)


def get_float(cell):
    if cell is None:
        return 0.0
    text = cell.text.strip()
    if not text:
        return 0.0
    text = text.replace(",", "")
    return float(text or 0.0)


def get_text(cell):
    if cell is None:
        return ""
    return cell.text.strip()


def get_href(cell):
    if cell is None:
        return ""
    return cell.get_attribute("href") if cell.get_attribute("href") else ""


def scrape_matches(url, output_csv):
    options = webdriver.ChromeOptions()
    options.add_argument("--headless")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
    )
    driver = webdriver.Chrome(options=options)

    driver.get(url)
    WebDriverWait(driver, 20).until(
        EC.presence_of_all_elements_located(
            (By.CSS_SELECTOR, "table.stats_table tbody tr")
        )
    )
    time.sleep(3)

    matches = []
    rows = driver.find_elements(By.CSS_SELECTOR, "table.stats_table tbody tr")

    for row in rows:
        if (
            "hidden" in row.get_attribute("class")
            or "spacer" in row.get_attribute("class")
            or "thead" in row.get_attribute("class")
        ):
            continue

        gameweek = row.find_elements(By.TAG_NAME, "th")[0].text.strip()

        dayofweek = get_cell_by_stat(row, "dayofweek").text.strip()
        date = get_cell_by_stat(row, "date").text.strip()
        print(date)
        start_time = get_cell_by_stat(row, "start_time").text.strip()
        home_team = get_cell_by_stat(row, "home_team").text.strip()
        home_xg = (
            get_cell_by_stat(row, "home_xg").text.strip()
            if get_cell_by_stat(row, "home_xg")
            else ""
        )

        score_cell = get_cell_by_stat(row, "score").find_element(By.TAG_NAME, "a")
        score_text = score_cell.text.strip()
        home_score, away_score = score_text.split("–")
        match_link = score_cell.get_attribute("href")

        away_xg = (
            get_cell_by_stat(row, "away_xg").text.strip()
            if get_cell_by_stat(row, "away_xg")
            else ""
        )

        away_team = get_cell_by_stat(row, "away_team").text.strip()
        attendance = get_cell_by_stat(row, "attendance").text.strip()
        venue = get_cell_by_stat(row, "venue").text.strip()
        referee = get_cell_by_stat(row, "referee").text.strip()

        row_data = {
            "gameweek": int(gameweek),
            "day_of_week": dayofweek,
            "date": date,
            "start_time": start_time,
            "home_team": home_team,
            "home_xg": float(home_xg) if home_xg else None,
            "home_score": int(home_score.strip()),
            "away_score": int(away_score.strip()),
            "away_xg": float(away_xg) if away_xg else None,
            "away_team": away_team,
            "attendance": (
                int(attendance.replace(",", "").strip()) if attendance else None
            ),
            "venue": venue,
            "referee": referee,
            "match_link": match_link,
        }
        matches.append(row_data)

    df = pd.DataFrame(matches)
    df.to_csv(output_csv, index=False)
    print(f"Exported {len(matches)} matches to {output_csv}")

    driver.quit()
    return df


def scrape_all_matches(start_year=2000, end_year=2024, output_folder="./data/raw"):
    for year in range(start_year, end_year + 1):
        url = f"https://fbref.com/en/comps/9/{str(year)}-{str(year+1)}/schedule/{str(year)}-{str(year+1)}-Premier-League-Scores-and-Fixtures"
        output_csv = os.path.join(
            output_folder, f"{str(year)}_{str(year+1)}_matches.csv"
        )

        scrape_matches(url, output_csv)


def scrape_single_match(url, output_csv):
    int_cols = [
        "shirtnumber",
        "minutes",
        "goals",
        "pens_made",
        "pens_att",
        "shots",
        "shots_on_target",
        "cards_yellow",
        "cards_red",
        "touches",
        "tackles",
        "interceptions",
        "blocks",
        "sca",
        "gca",
        "carries",
        "progressive_carries",
        "take_ons",
        "take_ons_won",
        "passes_completed",
        "passes",
        "passes_total_distance",
        "passes_progressive_distance",
        "passes_completed_short",
        "passes_short",
        "passes_completed_medium",
        "passes_medium",
        "passes_completed_long",
        "passes_long",
        "assists",
        "assisted_shots",
        "passes_into_final_third",
        "passes_into_penalty_area",
        "crosses_into_penalty_area",
        "progressive_passes",
        "passes_live",
        "passes_dead",
        "passes_free_kicks",
        "through_balls",
        "passes_switches",
        "crosses",
        "throw_ins",
        "corner_kicks",
        "corner_kicks_in",
        "corner_kicks_out",
        "corner_kicks_straight",
        "passes_completed",
        "passes_offsides",
        "passes_blocked",
        "tackles",
        "tackles_won",
        "tackles_def_3rd",
        "tackles_mid_3rd",
        "tackles_att_3rd",
        "challenge_tackles",
        "challenges",
        "challenges_lost",
        "blocks",
        "blocked_shots",
        "blocked_passes",
        "interceptions",
        "tackles_interceptions",
        "clearances",
        "errors",
        "touches",
        "touches_def_pen_area",
        "touches_def_3rd",
        "touches_mid_3rd",
        "touches_att_3rd",
        "touches_att_pen_area",
        "touches_live_ball",
        "take_ons",
        "take_ons_won",
        "take_ons_tackled",
        "carries",
        "carries_distance",
        "carries_progressive_distance",
        "progressive_carries",
        "carries_into_final_third",
        "carries_into_penalty_area",
        "miscontrols",
        "dispossessed",
        "passes_received",
        "progressive_passes_received",
        "cards_yellow",
        "cards_red",
        "cards_yellow_red",
        "fouls",
        "fouled",
        "offsides",
        "crosses",
        "interceptions",
        "tackles_won",
        "pens_won",
        "pens_conceded",
        "own_goals",
        "ball_recoveries",
        "aerials_won",
        "aerials_lost",
    ]
    float_cols = [
        "xg",
        "npxg",
        "xg_assist",
        "passes_pct",
        "passes_pct_short",
        "passes_pct_medium",
        "passes_pct_long",
        "xg_assist",
        "pass_xa",
        "challenge_tackles_pct",
        "take_ons_won_pct",
        "take_ons_tackled_pct",
        "aerials_won_pct",
    ]
    string_cols = ["player", "nationality", "position", "age" "team" "formation"]

    options = webdriver.ChromeOptions()
    options.add_argument("--headless")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
    )
    driver = webdriver.Chrome(options=options)

    driver.get(url)

    data = {}

    WebDriverWait(driver, 30).until(
        EC.presence_of_all_elements_located(
            (By.CSS_SELECTOR, "div.lineup table tbody tr, table.stats_table tbody tr")
        )
    )
    time.sleep(3)

    tables = driver.find_elements(
        By.CSS_SELECTOR, "div.lineup table, table.stats_table"
    )

    for table in tables:

        table_id = table.get_attribute("id")
        if table_id and table_id.split("_")[0] == "shots":
            continue
        is_lineup = False
        if table_id == "":
            is_lineup = True

        html = table.get_attribute("outerHTML")
        soup = BeautifulSoup(html, "html.parser")
        rows = soup.select("tbody tr")

        if is_lineup:
            team = soup.select("tbody tr th")[0].get_text(strip=True).split("(")
            formation = team[1].strip()[:-1]
            team = team[0].strip()

        for row in rows:
            player_dict = {}
            if is_lineup:
                if not row.find_all(["td"]):
                    continue

                player_dict["team"] = team
                player_dict["formation"] = formation

                for cell in row.find_all(["td"]):
                    a = cell.find("a")
                    if a:
                        href = a.get("href")
                        if not href.startswith("https://fbref.com"):
                            href = "https://fbref.com" + href
                        player_dict["player_href"] = href
                        player_dict["player"] = cell.get_text(strip=True)

            else:
                for cell in row.find_all(["td", "th"]):
                    stat = cell.get("data-stat")
                    if not stat:
                        continue

                    text = cell.get_text(strip=True)
                    player_dict[stat] = text

                    a = cell.find("a")
                    if a:
                        href = a.get("href")
                        if not href.startswith("https://fbref.com"):
                            href = "https://fbref.com" + href
                        player_dict[stat + "_href"] = href

            if not player_dict:
                continue

            href = player_dict.get("player_href")
            hash = href.split("/")[5]
            href = f"https://fbref.com/en/players/{hash}"
            if href not in data:
                data[href] = {}

            data[href].update(player_dict)

    for href in data:
        data[href].update(
            {
                "player_href": href
                + "/"
                + unicodedata.normalize("NFKD", data[href]["player"])
                .encode("ascii", "ignore")
                .decode()
                .replace(" ", "-")
            }
        )
    df = pd.DataFrame.from_dict(data, orient="index")
    for col in int_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)

    for col in float_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0).astype(float)

    for col in string_cols:
        if col in df.columns:
            df[col] = df[col].fillna("").astype(str)

    df.to_csv(output_csv, index=False)
    print(f"Exported match to {output_csv}")
    driver.quit()
    return df


def scrape_all_single_matches(
    start_year=2017,
    end_year=2024,
    start_week=1,
    start_match=1,
    link_data_folder="./data/raw/season_matches",
    output_folder="./data/raw/single_matches",
):
    for year in range(start_year, end_year + 1):
        if not os.path.isdir(os.path.join(output_folder, f"{year}_{year+1}_matches")):
            os.mkdir(os.path.join(output_folder, f"{year}_{year+1}_matches"))
        df = pd.read_csv(os.path.join(link_data_folder, f"{year}_{year+1}_matches.csv"))
        for i in range(start_week if year == start_year else 1, 39):
            if not os.path.isdir(
                os.path.join(output_folder, f"{year}_{year+1}_matches", f"week_{i}")
            ):
                os.mkdir(
                    os.path.join(output_folder, f"{year}_{year+1}_matches", f"week_{i}")
                )
            matches = df[df["gameweek"] == i]["match_link"].to_list()
            for match, j in zip(
                matches,
                range(
                    start_match if year == start_year and i == start_week else 1,
                    len(matches) + 1,
                ),
            ):
                scrape_single_match(
                    match,
                    os.path.join(
                        output_folder,
                        f"{year}_{year+1}_matches",
                        f"week_{i}",
                        f"match_{j}.csv",
                    ),
                )


def scrape_all_single_matches_no_stop(
    start_year=2017,
    end_year=2024,
    link_data_folder="./data/raw/season_matches",
    output_folder="./data/raw/single_matches",
):
    def detect_progress():
        if not os.path.exists(output_folder):
            return None

        seasons = [
            d for d in os.listdir(output_folder) if re.match(r"\d{4}_\d{4}_matches", d)
        ]
        if not seasons:
            return None

        season = sorted(seasons)[-1]
        year = int(season.split("_")[0])
        season_path = os.path.join(output_folder, season)

        weeks = [d for d in os.listdir(season_path) if re.match(r"week_\d+", d)]
        if not weeks:
            return (year, 1, 1)

        week = sorted(weeks, key=lambda x: int(x.split("_")[1]))[-1]
        week_num = int(week.split("_")[1])
        week_path = os.path.join(season_path, week)

        matches = [f for f in os.listdir(week_path) if re.match(r"match_\d+\.csv", f)]
        if not matches:
            return (year, week_num, 1)

        match = sorted(matches, key=lambda x: int(x.split("_")[1].split(".")[0]))[-1]
        match_num = int(match.split("_")[1].split(".")[0])

        return (year, week_num, match_num)

    while True:
        try:
            progress = detect_progress()

            if progress is None:
                y = start_year
                w = 1
                m = 1
            else:
                y, w, m = progress
                if y > end_year:
                    print("All seasons done.")
                    return

            print(f"Resuming at: {y}/{y+1} – Week {w} – Match {m}")

            for year in range(y, end_year + 1):
                season_path = os.path.join(output_folder, f"{year}_{year+1}_matches")
                os.makedirs(season_path, exist_ok=True)

                df = pd.read_csv(
                    os.path.join(link_data_folder, f"{year}_{year+1}_matches.csv")
                )

                for week in range(w if year == y else 1, 39):
                    week_path = os.path.join(season_path, f"week_{week}")
                    os.makedirs(week_path, exist_ok=True)

                    matches = df[df["gameweek"] == week]["match_link"].to_list()

                    start_m = m if (year == y and week == w) else 1

                    for j, match in enumerate(matches[start_m - 1 :], start=start_m):
                        out = os.path.join(week_path, f"match_{j}.csv")
                        scrape_single_match(match, out)

            print("Scraping complete.")
            return

        except TimeoutException:
            print("Timeout — restarting...")
            continue

        except Exception as e:
            print(f"Error: {e} — restarting...")
            continue


def scrape_player_stats(url, output_csv):
    options = webdriver.ChromeOptions()
    options.add_argument("--headless")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
    )
    driver = webdriver.Chrome(options=options)

    driver.get(url)
    data = {}

    WebDriverWait(driver, 20).until(
        EC.presence_of_all_elements_located(
            (By.CSS_SELECTOR, "table.stats_table tbody tr")
        )
    )
    time.sleep(3)

    data = {}

    int_cols = [
        "age",
        "games",
        "games_starts",
        "minutes",
        "assists",
        "goals_assists",
        "goals_pens",
        "pens_made",
        "pens_att",
        "cards_yellow",
        "cards_red",
        "progressive_carries",
        "progressive_passes",
        "progressive_passes_received",
        # Shooting
        "goals",
        "shots",
        "shots_on_target",
        "shots_free_kicks",
        # Passing
        "passes_completed",
        "passes",
        "passes_completed_short",
        "passes_short",
        "passes_completed_medium",
        "passes_medium",
        "passes_completed_long",
        "passes_long",
        "assisted_shots",
        "passes_into_final_third",
        "passes_into_penalty_area",
        "crosses_into_penalty_area",
        # Passing Types
        "passes_live",
        "passes_dead",
        "passes_free_kicks",
        "through_balls",
        "passes_switches",
        "crosses",
        "throw_ins",
        "corner_kicks",
        "corner_kicks_in",
        "corner_kicks_out",
        "corner_kicks_straight",
        "passes_offsides",
        "passes_blocked",
        # GCA
        "sca",
        "sca_passes_live",
        "sca_passes_dead",
        "sca_take_ons",
        "sca_shots",
        "sca_fouled",
        "sca_defense",
        "gca",
        "gca_passes_live",
        "gca_passes_dead",
        "gca_take_ons",
        "gca_shots",
        "gca_fouled",
        "gca_defense",
        # Defense
        "tackles",
        "tackles_won",
        "tackles_def_3rd",
        "tackles_mid_3rd",
        "tackles_att_3rd",
        "challenge_tackles",
        "challenges",
        "challenges_lost",
        "blocks",
        "blocked_shots",
        "blocked_passes",
        "interceptions",
        "tackles_interceptions",
        "clearances",
        "errors",
        # Possession
        "touches",
        "touches_def_pen_area",
        "touches_def_3rd",
        "touches_mid_3rd",
        "touches_att_3rd",
        "touches_att_pen_area",
        "touches_live_ball",
        "take_ons",
        "take_ons_won",
        "take_ons_tackled",
        "carries",
        "carries_into_final_third",
        "carries_into_penalty_area",
        "miscontrols",
        "dispossessed",
        "passes_received",
        "progressive_passes_received",
        "games",
        "minutes",
        "games_starts",
        "games_complete",
        "games_subs",
        "unused_subs",
        "on_goals_for",
        "on_goals_against",
        # Misc
        "cards_yellow_red",
        "fouls",
        "fouled",
        "offsides",
        "crosses",
        "pens_won",
        "pens_conceded",
        "own_goals",
        "ball_recoveries",
        "aerials_won",
        "aerials_lost",
        "dom_lg_games",
        "dom_lg_minutes",
        "dom_lg_goals",
        "dom_lg_assists",
        "dom_cup_games",
        "dom_cup_minutes",
        "dom_cup_goals",
        "dom_cup_assists",
        "intl_cup_games",
        "intl_cup_minutes",
        "intl_cup_goals",
        "intl_cup_assists",
        "all_games",
        "all_minutes",
        "all_goals",
        "all_assists",
        # Keeper
        "gk_games",
        "gk_games_starts",
        "gk_minutes",
        "gk_goals_against",
        "gk_shots_on_target_against",
        "gk_saves",
        "gk_wins",
        "gk_ties",
        "gk_losses",
        "gk_clean_sheets",
        "gk_pens_att",
        "gk_pens_allowed",
        "gk_pens_saved",
        "gk_pens_missed",
        "gk_goals_against",
        "gk_pens_allowed",
        "gk_free_kick_goals_against",
        "gk_corner_kick_goals_against",
        "gk_own_goals_against",
        "gk_passes_completed_launched",
        "gk_passes_launched",
        "gk_passes",
        "gk_passes_throws",
        "gk_goal_kicks",
        "gk_crosses",
        "gk_crosses_stopped",
        "gk_def_actions_outside_pen_area",
    ]
    float_cols = [
        "minutes_90s",
        "xg",
        "npxg",
        "xg_assist",
        "npxg_assist",
        "goals_per90",
        "assists_per90",
        "goals_assists_per90",
        "goals_pens_per90",
        "goals_assists_pens_per90",
        "xg_per90",
        "xg_assist_per90",
        "xg_xg_assist_per90",
        "npxg_per90",
        "npxg_xg_assist_per90",
        "shots_per90",
        "shots_on_target_per90",
        "goals_per_shot",
        "goals_per_shot_on_target",
        "average_shot_distance",
        "xg_net",
        "npxg_net",
        "npxg_per_shot",
        # Passing
        "passes_pct",
        "passes_total_distance",
        "passes_progressive_distance",
        "pass_xa",
        "xg_assist_net",
        "sca_per90",
        "gca_per90",
        "challenge_tackles_pct",
        # Possession
        "take_ons_won_pct",
        "take_ons_tackled_pct",
        "carries_distance",
        "carries_progressive_distance",
        "minutes_per_game",
        "minutes_pct",
        "minutes_per_start",
        "minutes_per_sub",
        "points_per_game",
        "plus_minus",
        "plus_minus_per90",
        "plus_minus_wowy",
        "on_xg_for",
        "on_xg_against",
        "xg_plus_minus",
        "xg_plus_minus_per90",
        "xg_plus_minus_wowy",
        # Misc
        "aerials_won_pct",
        "gk_pens_save_pct",
        "minutes_90s",
        "gk_goals_against_per90",
        "gk_save_pct",
        "gk_clean_sheets_pct",
        "shots_on_target_pct",
        "passes_pct",
        "passes_pct_short",
        "passes_pct_medium",
        "passes_pct_long",
        "minutes_90s",
        "gk_psxg",
        "gk_psnpxg_per_shot_on_target_against",
        "gk_psxg_net",
        "gk_psxg_net_per90",
        "gk_passes_pct_launched",
        "gk_pct_passes_launched",
        "gk_passes_length_avg",
        "gk_pct_goal_kicks_launched",
        "gk_goal_kick_length_avg",
        "gk_crosses_stopped_pct",
        "gk_def_actions_outside_pen_area_per90",
        "gk_avg_distance_def_actions",
    ]
    string_cols = [
        "year_id",
        "weekly_wages",
        "annual_wages",
        "team_href",
        "country_href",
    ]
    exclude_cols = ["matches", "notes"]
    tables = driver.find_elements(By.CSS_SELECTOR, "table.stats_table")

    for table in tables:
        id = table.get_attribute("id")
        if "scout_summary" in id:
            continue
        if "similar" in id:
            continue
        if "last_5_matchlogs" in id:
            continue

        print(id)
        html = table.get_attribute("outerHTML")
        soup = BeautifulSoup(html, "html.parser")
        rows = soup.select("tbody tr")

        for row in rows:
            if row.get("class"):
                if "spacer" in row.get("class"):
                    continue
            season_dict = {}
            season = row.find_all(["th"])[0].get_text(strip=True)
            for cell in row.find_all(["td"]):
                stat = cell.get("data-stat")
                if not stat:
                    continue
                if stat in exclude_cols:
                    continue
                text = cell.get_text(strip=True)
                season_dict[stat] = text

                a = cell.find("a")
                if a:
                    href = a.get("href")
                    if not href.startswith("https://fbref.com"):
                        href = "https://fbref.com" + href
                    season_dict[stat + "_href"] = href

            if not season_dict:
                continue

            if season not in data:
                data[season] = {"player_href": url, "season": season}

            data[season].update(season_dict)

    df = pd.DataFrame.from_dict(data, orient="index")
    for col in int_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)

    for col in float_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0).astype(float)

    for col in string_cols:
        if col in df.columns:
            df[col] = df[col].fillna("").astype(str)

    df.to_csv(output_csv, index=False)
    print(f"Exported match to {output_csv}")
    driver.quit()
    return df


def scrape_player_info(url, output_csv):
    options = webdriver.ChromeOptions()
    options.add_argument("--headless")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
    )
    driver = webdriver.Chrome(options=options)

    driver.get(url)
    player = {"player_href": url}

    WebDriverWait(driver, 20).until(
        EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div#info h1+p"))
    )
    time.sleep(3)

    info = driver.find_element(By.CSS_SELECTOR, "div#info")
    html = info.get_attribute("outerHTML")
    soup = BeautifulSoup(html, "html.parser")
    # Name
    h1 = soup.find("h1")
    player["name"] = h1.get_text(strip=True) if h1 else ""

    for tag in soup.find_all(["p", "span"]):
        text = tag.get_text(" ", strip=True)

        # POSITION
        if "Position:" in text:
            m = re.search(r"Position:\s*(.*)", text)
            if m:
                player["position"] = m.group(1)

        # FOOTED
        if "Footed:" in text:
            m = re.search(r"Footed:\s*(.*)", text)
            if m:
                player["footed"] = m.group(1)

        # HEIGHT
        if "cm" in text and "height_cm" not in player:
            m = re.search(r"(\d{2,3})\s*cm", text)
            if m:
                player["height_cm"] = m.group(1)

        # WEIGHT
        if "kg" in text and "weight_kg" not in player:
            m = re.search(r"(\d{2,3})\s*kg", text)
            if m:
                player["weight_kg"] = m.group(1)

        # BORN / DOB
        if "Born:" in text and "dob" not in player:
            # Check for span with id="necro-birth"
            dob_span = tag.find_next("span", {"id": "necro-birth"})
            if dob_span:
                player["dob"] = dob_span.get_text(strip=True)
                # Place of birth might be next span
                place_span = dob_span.find_next_sibling("span")
                if place_span:
                    player["birth_place"] = place_span.get_text(strip=True)

        # NATIONAL TEAM
        if "National Team:" in text and "national_team" not in player:
            a_tag = tag.find_next("a")
            if a_tag:
                player["national_team"] = a_tag.get_text(strip=True)

        # YOUTH NATIONAL TEAM
        if "Youth National Team:" in text and "youth_national_team" not in player:
            a_tag = tag.find_next("a")
            if a_tag:
                player["youth_national_team"] = a_tag.get_text(strip=True)

        # INSTAGRAM
        if "Instagram:" in text and "instagram" not in player:
            a_tag = tag.find_next("a")
            if a_tag:
                player["instagram"] = a_tag.get("href")

    df = pd.DataFrame([player])
    df.to_csv(output_csv, index=False)


def scrape_all_players(
    start_year=2017,
    end_year=2024,
    start_week=1,
    start_match=1,
    link_data_folder="./data/raw/single_matches",
    output_folder="./data/raw/players",
    max_retries=3,
    failed_output_file="./data/raw/players/players_not_working.txt",
):
    os.makedirs(os.path.join(output_folder, "player_stats"), exist_ok=True)
    os.makedirs(os.path.join(output_folder, "player_info"), exist_ok=True)

    failed_hrefs = set()
    if os.path.isfile(failed_output_file):
        with open(failed_output_file, "r") as f:
            for line in f:
                if ":" in line:
                    href = line.split(":", 1)[1].strip()
                    failed_hrefs.add(href)

    print(f"Loaded {len(failed_hrefs)} failed players. Will skip them.")

    for year in range(start_year, end_year + 1):
        for i in range(start_week if year == start_year else 1, 39):
            print(f"Year: {year}, Week: {i}")

            for j in range(
                start_match if i == start_week and year == start_year else 1, 11
            ):

                match_file = os.path.join(
                    link_data_folder,
                    f"{year}_{year+1}_matches",
                    f"week_{i}",
                    f"match_{j}.csv",
                )

                if not os.path.isfile(match_file):
                    print(f"Missing match file: {match_file}, skipping")
                    continue

                df = pd.read_csv(match_file)
                hrefs = df["player_href"].to_list()

                for href in hrefs:

                    if href in failed_hrefs:
                        print(f"Skipping failed player: {href}")
                        continue

                    hash_name = "_".join(href.split("/")[-2:])

                    def try_scrape(func, out_file):
                        for attempt in range(1, max_retries + 1):
                            try:
                                func(href, out_file)
                                return True
                            except Exception as e:
                                print(
                                    f"[{attempt}/{max_retries}] Failed {func.__name__} for {href}: {e}"
                                )
                                traceback.print_exc()
                                time.sleep(3)
                        return False

                    info_file = os.path.join(
                        output_folder, "player_info", f"{hash_name}.csv"
                    )
                    stats_file = os.path.join(
                        output_folder, "player_stats", f"{hash_name}.csv"
                    )

                    if not os.path.isfile(info_file):
                        ok = try_scrape(scrape_player_info, info_file)
                        if not ok:
                            with open(failed_output_file, "a") as f:
                                f.write(f"INFO_FAILED: {href}\n")
                            failed_hrefs.add(href)
                            continue

                    if not os.path.isfile(stats_file):
                        ok = try_scrape(scrape_player_stats, stats_file)
                        if not ok:
                            with open(failed_output_file, "a") as f:
                                f.write(f"STATS_FAILED: {href}\n")
                            failed_hrefs.add(href)
                            continue
                    else:
                        print(f"Player {hash_name} already scraped.")


def get_league_from_team(team_url):
    options = webdriver.ChromeOptions()
    options.add_argument("--headless")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
    )
    driver = webdriver.Chrome(options=options)

    driver.get(team_url)

    WebDriverWait(driver, 20).until(
        EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div#info a"))
    )
    time.sleep(3)
    p_els = driver.find_elements(
        By.CSS_SELECTOR, "div#info div[data-template='Partials/Teams/Summary'] p"
    )
    league_href = None
    for p in p_els:
        strong_el = p.find_element(By.CSS_SELECTOR, "strong")
        if strong_el:
            strong_text = strong_el.text.strip()
        else:
            strong_text = ""

        if strong_text == "Record:":
            href_el = p.find_element(By.CSS_SELECTOR, "a")
            if href_el:
                href_text = href_el.get_attribute("href").strip()
                if href_text.startswith("/en/comps") or href_text.startswith(
                    "https://fbref.com/en/comps"
                ):
                    league_href = href_text
                    break

    if league_href:
        if not league_href.startswith("https://fbref.com/"):
            league_href = "https://fbref.com/" + league_href

        link = league_href.split("/")
        index = 3
        if link[-3] == "comps":
            index = 2
        link = "/".join(link[-index:])
        return "https://fbref.com/en/comps/" + link
    return None


def get_leagues(
    start_year=2017,
    end_year=2024,
    player_data_folder="./data/raw/players/player_stats",
    output_folder="./data/raw/leagues/leagues",
    failed_file="./data/raw/leagues/league_failed_to_get.txt",
):
    leagues_checked = set()
    teams_checked = set()
    for league_file in os.listdir(output_folder):
        df = pd.read_csv(os.path.join(output_folder, league_file))
        leagues_checked.add(
            "_".join(df["league_href"].head(1).values[0].split("/")[5:7])
        )
        for team_href in df["team_href"]:
            teams_checked.add(team_href)

    os.makedirs(output_folder, exist_ok=True)
    os.makedirs(os.path.dirname(failed_file), exist_ok=True)

    for player_file in os.listdir(player_data_folder):
        df = pd.read_csv(os.path.join(player_data_folder, player_file))

        df = df[
            (df["season"].str[:4].astype(int) >= start_year)
            & (df["season"].str[:4].astype(int) <= end_year)
        ]
        for team_href in df["team_href"]:
            success = False
            league_hash = "_".join(team_href.split("/")[6:8][::-1]).replace("c", "")
            if league_hash in leagues_checked or team_href in teams_checked:
                print(f"Team already checked: {team_href}")
                print(f"League already checked: {league_hash}")
                success = True
                continue

            for attempt in range(3):
                try:
                    league = get_league_from_team(team_href)
                    if league:
                        print(f"Got League URL: {league}")
                    league_df = get_league_stats(
                        league,
                        os.path.join(
                            output_folder, f'{"_".join(league.split("/")[-3:])}.csv'
                        ),
                    )
                    if not league_df.empty:
                        league_hash = "_".join(league.split("/")[5:7])
                        leagues_checked.add(league_hash)
                        for team_href in league_df["team_href"]:
                            teams_checked.add(team_href)

                        print(f"Checked team: {team_href}")
                        print(f"Got league: {league}")
                        success = True
                        break
                except Exception as e:
                    print(f"Error fetching league for {team_href}: {e}")
                    if attempt < 2:
                        print(f"Retrying {team_href} (attempt {attempt+2}/3)...")
                        time.sleep(1)

            if not success:
                print(f"Failed to get league for team {team_href} after 3 attempts")
                with open(failed_file, "a") as f:
                    f.write(f"{team_href}\n")


def get_league_stats(league_url, output_csv):
    int_cols = [
        "games",
        "wins",
        "ties",
        "losses",
        "goals_for",
        "goals_against",
        "goal_diff",  # "+52" → int
        "points",
        "attendance_per_g",
        "players_used",
        "gk_players_used",
        "games",
        "games_starts",
        "minutes",  # "3,420"
        "goals",
        "assists",
        "goals_assists",
        "goals_pens",
        "pens_made",
        "pens_att",
        "cards_yellow",
        "cards_red",
        "progressive_carries",
        "progressive_passes",
        "gk_games",
        "gk_games_starts",
        "gk_minutes",  # "3,420"
        "gk_goals_against",
        "gk_shots_on_target_against",
        "gk_saves",
        "gk_wins",
        "gk_ties",
        "gk_losses",
        "gk_clean_sheets",
        "gk_pens_att",
        "gk_pens_allowed",
        "gk_pens_saved",
        "gk_pens_missed",
        "gk_goals_against",
        "gk_pens_allowed",
        "gk_free_kick_goals_against",
        "gk_corner_kick_goals_against",
        "gk_own_goals_against",
        "gk_passes_completed_launched",
        "gk_passes_launched",
        "gk_passes",
        "gk_passes_throws",
        "gk_goal_kicks",
        "gk_crosses",
        "gk_crosses_stopped",
        "gk_def_actions_outside_pen_area",
        "goals",
        "shots",
        "shots_on_target",
        "shots_free_kicks",
        "pens_made",
        "pens_att",
        "passes_completed",
        "passes",
        "passes_total_distance",
        "passes_progressive_distance",
        "passes_completed_short",
        "passes_short",
        "passes_completed_medium",
        "passes_medium",
        "passes_completed_long",
        "passes_long",
        "assists",
        "assisted_shots",
        "passes_into_final_third",
        "passes_into_penalty_area",
        "crosses_into_penalty_area",
        "progressive_passes",
        "passes",
        "passes_live",
        "passes_dead",
        "passes_free_kicks",
        "through_balls",
        "passes_switches",
        "crosses",
        "throw_ins",
        "corner_kicks",
        "corner_kicks_in",
        "corner_kicks_out",
        "corner_kicks_straight",
        "passes_completed",
        "passes_offsides",
        "passes_blocked",
        "sca",
        "sca_passes_live",
        "sca_passes_dead",
        "sca_take_ons",
        "sca_shots",
        "sca_fouled",
        "sca_defense",
        "gca",
        "gca_passes_live",
        "gca_passes_dead",
        "gca_take_ons",
        "gca_shots",
        "gca_fouled",
        "gca_defense",
        "tackles",
        "tackles_won",
        "tackles_def_3rd",
        "tackles_mid_3rd",
        "tackles_att_3rd",
        "challenge_tackles",
        "challenges",
        "challenges_lost",
        "blocks",
        "blocked_shots",
        "blocked_passes",
        "interceptions",
        "tackles_interceptions",
        "clearances",
        "errors",
        "touches",
        "touches_def_pen_area",
        "touches_def_3rd",
        "touches_mid_3rd",
        "touches_att_3rd",
        "touches_att_pen_area",
        "touches_live_ball",
        "take_ons",
        "take_ons_won",
        "take_ons_tackled",
        "carries",
        "carries_distance",
        "carries_progressive_distance",
        "progressive_carries",
        "carries_into_final_third",
        "carries_into_penalty_area",
        "miscontrols",
        "dispossessed",
        "passes_received",
        "progressive_passes_received",
        "games",
        "minutes",  # "3,420"
        "minutes_per_game",
        "minutes_pct",
        "games_starts",
        "minutes_per_start",
        "games_complete",
        "games_subs",
        "minutes_per_sub",
        "unused_subs",
        "on_goals_for",
        "on_goals_against",
        "cards_yellow",
        "cards_red",
        "cards_yellow_red",
        "fouls",
        "fouled",
        "offsides",
        "crosses",
        "interceptions",
        "tackles_won",
        "pens_won",
        "pens_conceded",
        "own_goals",
        "ball_recoveries",
        "aerials_won",
        "aerials_lost",
        "goals_against",
        "assists_against",
        "goals_assists_against",
        "goals_pens_against",
        "pens_made_against",
        "pens_att_against",
        "cards_yellow_against",
        "cards_red_against",
        "progressive_carries_against",
        "progressive_passes_against",
        "gk_games_against",
        "gk_games_starts_against",
        "gk_minutes_against",
        "gk_goals_against_against",
        "gk_shots_on_target_against",
        "gk_saves_against",
        "gk_wins_against",
        "gk_ties_against",
        "gk_losses_against",
        "gk_clean_sheets_against",
        "gk_pens_att_against",
        "gk_pens_allowed_against",
        "gk_pens_saved_against",
        "gk_pens_missed_against",
        "gk_goals_against_against",
        "gk_pens_allowed_against",
        "gk_free_kick_goals_against_against",
        "gk_corner_kick_goals_against_against",
        "gk_own_goals_against_against",
        "gk_passes_completed_launched_against",
        "gk_passes_launched_against",
        "gk_passes_against",
        "gk_passes_throws_against",
        "gk_goal_kicks_against",
        "gk_crosses_against",
        "gk_crosses_stopped_against",
        "gk_def_actions_outside_pen_area_against",
        "goals_against",
        "shots_against",
        "shots_on_target_against",
        "shots_free_kicks_against",
        "pens_made_against",
        "pens_att_against",
        "passes_completed_against",
        "passes_against",
        "passes_total_distance_against",
        "passes_progressive_distance_against",
        "passes_completed_short_against",
        "passes_short_against",
        "passes_completed_medium_against",
        "passes_medium_against",
        "passes_completed_long_against",
        "passes_long_against",
        "assists_against",
        "assisted_shots_against",
        "passes_into_final_third_against",
        "passes_into_penalty_area_against",
        "crosses_into_penalty_area_against",
        "progressive_passes_against",
        "passes_against",
        "passes_live_against",
        "passes_dead_against",
        "passes_free_kicks_against",
        "through_balls_against",
        "passes_switches_against",
        "crosses_against",
        "throw_ins_against",
        "corner_kicks_against",
        "corner_kicks_in_against",
        "corner_kicks_out_against",
        "corner_kicks_straight_against",
        "passes_completed_against",
        "passes_offsides_against",
        "passes_blocked_against",
        "sca_against",
        "sca_passes_live_against",
        "sca_passes_dead_against",
        "sca_take_ons_against",
        "sca_shots_against",
        "sca_fouled_against",
        "sca_defense_against",
        "gca_against",
        "gca_passes_live_against",
        "gca_passes_dead_against",
        "gca_take_ons_against",
        "gca_shots_against",
        "gca_fouled_against",
        "gca_defense_against",
        "tackles_against",
        "tackles_won_against",
        "tackles_def_3rd_against",
        "tackles_mid_3rd_against",
        "tackles_att_3rd_against",
        "challenge_tackles_against",
        "challenges_against",
        "challenges_lost_against",
        "blocks_against",
        "blocked_shots_against",
        "blocked_passes_against",
        "interceptions_against",
        "tackles_interceptions_against",
        "clearances_against",
        "errors_against",
        "touches_against",
        "touches_def_pen_area_against",
        "touches_def_3rd_against",
        "touches_mid_3rd_against",
        "touches_att_3rd_against",
        "touches_att_pen_area_against",
        "touches_live_ball_against",
        "take_ons_against",
        "take_ons_won_against",
        "take_ons_tackled_against",
        "carries_against",
        "carries_distance_against",
        "carries_progressive_distance_against",
        "progressive_carries_against",
        "carries_into_final_third_against",
        "carries_into_penalty_area_against",
        "miscontrols_against",
        "dispossessed_against",
        "passes_received_against",
        "progressive_passes_received_against",
        "games_against",
        "minutes_against",
        "minutes_per_game_against",
        "minutes_pct_against",
        "games_starts_against",
        "minutes_per_start_against",
        "games_complete_against",
        "games_subs_against",
        "minutes_per_sub_against",
        "unused_subs_against",
        "on_goals_for_against",
        "on_goals_against_against",
        "cards_yellow_against",
        "cards_red_against",
        "cards_yellow_red_against",
        "fouls_against",
        "fouled_against",
        "offsides_against",
        "crosses_against",
        "interceptions_against",
        "tackles_won_against",
        "pens_won_against",
        "pens_conceded_against",
        "own_goals_against",
        "ball_recoveries_against",
        "aerials_won_against",
        "aerials_lost_against",
    ]
    float_cols = [
        "points_avg",
        "xg_for",
        "xg_against",
        "xg_diff",  # "+40.4" → float
        "xg_diff_per90",
        "avg_age",
        "possession",
        "minutes_90s",
        "xg",
        "npxg",
        "xg_assist",
        "npxg_xg_assist",
        "goals_per90",
        "assists_per90",
        "goals_assists_per90",
        "goals_pens_per90",
        "goals_assists_pens_per90",
        "xg_per90",
        "xg_assist_per90",
        "xg_xg_assist_per90",
        "npxg_per90",
        "npxg_xg_assist_per90",
        "minutes_90s",
        "gk_goals_against_per90",
        "gk_save_pct",
        "gk_clean_sheets_pct",
        "gk_pens_save_pct",
        "minutes_90s",
        "gk_psxg",
        "gk_psnpxg_per_shot_on_target_against",
        "gk_psxg_net",
        "gk_psxg_net_per90",
        "gk_passes_pct_launched",
        "gk_pct_passes_launched",
        "gk_passes_length_avg",
        "gk_pct_goal_kicks_launched",
        "gk_goal_kick_length_avg",
        "gk_crosses_stopped_pct",
        "gk_def_actions_outside_pen_area_per90",
        "gk_avg_distance_def_actions",
        "shots_on_target_pct",
        "shots_per90",
        "shots_on_target_per90",
        "goals_per_shot",
        "goals_per_shot_on_target",
        "average_shot_distance",
        "xg",
        "npxg",
        "npxg_per_shot",
        "xg_net",
        "npxg_net",
        "passes_pct",
        "passes_pct_short",
        "passes_pct_medium",
        "passes_pct_long",
        "xg_assist",
        "pass_xa",
        "xg_assist_net",
        "sca_per90",
        "gca_per90",
        "challenge_tackles_pct",
        "possession",
        "minutes_90s",
        "take_ons_won_pct",
        "take_ons_tackled_pct",
        "avg_age",
        "minutes_90s",
        "points_per_game",
        "plus_minus_per90",
        "on_xg_for",
        "on_xg_against",
        "xg_plus_minus_per90",
        "aerials_won_pct",
        "points_avg_against",
        "avg_age_against",
        "possession_against",
        "minutes_90s_against",
        "xg_against",
        "npxg_against",
        "xg_assist_against",
        "npxg_xg_assist_against",
        "goals_per90_against",
        "assists_per90_against",
        "goals_assists_per90_against",
        "goals_pens_per90_against",
        "goals_assists_pens_per90_against",
        "xg_per90_against",
        "xg_assist_per90_against",
        "xg_xg_assist_per90_against",
        "npxg_per90_against",
        "npxg_xg_assist_per90_against",
        "minutes_90s_against",
        "gk_goals_against_per90_against",
        "gk_save_pct_against",
        "gk_clean_sheets_pct_against",
        "gk_pens_save_pct_against",
        "minutes_90s_against",
        "gk_psxg_against",
        "gk_psnpxg_per_shot_on_target_against_against",
        "gk_psxg_net_against",
        "gk_psxg_net_per90_against",
        "gk_passes_pct_launched_against",
        "gk_pct_passes_launched_against",
        "gk_passes_length_avg_against",
        "gk_pct_goal_kicks_launched_against",
        "gk_goal_kick_length_avg_against",
        "gk_crosses_stopped_pct_against",
        "gk_def_actions_outside_pen_area_per90_against",
        "gk_avg_distance_def_actions_against",
        "shots_on_target_pct_against",
        "shots_per90_against",
        "shots_on_target_per90_against",
        "goals_per_shot_against",
        "goals_per_shot_on_target_against",
        "average_shot_distance_against",
        "xg_against",
        "npxg_against",
        "npxg_per_shot_against",
        "xg_net_against",
        "npxg_net_against",
        "passes_pct_against",
        "passes_pct_short_against",
        "passes_pct_medium_against",
        "passes_pct_long_against",
        "xg_assist_against",
        "pass_xa_against",
        "xg_assist_net_against",
        "sca_per90_against",
        "gca_per90_against",
        "challenge_tackles_pct_against",
        "possession_against",
        "minutes_90s_against",
        "take_ons_won_pct_against",
        "take_ons_tackled_pct_against",
        "avg_age_against",
        "minutes_90s_against",
        "points_per_game_against",
        "plus_minus_per90_against",
        "on_xg_for_against",
        "on_xg_against_against",
        "xg_plus_minus_per90_against",
        "aerials_won_pct_against",
    ]
    str_cols = [
        "top_team_scorers",
        "top_keeper",
        "notes",
        "top_keeper_href",
        "top_team_scorers_href",
        "team",
        "team_href",
        "plus_minus",
        "xg_plus_minus",
        "plus_minus_against",
        "xg_plus_minus_against",
    ]
    options = webdriver.ChromeOptions()
    options.add_argument("--headless")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
    )
    driver = webdriver.Chrome(options=options)

    driver.get(league_url)

    data = {}

    WebDriverWait(driver, 30).until(
        EC.presence_of_all_elements_located(
            (By.CSS_SELECTOR, "div.lineup table tbody tr, table.stats_table tbody tr")
        )
    )
    time.sleep(3)
    tables = driver.find_elements(
        By.CSS_SELECTOR, "div.lineup table, table.stats_table"
    )

    for table in tables:
        id = table.get_attribute("id").strip()
        if id == "nations":
            continue
        print(id)
        is_keeper = "keeper" in id
        is_against = id.endswith("against")
        html = table.get_attribute("outerHTML")
        soup = BeautifulSoup(html, "html.parser")
        rows = soup.select("tbody tr")

        for row in rows:
            team_dict = {}
            for cell in row.find_all(["td", "th"]):
                stat = cell.get("data-stat")
                if not stat:
                    continue

                if stat == "players_used":
                    if is_keeper:
                        stat = "gk_players_used"

                if is_against:
                    stat = stat + "_against"

                text = cell.get_text(strip=True)
                team_dict[stat] = text

                a = cell.find("a")
                if a:
                    href = a.get("href")
                    if not href.startswith("https://fbref.com"):
                        href = "https://fbref.com" + href
                    team_dict[stat + "_href"] = href

            if not team_dict:
                continue

            if is_against:
                if "team_against" in team_dict:
                    team_dict.pop("team_against")
                if "players_used_against" in team_dict:
                    team_dict.pop("players_used_against")
                if "gk_players_used_against" in team_dict:
                    team_dict.pop("gk_players_used_against")
                if "minutes_against" in team_dict:
                    team_dict.pop("minutes_against")
                if "minutes_90s_against" in team_dict:
                    team_dict.pop("minutes_90s_against")
                if "games_starts_against" in team_dict:
                    team_dict.pop("games_starts_against")
                if "games_against" in team_dict:
                    team_dict.pop("games_against")
                if "team_against_href" in team_dict:
                    href = team_dict.pop("team_against_href")
                    team_dict["team_href"] = href
            href = team_dict.get("team_href")
            if href not in data:
                data[href] = {"league_href": league_url}

            data[href].update(team_dict)

    df = pd.DataFrame.from_dict(data, orient="index")
    for col in int_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)

    for col in float_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0).astype(float)

    for col in str_cols:
        if col in df.columns:
            df[col] = df[col].fillna("").astype(str)

    df.to_csv(output_csv, index=False)
    print(f"Exported match to {output_csv}")
    driver.quit()
    return df


def get_league_info(league_url, output_csv):
    options = webdriver.ChromeOptions()
    options.add_argument("--headless")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
    )
    driver = webdriver.Chrome(options=options)

    driver.get(league_url)

    data = {"league_href": league_url}

    WebDriverWait(driver, 30).until(
        EC.presence_of_all_elements_located(
            (By.CSS_SELECTOR, "div#info h1, div#info p")
        )
    )
    time.sleep(3)

    div = driver.find_element(By.CSS_SELECTOR, "div#info")
    html = div.get_attribute("outerHTML")
    soup = BeautifulSoup(html, "html.parser")
    h1 = soup.select("h1")[0]
    name = " ".join(h1.get_text(strip=True).split(" ")[1:-1])
    data["name"] = name
    ps = soup.select("p")
    for p in ps:
        strong = p.find("strong")
        if not strong:
            continue

        label = strong.get_text(strip=True)

        if label == "Governing Country":
            country = p.select("a")[0].get_text(strip=True)

        if label == "Level":
            text = p.get_text(strip=True)
            level = int(re.search(r"\d+", text).group())

    data["country"] = country
    data["level"] = level

    df = pd.DataFrame([data])
    df.to_csv(output_csv, index=False)
    return df


def get_all_league_info(
    league_stats_folder="./data/raw/leagues/league_stats",
    league_info_folder="./data/raw/leagues/league_info",
    failed_file="./data/raw/leagues/leagues_failed_to_get_info.txt",
):
    os.makedirs(league_info_folder, exist_ok=True)
    leagues_checked = set()
    for file in os.listdir(league_info_folder):
        df = pd.read_csv(os.path.join(league_info_folder, file))
        leagues_checked.add(df["league_href"].head(1)[0])

    for file in os.listdir(league_stats_folder):
        df = pd.read_csv(os.path.join(league_stats_folder, file))
        league_href = df["league_href"].head(1)[0]
        success = False
        for attempt in range(3):
            try:
                if league_href in leagues_checked:
                    print(f"Already checked league {league_href}")
                    success = True
                    break

                league_df = get_league_info(
                    league_href, os.path.join(league_info_folder, file)
                )
                if not league_df.empty:
                    leagues_checked.add(league_href)
                    success = True
                    print(f"Added {league_href}")
                    break

            except Exception as e:
                print(f"Error fetching league {league_href}: {e}")
                if attempt < 2:
                    print(f"Retrying {league_href} (attempt {attempt+2}/3)...")
                    time.sleep(1)
        if not success:
            print(f"Failed to get league {league_href} after 3 attempts")
            with open(failed_file, "a") as f:
                f.write(f"{league_href}\n")


def fix_player_info(
    root_dir="./data/raw/players/player_info",
    failed_file="./data/raw/players/players_not_working.txt",
):
    for f in os.listdir(root_dir):
        df = pd.read_csv(os.path.join(root_dir, f))
        if "position" not in df:
            href = df["player_href"].head(1)[0]
            success = False
            for attempt in range(3):
                try:
                    scrape_player_info(href, os.path.join(root_dir, f))
                    success = True
                    break
                except Exception as e:
                    print(e)
                    print("trying_again")

            if not success:
                print(f"Failed to get player {href} after 3 attempts")
                with open(failed_file, "a") as f:
                    f.write(f"{href}\n")
            if success:
                print(f"Corrected player: {href}")


if __name__ == "__main__":
    # scrape_player_stats("https://fbref.com/en/players/71672fa0/Petr-Cech", "cech.csv")
    # scrape_single_match(
    #     "https://fbref.com/en/matches/a54e56e3/Burnley-Manchester-City-February-3-2018-Premier-League",
    #     "match.csv",
    # )
    # scrape_all_single_matches_no_stop()
    # scrape_all_players()
    # scrape_player_info(
    #     "https://fbref.com/en/players/38c7feef/Alex-Oxlade-Chamberlain",
    #     "oxlade_info.csv",
    # )
    # get_league_stats(
    #     "https://fbref.com/en/comps/9/2024-2025/2024-2025-Premier-League-Stats",
    #     "test.csv",
    # )
    # get_leagues()
    # get_all_league_info()
    fix_player_info()
