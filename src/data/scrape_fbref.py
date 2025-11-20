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
        "age",
        "minutes",
        "goals",
        "pens_made",
        "pens_att",
        "shots",
        "shots_on_target",
        "cards_yellow",
        "cards_red",
        "cards_yellow_red",
        "take_ons",
        "take_ons_won",
        "take_ons_tackled",
        "assists",
        "assisted_shots",
        "passes_completed",
        "passes",
        "passes_completed_short",
        "passes_short",
        "passes_completed_medium",
        "passes_medium",
        "passes_completed_long",
        "passes_long",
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
        "passes_offsides",
        "passes_blocked",
        "tackles",
        "tackles_won",
        "tackles_def_3rd",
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
        "carries",
        "progressive_carries",
        "carries_into_final_third",
        "carries_into_penalty_area",
        "miscontrols",
        "dispossessed",
        "passes_received",
        "progressive_passes_received",
        "fouls",
        "fouled",
        "offsides",
        "pens_won",
        "pens_conceded",
        "own_goals",
        "ball_recoveries",
        "aerials_won",
        "aerials_lost",
        # GOALKEEPER counting fields
        "gk_shots_on_target_against",
        "gk_goals_against",
        "gk_saves",
        "gk_passes_completed_launched",
        "gk_passes_launched",
        "gk_passes",
        "gk_passes_throws",
        "gk_goal_kicks",
        "gk_crosses",
        "gk_crosses_stopped",
    ]

    float_cols = [
        "passes_pct",
        "passes_pct_short",
        "passes_pct_medium",
        "passes_pct_long",
        "xg",
        "npxg",
        "xg_assist",
        "pass_xa",
        "sca",
        "gca",
        "take_ons_won_pct",
        "take_ons_tackled_pct",
        "carries_distance",
        "carries_progressive_distance",
        "passes_total_distance",
        "passes_progressive_distance",
        "aerials_won_pct",
        # GK percentage and distance fields
        "gk_save_pct",
        "gk_psxg",
        "gk_passes_pct_launched",
        "gk_pct_passes_launched",
        "gk_passes_length_avg",
        "gk_pct_goal_kicks_launched",
        "gk_goal_kick_length_avg",
        "gk_crosses_stopped_pct",
        "gk_def_actions_outside_pen_area",
        "gk_avg_distance_def_actions",
        # Percentages from defensive
        "challenge_tackles_pct",
    ]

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
            (By.CSS_SELECTOR, "div.lineup table tbody tr")
        )
    )
    time.sleep(3)

    lineup_tables = driver.find_elements(By.CSS_SELECTOR, "div.lineup table")
    for table in lineup_tables:
        team = " ".join(
            table.find_element(By.CSS_SELECTOR, "tbody th").text.strip().split(" ")[:-1]
        )
        players = table.find_elements(By.CSS_SELECTOR, "tbody td a")
        for player in players:
            name = player.text.strip()
            href = player.get_attribute("href")
            if not href.startswith("https://fbref.com"):
                href = "https://fbref.com" + href
            parts = href.split("/")
            href = f"https://fbref.com/en/players/{parts[5]}"
            data[href] = {
                "match_href": url,
                "name": name,
                "team": team,
                "href": href,
            }

    WebDriverWait(driver, 20).until(
        EC.presence_of_all_elements_located(
            (By.CSS_SELECTOR, "table.stats_table tbody tr")
        )
    )
    time.sleep(3)
    tables = driver.find_elements(By.CSS_SELECTOR, "table.stats_table")
    for table in tables:
        if table.get_attribute("id").split("_")[0] == "shots":
            continue

        print(table.get_attribute("id"))
        is_keeper = table.get_attribute("id").split("_")[0] == "keeper"
        table_type = table.get_attribute("id").split("_")[-1]

        rows = table.find_elements(By.CSS_SELECTOR, "tbody tr")

        for row in rows:

            name_el = row.find_element(By.CSS_SELECTOR, "th[data-stat='player'] a")
            href = name_el.get_attribute("href")
            if not href.startswith("https://fbref.com"):
                href = "https://fbref.com" + href
            parts = href.split("/")
            href = f"https://fbref.com/en/players/{parts[5]}"
            player = data[href]
            if is_keeper:
                player.update(
                    {
                        "gk_shots_on_target_against": get_cell_by_stat(
                            row, "gk_shots_on_target_against"
                        ).text.strip(),
                        "gk_goals_against": get_cell_by_stat(
                            row, "gk_goals_against"
                        ).text.strip(),
                        "gk_saves": get_cell_by_stat(row, "gk_saves").text.strip(),
                        "gk_save_pct": get_cell_by_stat(
                            row, "gk_save_pct"
                        ).text.strip(),
                        "gk_psxg": get_cell_by_stat(row, "gk_psxg").text.strip(),
                        "gk_passes_completed_launched": get_cell_by_stat(
                            row, "gk_passes_completed_launched"
                        ).text.strip(),
                        "gk_passes_launched": get_cell_by_stat(
                            row, "gk_passes_launched"
                        ).text.strip(),
                        "gk_passes_pct_launched": get_cell_by_stat(
                            row, "gk_passes_pct_launched"
                        ).text.strip(),
                        "gk_passes": get_cell_by_stat(row, "gk_passes").text.strip(),
                        "gk_passes_throws": get_cell_by_stat(
                            row, "gk_passes_throws"
                        ).text.strip(),
                        "gk_pct_passes_launched": get_cell_by_stat(
                            row, "gk_pct_passes_launched"
                        ).text.strip(),
                        "gk_passes_length_avg": get_cell_by_stat(
                            row, "gk_passes_length_avg"
                        ).text.strip(),
                        "gk_goal_kicks": get_cell_by_stat(
                            row, "gk_goal_kicks"
                        ).text.strip(),
                        "gk_pct_goal_kicks_launched": get_cell_by_stat(
                            row, "gk_pct_goal_kicks_launched"
                        ).text.strip(),
                        "gk_goal_kick_length_avg": get_cell_by_stat(
                            row, "gk_goal_kick_length_avg"
                        ).text.strip(),
                        "gk_crosses": get_cell_by_stat(row, "gk_crosses"),
                        "gk_crosses_stopped": get_cell_by_stat(
                            row, "gk_crosses_stopped"
                        ).text.strip(),
                        "gk_crosses_stopped_pct": get_cell_by_stat(
                            row, "gk_crosses_stopped_pct"
                        ).text.strip(),
                        "gk_def_actions_outside_pen_area": get_cell_by_stat(
                            row, "gk_def_actions_outside_pen_area"
                        ).text.strip(),
                        "gk_avg_distance_def_actions": get_cell_by_stat(
                            row, "gk_avg_distance_def_actions"
                        ).text.strip(),
                    }
                )

            else:
                if table_type == "summary":
                    player.update(
                        {
                            "shirtnumber": get_cell_by_stat(
                                row, "shirtnumber"
                            ).text.strip(),
                            "nationality": get_cell_by_stat(
                                row, "nationality"
                            ).text.strip(),
                            "positions": get_cell_by_stat(row, "position")
                            .text.strip()
                            .split(","),
                            "age": get_cell_by_stat(row, "age").text.strip(),
                            "minutes": get_cell_by_stat(row, "minutes").text.strip(),
                            "goals": get_cell_by_stat(row, "goals").text.strip(),
                            "pens_made": get_cell_by_stat(
                                row, "pens_made"
                            ).text.strip(),
                            "pens_att": get_cell_by_stat(row, "pens_att").text.strip(),
                            "shots": get_cell_by_stat(row, "shots").text.strip(),
                            "shots_on_target": get_cell_by_stat(
                                row, "shots_on_target"
                            ).text.strip(),
                            "xg": get_cell_by_stat(row, "xg").text.strip(),
                            "npxg": get_cell_by_stat(row, "npxg").text.strip(),
                            "sca": get_cell_by_stat(row, "sca").text.strip(),
                            "gca": get_cell_by_stat(row, "gca").text.strip(),
                        }
                    )

                elif table_type == "passing":
                    player.update(
                        {
                            "passes_completed": get_cell_by_stat(
                                row, "passes_completed"
                            ).text.strip(),
                            "passes": get_cell_by_stat(row, "passes").text.strip(),
                            "passes_pct": get_cell_by_stat(
                                row, "passes_pct"
                            ).text.strip(),
                            "passes_total_distance": get_cell_by_stat(
                                row, "passes_total_distance"
                            ).text.strip(),
                            "passes_progressive_distance": get_cell_by_stat(
                                row, "passes_progressive_distance"
                            ).text.strip(),
                            "passes_completed_short": get_cell_by_stat(
                                row, "passes_completed_short"
                            ).text.strip(),
                            "passes_short": get_cell_by_stat(
                                row, "passes_short"
                            ).text.strip(),
                            "passes_pct_short": get_cell_by_stat(
                                row, "passes_pct_short"
                            ).text.strip(),
                            "passes_completed_medium": get_cell_by_stat(
                                row, "passes_completed_medium"
                            ).text.strip(),
                            "passes_medium": get_cell_by_stat(
                                row, "passes_medium"
                            ).text.strip(),
                            "passes_pct_medium": get_cell_by_stat(
                                row, "passes_pct_medium"
                            ).text.strip(),
                            "passes_completed_long": get_cell_by_stat(
                                row, "passes_completed_long"
                            ).text.strip(),
                            "passes_long": get_cell_by_stat(
                                row, "passes_long"
                            ).text.strip(),
                            "passes_pct_long": get_cell_by_stat(
                                row, "passes_pct_long"
                            ).text.strip(),
                            "assists": get_cell_by_stat(row, "assists").text.strip(),
                            "xg_assist": get_cell_by_stat(
                                row, "xg_assist"
                            ).text.strip(),
                            "pass_xa": get_cell_by_stat(row, "pass_xa").text.strip(),
                            "assisted_shots": get_cell_by_stat(
                                row, "assisted_shots"
                            ).text.strip(),
                            "passes_into_final_third": get_cell_by_stat(
                                row, "passes_into_final_third"
                            ).text.strip(),
                            "passes_into_penalty_area": get_cell_by_stat(
                                row, "passes_into_penalty_area"
                            ).text.strip(),
                            "crosses_into_penalty_area": get_cell_by_stat(
                                row, "crosses_into_penalty_area"
                            ).text.strip(),
                            "progressive_passes": get_cell_by_stat(
                                row, "progressive_passes"
                            ).text.strip(),
                        }
                    )

                elif table_type == "types":
                    player.update(
                        {
                            "passes_live": get_cell_by_stat(
                                row, "passes_live"
                            ).text.strip(),
                            "passes_dead": get_cell_by_stat(
                                row, "passes_dead"
                            ).text.strip(),
                            "passes_free_kicks": get_cell_by_stat(
                                row, "passes_free_kicks"
                            ).text.strip(),
                            "through_balls": get_cell_by_stat(
                                row, "through_balls"
                            ).text.strip(),
                            "passes_switches": get_cell_by_stat(
                                row, "passes_switches"
                            ).text.strip(),
                            "crosses": get_cell_by_stat(row, "crosses").text.strip(),
                            "throw_ins": get_cell_by_stat(
                                row, "throw_ins"
                            ).text.strip(),
                            "corner_kicks": get_cell_by_stat(
                                row, "corner_kicks"
                            ).text.strip(),
                            "corner_kicks_in": get_cell_by_stat(
                                row, "corner_kicks_in"
                            ).text.strip(),
                            "corner_kicks_out": get_cell_by_stat(
                                row, "corner_kicks_out"
                            ).text.strip(),
                            "corner_kicks_straight": get_cell_by_stat(
                                row, "corner_kicks_straight"
                            ).text.strip(),
                            "passes_completed": get_cell_by_stat(
                                row, "passes_completed"
                            ).text.strip(),
                            "passes_offsides": get_cell_by_stat(
                                row, "passes_offsides"
                            ).text.strip(),
                            "passes_blocked": get_cell_by_stat(
                                row, "passes_blocked"
                            ).text.strip(),
                        }
                    )
                elif table_type == "defense":
                    player.update(
                        {
                            "tackles": get_cell_by_stat(row, "tackles").text.strip(),
                            "tackles_won": get_cell_by_stat(
                                row, "tackles_won"
                            ).text.strip(),
                            "tackles_def_3rd": get_cell_by_stat(
                                row, "tackles_def_3rd"
                            ).text.strip(),
                            "tackles_att_3rd": get_cell_by_stat(
                                row, "tackles_att_3rd"
                            ).text.strip(),
                            "challenge_tackles": get_cell_by_stat(
                                row, "challenge_tackles"
                            ).text.strip(),
                            "challenges": get_cell_by_stat(
                                row, "challenges"
                            ).text.strip(),
                            "challenge_tackles_pct": get_cell_by_stat(
                                row, "challenge_tackles_pct"
                            ).text.strip(),
                            "challenges_lost": get_cell_by_stat(
                                row, "challenges_lost"
                            ).text.strip(),
                            "blocks": get_cell_by_stat(row, "blocks").text.strip(),
                            "blocked_shots": get_cell_by_stat(
                                row, "blocked_shots"
                            ).text.strip(),
                            "blocked_passes": get_cell_by_stat(
                                row, "blocked_passes"
                            ).text.strip(),
                            "interceptions": get_cell_by_stat(
                                row, "interceptions"
                            ).text.strip(),
                            "tackles_interceptions": get_cell_by_stat(
                                row, "tackles_interceptions"
                            ).text.strip(),
                            "clearances": get_cell_by_stat(
                                row, "clearances"
                            ).text.strip(),
                            "errors": get_cell_by_stat(row, "errors").text.strip(),
                        }
                    )

                elif table_type == "possession":
                    player.update(
                        {
                            "touches": get_cell_by_stat(row, "touches").text.strip(),
                            "touches_def_pen_area": get_cell_by_stat(
                                row, "touches_def_pen_area"
                            ).text.strip(),
                            "touches_def_3rd": get_cell_by_stat(
                                row, "touches_def_3rd"
                            ).text.strip(),
                            "touches_mid_3rd": get_cell_by_stat(
                                row, "touches_mid_3rd"
                            ).text.strip(),
                            "touches_att_3rd": get_cell_by_stat(
                                row, "touches_att_3rd"
                            ).text.strip(),
                            "touches_att_pen_area": get_cell_by_stat(
                                row, "touches_att_pen_area"
                            ).text.strip(),
                            "touches_live_ball": get_cell_by_stat(
                                row, "touches_live_ball"
                            ).text.strip(),
                            "take_ons": get_cell_by_stat(row, "take_ons").text.strip(),
                            "take_ons_won": get_cell_by_stat(
                                row, "take_ons_won"
                            ).text.strip(),
                            "take_ons_won_pct": get_cell_by_stat(
                                row, "take_ons_won_pct"
                            ).text.strip(),
                            "take_ons_tackled": get_cell_by_stat(
                                row, "take_ons_tackled"
                            ).text.strip(),
                            "take_ons_tackled_pct": get_cell_by_stat(
                                row, "take_ons_tackled_pct"
                            ).text.strip(),
                            "carries": get_cell_by_stat(row, "carries").text.strip(),
                            "carries_distance": get_cell_by_stat(
                                row, "carries_distance"
                            ).text.strip(),
                            "carries_progressive_distance": get_cell_by_stat(
                                row, "carries_progressive_distance"
                            ).text.strip(),
                            "progressive_carries": get_cell_by_stat(
                                row, "progressive_carries"
                            ).text.strip(),
                            "carries_into_final_third": get_cell_by_stat(
                                row, "carries_into_final_third"
                            ).text.strip(),
                            "carries_into_penalty_area": get_cell_by_stat(
                                row, "carries_into_penalty_area"
                            ).text.strip(),
                            "miscontrols": get_cell_by_stat(
                                row, "miscontrols"
                            ).text.strip(),
                            "dispossessed": get_cell_by_stat(
                                row, "dispossessed"
                            ).text.strip(),
                            "passes_received": get_cell_by_stat(
                                row, "passes_received"
                            ).text.strip(),
                            "progressive_passes_received": get_cell_by_stat(
                                row, "progressive_passes_received"
                            ).text.strip(),
                        }
                    )

                elif table_type == "misc":
                    player.update(
                        {
                            "cards_yellow": get_cell_by_stat(
                                row, "cards_yellow"
                            ).text.strip(),
                            "cards_red": get_cell_by_stat(
                                row, "cards_red"
                            ).text.strip(),
                            "cards_yellow_red": get_cell_by_stat(
                                row, "cards_yellow_red"
                            ).text.strip(),
                            "fouls": get_cell_by_stat(row, "fouls").text.strip(),
                            "fouled": get_cell_by_stat(row, "fouled").text.strip(),
                            "offsides": get_cell_by_stat(row, "offsides").text.strip(),
                            "crosses": get_cell_by_stat(row, "crosses").text.strip(),
                            "interceptions": get_cell_by_stat(
                                row, "interceptions"
                            ).text.strip(),
                            "tackles_won": get_cell_by_stat(
                                row, "tackles_won"
                            ).text.strip(),
                            "pens_won": get_cell_by_stat(row, "pens_won").text.strip(),
                            "pens_conceded": get_cell_by_stat(
                                row, "pens_conceded"
                            ).text.strip(),
                            "own_goals": get_cell_by_stat(
                                row, "own_goals"
                            ).text.strip(),
                            "ball_recoveries": get_cell_by_stat(
                                row, "ball_recoveries"
                            ).text.strip(),
                            "aerials_won": get_cell_by_stat(
                                row, "aerials_won"
                            ).text.strip(),
                            "aerials_lost": get_cell_by_stat(
                                row, "aerials_lost"
                            ).text.strip(),
                            "aerials_won_pct": get_cell_by_stat(
                                row, "aerials_won_pct"
                            ).text.strip(),
                        }
                    )

    for href in data:
        data[href].update(
            {
                "href": href
                + "/"
                + unicodedata.normalize("NFKD", data[href]["name"])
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
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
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


def scrape_player(url, output_csv):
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

    rows = driver.find_elements(By.CSS_SELECTOR, "table.stats_table tbody tr")
    data = {}

    int_cells = [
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
    href_cells = ["team_href", "country_href"]
    float_cells = [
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
    str_cells = ["year_id", "weekly_wages", "annual_wages"]

    for row in rows:
        season = row.find_elements(By.TAG_NAME, "th")[0].text.strip()
        print(season)
        if not (season in data):
            data[season] = {"season": season}

        for cell in href_cells:
            if get_cell_by_stat(row, cell):
                data[season][cell] = get_href(get_cell_by_stat(row, cell))

        for cell in int_cells:
            if get_cell_by_stat(row, cell):
                data[season][cell] = get_int(get_cell_by_stat(row, cell))

        for cell in float_cells:
            if get_cell_by_stat(row, cell):
                data[season][cell] = get_float(get_cell_by_stat(row, cell))

        for cell in str_cells:
            if get_cell_by_stat(row, cell):
                data[season][cell] = get_text(get_cell_by_stat(row, cell))


if __name__ == "__main__":
    scrape_player(
        "https://fbref.com/en/players/38c7feef/Alex-Oxlade-Chamberlain", "oxlade.csv"
    )
