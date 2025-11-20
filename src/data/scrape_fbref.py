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

    tables = driver.find_elements(By.CSS_SELECTOR, "table.stats_table")
    data = {}

    for table in tables:
        print(table.get_attribute("id"))
        rows = table.find_elements(By.CSS_SELECTOR, "tbody tr")
        for row in rows:
            table_type = table.get_attribute("id").split("_")[0:3]
            if table_type[0] == "wages" or table_type[0] == "all":
                table_type == "wages"
            elif table_type[2] == "types":
                table_type = "passing_types"
            elif table_type[2] == "summary":
                table_type = "keeper_summary"
            elif table_type[2] == "adv":
                table_type = "keeper_adv"
            else:
                table_type = table_type[1]

            season = row.find_elements(By.TAG_NAME, "th")[0].text.strip()

            if not (season in data):
                data[season] = {"season": season}

            if table_type == "standard":
                data[season].update(
                    {
                        "age": int(
                            (
                                get_cell_by_stat(row, "age")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "age")
                                else 0
                            )
                            or 0
                        ),
                        "team": str(
                            (
                                get_cell_by_stat(row, "team").text.strip()
                                if get_cell_by_stat(row, "team")
                                else ""
                            )
                            or ""
                        ),
                        "team_href": (
                            get_cell_by_stat(row, "team").get_attribute("href")
                            if get_cell_by_stat(row, "team")
                            else None
                        ),
                        "country": str(
                            (
                                get_cell_by_stat(row, "country").text.strip()
                                if get_cell_by_stat(row, "country")
                                else ""
                            )
                            or ""
                        ),
                        "country_href": (
                            get_cell_by_stat(row, "country").get_attribute("href")
                            if get_cell_by_stat(row, "country")
                            else None
                        ),
                        "comp_level": str(
                            (
                                get_cell_by_stat(row, "comp_level").text.strip()
                                if get_cell_by_stat(row, "comp_level")
                                else ""
                            )
                            or ""
                        ),
                        "lg_finish": str(
                            (
                                get_cell_by_stat(row, "lg_finish").text.strip()
                                if get_cell_by_stat(row, "lg_finish")
                                else ""
                            )
                            or ""
                        ),
                        "games": int(
                            (
                                get_cell_by_stat(row, "games")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "games")
                                else 0
                            )
                            or 0
                        ),
                        "games_starts": int(
                            (
                                get_cell_by_stat(row, "games_starts")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "games_starts")
                                else 0
                            )
                            or 0
                        ),
                        "minutes": int(
                            (
                                get_cell_by_stat(row, "minutes")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "minutes")
                                else 0
                            )
                            or 0
                        ),
                        "minutes_90s": float(
                            (
                                get_cell_by_stat(row, "minutes_90s")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "minutes_90s")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "assists": int(
                            (
                                get_cell_by_stat(row, "assists")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "assists")
                                else 0
                            )
                            or 0
                        ),
                        "goals_assists": int(
                            (
                                get_cell_by_stat(row, "goals_assists")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "goals_assists")
                                else 0
                            )
                            or 0
                        ),
                        "goals_pens": int(
                            (
                                get_cell_by_stat(row, "goals_pens")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "goals_pens")
                                else 0
                            )
                            or 0
                        ),
                        "pens_made": int(
                            (
                                get_cell_by_stat(row, "pens_made")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "pens_made")
                                else 0
                            )
                            or 0
                        ),
                        "pens_att": int(
                            (
                                get_cell_by_stat(row, "pens_att")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "pens_att")
                                else 0
                            )
                            or 0
                        ),
                        "cards_yellow": int(
                            (
                                get_cell_by_stat(row, "cards_yellow")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "cards_yellow")
                                else 0
                            )
                            or 0
                        ),
                        "cards_red": int(
                            (
                                get_cell_by_stat(row, "cards_red")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "cards_red")
                                else 0
                            )
                            or 0
                        ),
                        "xg": float(
                            (
                                get_cell_by_stat(row, "xg").text.strip()
                                if get_cell_by_stat(row, "xg")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "npxg": float(
                            (
                                get_cell_by_stat(row, "npxg").text.strip()
                                if get_cell_by_stat(row, "npxg")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "xg_assist": float(
                            (
                                get_cell_by_stat(row, "xg_assist").text.strip()
                                if get_cell_by_stat(row, "xg_assist")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "npxg_assist": float(
                            (
                                get_cell_by_stat(row, "npxg_assist")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "npxg_assist")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "progressive_carries": int(
                            (
                                get_cell_by_stat(row, "progressive_carries")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "progressive_carries")
                                else 0
                            )
                            or 0
                        ),
                        "progressive_passes": int(
                            (
                                get_cell_by_stat(row, "progressive_passes")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "progressive_passes")
                                else 0
                            )
                            or 0
                        ),
                        "progressive_passes_received": int(
                            (
                                get_cell_by_stat(row, "progressive_passes_received")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "progressive_passes_received")
                                else 0
                            )
                            or 0
                        ),
                        "goals_per90": float(
                            (
                                get_cell_by_stat(row, "goals_per90").text.strip()
                                if get_cell_by_stat(row, "goals_per90")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "assists_per90": float(
                            (
                                get_cell_by_stat(row, "assists_per90").text.strip()
                                if get_cell_by_stat(row, "assists_per90")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "goals_assists_per90": float(
                            (
                                get_cell_by_stat(
                                    row, "goals_assists_per90"
                                ).text.strip()
                                if get_cell_by_stat(row, "goals_assists_per90")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "goals_pens_per90": float(
                            (
                                get_cell_by_stat(row, "goals_pens_per90").text.strip()
                                if get_cell_by_stat(row, "goals_pens_per90")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "goals_assists_pens_per90": float(
                            (
                                get_cell_by_stat(
                                    row, "goals_assists_pens_per90"
                                ).text.strip()
                                if get_cell_by_stat(row, "goals_assists_pens_per90")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "xg_per90": float(
                            (
                                get_cell_by_stat(row, "xg_per90").text.strip()
                                if get_cell_by_stat(row, "xg_per90")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "xg_assist_per90": float(
                            (
                                get_cell_by_stat(row, "xg_assist_per90").text.strip()
                                if get_cell_by_stat(row, "xg_assist_per90")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "xg_xg_assist_per90": float(
                            (
                                get_cell_by_stat(row, "xg_xg_assist_per90").text.strip()
                                if get_cell_by_stat(row, "xg_xg_assist_per90")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "npxg_per90": float(
                            (
                                get_cell_by_stat(row, "npxg_per90").text.strip()
                                if get_cell_by_stat(row, "npxg_per90")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "npxg_xg_assist_per90": float(
                            (
                                get_cell_by_stat(
                                    row, "npxg_xg_assist_per90"
                                ).text.strip()
                                if get_cell_by_stat(row, "npxg_xg_assist_per90")
                                else 0.0
                            )
                            or 0.0
                        ),
                    }
                )

            elif table_type == "shooting":
                data[season].update(
                    {
                        "year_id": str(
                            (
                                get_cell_by_stat(row, "year_id").text.strip()
                                if get_cell_by_stat(row, "year_id")
                                else ""
                            )
                            or ""
                        ),
                        "goals": int(
                            (
                                get_cell_by_stat(row, "goals")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "goals")
                                else 0
                            )
                            or 0
                        ),
                        "shots": int(
                            (
                                get_cell_by_stat(row, "shots")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "shots")
                                else 0
                            )
                            or 0
                        ),
                        "shots_on_target": int(
                            (
                                get_cell_by_stat(row, "shots_on_target")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "shots_on_target")
                                else 0
                            )
                            or 0
                        ),
                        "shots_on_target_pct": float(
                            (
                                get_cell_by_stat(
                                    row, "shots_on_target_pct"
                                ).text.strip()
                                if get_cell_by_stat(row, "shots_on_target_pct")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "shots_per90": float(
                            (
                                get_cell_by_stat(row, "shots_per90").text.strip()
                                if get_cell_by_stat(row, "shots_per90")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "shots_on_target_per90": float(
                            (
                                get_cell_by_stat(
                                    row, "shots_on_target_per90"
                                ).text.strip()
                                if get_cell_by_stat(row, "shots_on_target_per90")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "goals_per_shot": float(
                            (
                                get_cell_by_stat(row, "goals_per_shot").text.strip()
                                if get_cell_by_stat(row, "goals_per_shot")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "goals_per_shot_on_target": float(
                            (
                                get_cell_by_stat(
                                    row, "goals_per_shot_on_target"
                                ).text.strip()
                                if get_cell_by_stat(row, "goals_per_shot_on_target")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "average_shot_distance": float(
                            (
                                get_cell_by_stat(
                                    row, "average_shot_distance"
                                ).text.strip()
                                if get_cell_by_stat(row, "average_shot_distance")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "shots_free_kicks": int(
                            (
                                get_cell_by_stat(row, "shots_free_kicks")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "shots_free_kicks")
                                else 0
                            )
                            or 0
                        ),
                        "xg_net": float(
                            (
                                get_cell_by_stat(row, "xg_net").text.strip()
                                if get_cell_by_stat(row, "xg_net")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "npxg_net": float(
                            (
                                get_cell_by_stat(row, "npxg_net").text.strip()
                                if get_cell_by_stat(row, "npxg_net")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "npxg_per_shot": float(
                            (
                                get_cell_by_stat(row, "npxg_per_shot").text.strip()
                                if get_cell_by_stat(row, "npxg_per_shot")
                                else 0.0
                            )
                            or 0.0
                        ),
                    }
                )
            elif table_type == "passing":
                data[season].update(
                    {
                        "passes_completed": int(
                            (
                                get_cell_by_stat(row, "passes_completed")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "passes_completed")
                                else 0
                            )
                            or 0
                        ),
                        "passes": int(
                            (
                                get_cell_by_stat(row, "passes")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "passes")
                                else 0
                            )
                            or 0
                        ),
                        "passes_pct": float(
                            (
                                get_cell_by_stat(row, "passes_pct").text.strip()
                                if get_cell_by_stat(row, "passes_pct")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "passes_total_distance": float(
                            (
                                get_cell_by_stat(
                                    row, "passes_total_distance"
                                ).text.strip()
                                if get_cell_by_stat(row, "passes_total_distance")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "passes_progressive_distance": float(
                            (
                                get_cell_by_stat(
                                    row, "passes_progressive_distance"
                                ).text.strip()
                                if get_cell_by_stat(row, "passes_progressive_distance")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "passes_completed_short": int(
                            (
                                get_cell_by_stat(row, "passes_completed_short")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "passes_completed_short")
                                else 0
                            )
                            or 0
                        ),
                        "passes_short": int(
                            (
                                get_cell_by_stat(row, "passes_short")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "passes_short")
                                else 0
                            )
                            or 0
                        ),
                        "passes_pct_short": float(
                            (
                                get_cell_by_stat(row, "passes_pct_short").text.strip()
                                if get_cell_by_stat(row, "passes_pct_short")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "passes_completed_medium": int(
                            (
                                get_cell_by_stat(row, "passes_completed_medium")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "passes_completed_medium")
                                else 0
                            )
                            or 0
                        ),
                        "passes_medium": int(
                            (
                                get_cell_by_stat(row, "passes_medium")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "passes_medium")
                                else 0
                            )
                            or 0
                        ),
                        "passes_pct_medium": float(
                            (
                                get_cell_by_stat(row, "passes_pct_medium").text.strip()
                                if get_cell_by_stat(row, "passes_pct_medium")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "passes_completed_long": int(
                            (
                                get_cell_by_stat(row, "passes_completed_long")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "passes_completed_long")
                                else 0
                            )
                            or 0
                        ),
                        "passes_long": int(
                            (
                                get_cell_by_stat(row, "passes_long")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "passes_long")
                                else 0
                            )
                            or 0
                        ),
                        "passes_pct_long": float(
                            (
                                get_cell_by_stat(row, "passes_pct_long").text.strip()
                                if get_cell_by_stat(row, "passes_pct_long")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "pass_xa": float(
                            (
                                get_cell_by_stat(row, "pass_xa").text.strip()
                                if get_cell_by_stat(row, "pass_xa")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "xg_assist_net": float(
                            (
                                get_cell_by_stat(row, "xg_assist_net").text.strip()
                                if get_cell_by_stat(row, "xg_assist_net")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "assisted_shots": int(
                            (
                                get_cell_by_stat(row, "assisted_shots")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "assisted_shots")
                                else 0
                            )
                            or 0
                        ),
                        "passes_into_final_third": int(
                            (
                                get_cell_by_stat(row, "passes_into_final_third")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "passes_into_final_third")
                                else 0
                            )
                            or 0
                        ),
                        "passes_into_penalty_area": int(
                            (
                                get_cell_by_stat(row, "passes_into_penalty_area")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "passes_into_penalty_area")
                                else 0
                            )
                            or 0
                        ),
                        "crosses_into_penalty_area": int(
                            (
                                get_cell_by_stat(row, "crosses_into_penalty_area")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "crosses_into_penalty_area")
                                else 0
                            )
                            or 0
                        ),
                    }
                )

            elif table_type == "passing_types":
                data[season].update(
                    {
                        "passes_live": int(
                            (
                                get_cell_by_stat(row, "passes_live")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "passes_live")
                                else 0
                            )
                            or 0
                        ),
                        "passes_dead": int(
                            (
                                get_cell_by_stat(row, "passes_dead")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "passes_dead")
                                else 0
                            )
                            or 0
                        ),
                        "passes_free_kicks": int(
                            (
                                get_cell_by_stat(row, "passes_free_kicks")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "passes_free_kicks")
                                else 0
                            )
                            or 0
                        ),
                        "through_balls": int(
                            (
                                get_cell_by_stat(row, "through_balls")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "through_balls")
                                else 0
                            )
                            or 0
                        ),
                        "passes_switches": int(
                            (
                                get_cell_by_stat(row, "passes_switches")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "passes_switches")
                                else 0
                            )
                            or 0
                        ),
                        "crosses": int(
                            (
                                get_cell_by_stat(row, "crosses")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "crosses")
                                else 0
                            )
                            or 0
                        ),
                        "throw_ins": int(
                            (
                                get_cell_by_stat(row, "throw_ins")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "throw_ins")
                                else 0
                            )
                            or 0
                        ),
                        "corner_kicks": int(
                            (
                                get_cell_by_stat(row, "corner_kicks")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "corner_kicks")
                                else 0
                            )
                            or 0
                        ),
                        "corner_kicks_in": int(
                            (
                                get_cell_by_stat(row, "corner_kicks_in")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "corner_kicks_in")
                                else 0
                            )
                            or 0
                        ),
                        "corner_kicks_out": int(
                            (
                                get_cell_by_stat(row, "corner_kicks_out")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "corner_kicks_out")
                                else 0
                            )
                            or 0
                        ),
                        "corner_kicks_straight": int(
                            (
                                get_cell_by_stat(row, "corner_kicks_straight")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "corner_kicks_straight")
                                else 0
                            )
                            or 0
                        ),
                        "passes_offsides": int(
                            (
                                get_cell_by_stat(row, "passes_offsides")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "passes_offsides")
                                else 0
                            )
                            or 0
                        ),
                        "passes_blocked": int(
                            (
                                get_cell_by_stat(row, "passes_blocked")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "passes_blocked")
                                else 0
                            )
                            or 0
                        ),
                    }
                )

            elif table_type == "gca":
                data[season].update(
                    {
                        "sca": int(
                            (
                                get_cell_by_stat(row, "sca")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "sca")
                                else 0
                            )
                            or 0
                        ),
                        "sca_per90": float(
                            (
                                get_cell_by_stat(row, "sca_per90").text.strip()
                                if get_cell_by_stat(row, "sca_per90")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "sca_passes_live": int(
                            (
                                get_cell_by_stat(row, "sca_passes_live")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "sca_passes_live")
                                else 0
                            )
                            or 0
                        ),
                        "sca_passes_dead": int(
                            (
                                get_cell_by_stat(row, "sca_passes_dead")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "sca_passes_dead")
                                else 0
                            )
                            or 0
                        ),
                        "sca_take_ons": int(
                            (
                                get_cell_by_stat(row, "sca_take_ons")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "sca_take_ons")
                                else 0
                            )
                            or 0
                        ),
                        "sca_shots": int(
                            (
                                get_cell_by_stat(row, "sca_shots")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "sca_shots")
                                else 0
                            )
                            or 0
                        ),
                        "sca_fouled": int(
                            (
                                get_cell_by_stat(row, "sca_fouled")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "sca_fouled")
                                else 0
                            )
                            or 0
                        ),
                        "sca_defense": int(
                            (
                                get_cell_by_stat(row, "sca_defense")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "sca_defense")
                                else 0
                            )
                            or 0
                        ),
                        "gca": int(
                            (
                                get_cell_by_stat(row, "gca")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "gca")
                                else 0
                            )
                            or 0
                        ),
                        "gca_per90": float(
                            (
                                get_cell_by_stat(row, "gca_per90").text.strip()
                                if get_cell_by_stat(row, "gca_per90")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "gca_passes_live": int(
                            (
                                get_cell_by_stat(row, "gca_passes_live")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "gca_passes_live")
                                else 0
                            )
                            or 0
                        ),
                        "gca_passes_dead": int(
                            (
                                get_cell_by_stat(row, "gca_passes_dead")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "gca_passes_dead")
                                else 0
                            )
                            or 0
                        ),
                        "gca_take_ons": int(
                            (
                                get_cell_by_stat(row, "gca_take_ons")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "gca_take_ons")
                                else 0
                            )
                            or 0
                        ),
                        "gca_shots": int(
                            (
                                get_cell_by_stat(row, "gca_shots")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "gca_shots")
                                else 0
                            )
                            or 0
                        ),
                        "gca_fouled": int(
                            (
                                get_cell_by_stat(row, "gca_fouled")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "gca_fouled")
                                else 0
                            )
                            or 0
                        ),
                        "gca_defense": int(
                            (
                                get_cell_by_stat(row, "gca_defense")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "gca_defense")
                                else 0
                            )
                            or 0
                        ),
                    }
                )

            elif table_type == "defense":
                data[season].update(
                    {
                        "tackles": int(
                            (
                                get_cell_by_stat(row, "tackles")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "tackles")
                                else 0
                            )
                            or 0
                        ),
                        "tackles_won": int(
                            (
                                get_cell_by_stat(row, "tackles_won")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "tackles_won")
                                else 0
                            )
                            or 0
                        ),
                        "tackles_def_3rd": int(
                            (
                                get_cell_by_stat(row, "tackles_def_3rd")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "tackles_def_3rd")
                                else 0
                            )
                            or 0
                        ),
                        "tackles_mid_3rd": int(
                            (
                                get_cell_by_stat(row, "tackles_mid_3rd")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "tackles_mid_3rd")
                                else 0
                            )
                            or 0
                        ),
                        "tackles_att_3rd": int(
                            (
                                get_cell_by_stat(row, "tackles_att_3rd")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "tackles_att_3rd")
                                else 0
                            )
                            or 0
                        ),
                        "challenge_tackles": int(
                            (
                                get_cell_by_stat(row, "challenge_tackles")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "challenge_tackles")
                                else 0
                            )
                            or 0
                        ),
                        "challenges": int(
                            (
                                get_cell_by_stat(row, "challenges")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "challenges")
                                else 0
                            )
                            or 0
                        ),
                        "challenge_tackles_pct": float(
                            (
                                get_cell_by_stat(
                                    row, "challenge_tackles_pct"
                                ).text.strip()
                                if get_cell_by_stat(row, "challenge_tackles_pct")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "challenges_lost": int(
                            (
                                get_cell_by_stat(row, "challenges_lost")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "challenges_lost")
                                else 0
                            )
                            or 0
                        ),
                        "blocks": int(
                            (
                                get_cell_by_stat(row, "blocks")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "blocks")
                                else 0
                            )
                            or 0
                        ),
                        "blocked_shots": int(
                            (
                                get_cell_by_stat(row, "blocked_shots")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "blocked_shots")
                                else 0
                            )
                            or 0
                        ),
                        "blocked_passes": int(
                            (
                                get_cell_by_stat(row, "blocked_passes")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "blocked_passes")
                                else 0
                            )
                            or 0
                        ),
                        "interceptions": int(
                            (
                                get_cell_by_stat(row, "interceptions")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "interceptions")
                                else 0
                            )
                            or 0
                        ),
                        "tackles_interceptions": int(
                            (
                                get_cell_by_stat(row, "tackles_interceptions")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "tackles_interceptions")
                                else 0
                            )
                            or 0
                        ),
                        "clearances": int(
                            (
                                get_cell_by_stat(row, "clearances")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "clearances")
                                else 0
                            )
                            or 0
                        ),
                        "errors": int(
                            (
                                get_cell_by_stat(row, "errors")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "errors")
                                else 0
                            )
                            or 0
                        ),
                    }
                )

            elif table_type == "possession":
                data[season].update(
                    {
                        "touches": int(
                            (
                                get_cell_by_stat(row, "touches")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "touches")
                                else 0
                            )
                            or 0
                        ),
                        "touches_def_pen_area": int(
                            (
                                get_cell_by_stat(row, "touches_def_pen_area")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "touches_def_pen_area")
                                else 0
                            )
                            or 0
                        ),
                        "touches_def_3rd": int(
                            (
                                get_cell_by_stat(row, "touches_def_3rd")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "touches_def_3rd")
                                else 0
                            )
                            or 0
                        ),
                        "touches_mid_3rd": int(
                            (
                                get_cell_by_stat(row, "touches_mid_3rd")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "touches_mid_3rd")
                                else 0
                            )
                            or 0
                        ),
                        "touches_att_3rd": int(
                            (
                                get_cell_by_stat(row, "touches_att_3rd")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "touches_att_3rd")
                                else 0
                            )
                            or 0
                        ),
                        "touches_att_pen_area": int(
                            (
                                get_cell_by_stat(row, "touches_att_pen_area")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "touches_att_pen_area")
                                else 0
                            )
                            or 0
                        ),
                        "touches_live_ball": int(
                            (
                                get_cell_by_stat(row, "touches_live_ball")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "touches_live_ball")
                                else 0
                            )
                            or 0
                        ),
                        "take_ons": int(
                            (
                                get_cell_by_stat(row, "take_ons")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "take_ons")
                                else 0
                            )
                            or 0
                        ),
                        "take_ons_won": int(
                            (
                                get_cell_by_stat(row, "take_ons_won")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "take_ons_won")
                                else 0
                            )
                            or 0
                        ),
                        "take_ons_won_pct": float(
                            (
                                get_cell_by_stat(row, "take_ons_won_pct").text.strip()
                                if get_cell_by_stat(row, "take_ons_won_pct")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "take_ons_tackled": int(
                            (
                                get_cell_by_stat(row, "take_ons_tackled")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "take_ons_tackled")
                                else 0
                            )
                            or 0
                        ),
                        "take_ons_tackled_pct": float(
                            (
                                get_cell_by_stat(
                                    row, "take_ons_tackled_pct"
                                ).text.strip()
                                if get_cell_by_stat(row, "take_ons_tackled_pct")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "carries": int(
                            (
                                get_cell_by_stat(row, "carries")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "carries")
                                else 0
                            )
                            or 0
                        ),
                        "carries_distance": float(
                            (
                                get_cell_by_stat(row, "carries_distance").text.strip()
                                if get_cell_by_stat(row, "carries_distance")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "carries_progressive_distance": float(
                            (
                                get_cell_by_stat(
                                    row, "carries_progressive_distance"
                                ).text.strip()
                                if get_cell_by_stat(row, "carries_progressive_distance")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "carries_into_final_third": int(
                            (
                                get_cell_by_stat(row, "carries_into_final_third")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "carries_into_final_third")
                                else 0
                            )
                            or 0
                        ),
                        "carries_into_penalty_area": int(
                            (
                                get_cell_by_stat(row, "carries_into_penalty_area")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "carries_into_penalty_area")
                                else 0
                            )
                            or 0
                        ),
                        "miscontrols": int(
                            (
                                get_cell_by_stat(row, "miscontrols")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "miscontrols")
                                else 0
                            )
                            or 0
                        ),
                        "dispossessed": int(
                            (
                                get_cell_by_stat(row, "dispossessed")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "dispossessed")
                                else 0
                            )
                            or 0
                        ),
                        "passes_received": int(
                            (
                                get_cell_by_stat(row, "passes_received")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "passes_received")
                                else 0
                            )
                            or 0
                        ),
                        "progressive_passes_received": int(
                            (
                                get_cell_by_stat(row, "progressive_passes_received")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "progressive_passes_received")
                                else 0
                            )
                            or 0
                        ),
                    }
                )

            elif table_type == "playing":
                data[season].update(
                    {
                        "games": int(
                            (
                                get_cell_by_stat(row, "games")
                                .text.strip()
                                .replace(",", "")
                                .replace(",", "")
                                if get_cell_by_stat(row, "games")
                                else 0
                            )
                            or 0
                        ),
                        "minutes": int(
                            (
                                get_cell_by_stat(row, "minutes")
                                .text.strip()
                                .replace(",", "")
                                .replace(",", "")
                                if get_cell_by_stat(row, "minutes")
                                else 0
                            )
                            or 0
                        ),
                        "minutes_per_game": float(
                            (
                                get_cell_by_stat(row, "minutes_per_game")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "minutes_per_game")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "minutes_pct": float(
                            (
                                get_cell_by_stat(row, "minutes_pct").text.strip()
                                if get_cell_by_stat(row, "minutes_pct")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "games_starts": int(
                            (
                                get_cell_by_stat(row, "games_starts")
                                .text.strip()
                                .replace(",", "")
                                .replace(",", "")
                                if get_cell_by_stat(row, "games_starts")
                                else 0
                            )
                            or 0
                        ),
                        "minutes_per_start": float(
                            (
                                get_cell_by_stat(row, "minutes_per_start").text.strip()
                                if get_cell_by_stat(row, "minutes_per_start")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "games_complete": int(
                            (
                                get_cell_by_stat(row, "games_complete")
                                .text.strip()
                                .replace(",", "")
                                .replace(",", "")
                                if get_cell_by_stat(row, "games_complete")
                                else 0
                            )
                            or 0
                        ),
                        "games_subs": int(
                            (
                                get_cell_by_stat(row, "games_subs")
                                .text.strip()
                                .replace(",", "")
                                .replace(",", "")
                                if get_cell_by_stat(row, "games_subs")
                                else 0
                            )
                            or 0
                        ),
                        "minutes_per_sub": float(
                            (
                                get_cell_by_stat(row, "minutes_per_sub").text.strip()
                                if get_cell_by_stat(row, "minutes_per_sub")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "unused_subs": int(
                            (
                                get_cell_by_stat(row, "unused_subs")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "unused_subs")
                                else 0
                            )
                            or 0
                        ),
                        "points_per_game": float(
                            (
                                get_cell_by_stat(row, "points_per_game").text.strip()
                                if get_cell_by_stat(row, "points_per_game")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "on_goals_for": int(
                            (
                                get_cell_by_stat(row, "on_goals_for")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "on_goals_for")
                                else 0
                            )
                            or 0
                        ),
                        "on_goals_against": int(
                            (
                                get_cell_by_stat(row, "on_goals_against")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "on_goals_against")
                                else 0
                            )
                            or 0
                        ),
                        "plus_minus": float(
                            (
                                get_cell_by_stat(row, "plus_minus").text.strip()
                                if get_cell_by_stat(row, "plus_minus")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "plus_minus_per90": float(
                            (
                                get_cell_by_stat(row, "plus_minus_per90").text.strip()
                                if get_cell_by_stat(row, "plus_minus_per90")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "plus_minus_wowy": float(
                            (
                                get_cell_by_stat(row, "plus_minus_wowy").text.strip()
                                if get_cell_by_stat(row, "plus_minus_wowy")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "on_xg_for": float(
                            (
                                get_cell_by_stat(row, "on_xg_for").text.strip()
                                if get_cell_by_stat(row, "on_xg_for")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "on_xg_against": float(
                            (
                                get_cell_by_stat(row, "on_xg_against").text.strip()
                                if get_cell_by_stat(row, "on_xg_against")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "xg_plus_minus": float(
                            (
                                get_cell_by_stat(row, "xg_plus_minus").text.strip()
                                if get_cell_by_stat(row, "xg_plus_minus")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "xg_plus_minus_per90": float(
                            (
                                get_cell_by_stat(
                                    row, "xg_plus_minus_per90"
                                ).text.strip()
                                if get_cell_by_stat(row, "xg_plus_minus_per90")
                                else 0.0
                            )
                            or 0.0
                        ),
                        "xg_plus_minus_wowy": float(
                            (
                                get_cell_by_stat(row, "xg_plus_minus_wowy").text.strip()
                                if get_cell_by_stat(row, "xg_plus_minus_wowy")
                                else 0.0
                            )
                            or 0.0
                        ),
                    }
                )

            elif table_type == "misc":
                data[season].update(
                    {
                        "cards_yellow_red": int(
                            (
                                get_cell_by_stat(row, "cards_yellow_red")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "cards_yellow_red")
                                else 0
                            )
                            or 0
                        ),
                        "fouls": int(
                            (
                                get_cell_by_stat(row, "fouls")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "fouls")
                                else 0
                            )
                            or 0
                        ),
                        "fouled": int(
                            (
                                get_cell_by_stat(row, "fouled")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "fouled")
                                else 0
                            )
                            or 0
                        ),
                        "offsides": int(
                            (
                                get_cell_by_stat(row, "offsides")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "offsides")
                                else 0
                            )
                            or 0
                        ),
                        "crosses": int(
                            (
                                get_cell_by_stat(row, "crosses")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "crosses")
                                else 0
                            )
                            or 0
                        ),
                        "pens_won": int(
                            (
                                get_cell_by_stat(row, "pens_won")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "pens_won")
                                else 0
                            )
                            or 0
                        ),
                        "pens_conceded": int(
                            (
                                get_cell_by_stat(row, "pens_conceded")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "pens_conceded")
                                else 0
                            )
                            or 0
                        ),
                        "own_goals": int(
                            (
                                get_cell_by_stat(row, "own_goals")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "own_goals")
                                else 0
                            )
                            or 0
                        ),
                        "ball_recoveries": int(
                            (
                                get_cell_by_stat(row, "ball_recoveries")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "ball_recoveries")
                                else 0
                            )
                            or 0
                        ),
                        "aerials_won": int(
                            (
                                get_cell_by_stat(row, "aerials_won")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "aerials_won")
                                else 0
                            )
                            or 0
                        ),
                        "aerials_lost": int(
                            (
                                get_cell_by_stat(row, "aerials_lost")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "aerials_lost")
                                else 0
                            )
                            or 0
                        ),
                        "aerials_won_pct": float(
                            (
                                get_cell_by_stat(row, "aerials_won_pct").text.strip()
                                if get_cell_by_stat(row, "aerials_won_pct")
                                else 0.0
                            )
                            or 0.0
                        ),
                    }
                )

            elif table_type == "player":
                data[season].update(
                    {
                        "dom_lg_games": int(
                            (
                                get_cell_by_stat(row, "dom_lg_games")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "dom_lg_games")
                                else 0
                            )
                            or 0
                        ),
                        "dom_lg_minutes": int(
                            (
                                get_cell_by_stat(row, "dom_lg_minutes")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "dom_lg_minutes")
                                else 0
                            )
                            or 0
                        ),
                        "dom_lg_goals": int(
                            (
                                get_cell_by_stat(row, "dom_lg_goals")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "dom_lg_goals")
                                else 0
                            )
                            or 0
                        ),
                        "dom_lg_assists": int(
                            (
                                get_cell_by_stat(row, "dom_lg_assists")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "dom_lg_assists")
                                else 0
                            )
                            or 0
                        ),
                        "dom_cup_games": int(
                            (
                                get_cell_by_stat(row, "dom_cup_games")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "dom_cup_games")
                                else 0
                            )
                            or 0
                        ),
                        "dom_cup_minutes": int(
                            (
                                get_cell_by_stat(row, "dom_cup_minutes")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "dom_cup_minutes")
                                else 0
                            )
                            or 0
                        ),
                        "dom_cup_goals": int(
                            (
                                get_cell_by_stat(row, "dom_cup_goals")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "dom_cup_goals")
                                else 0
                            )
                            or 0
                        ),
                        "dom_cup_assists": int(
                            (
                                get_cell_by_stat(row, "dom_cup_assists")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "dom_cup_assists")
                                else 0
                            )
                            or 0
                        ),
                        "intl_cup_games": int(
                            (
                                get_cell_by_stat(row, "intl_cup_games")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "intl_cup_games")
                                else 0
                            )
                            or 0
                        ),
                        "intl_cup_minutes": int(
                            (
                                get_cell_by_stat(row, "intl_cup_minutes")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "intl_cup_minutes")
                                else 0
                            )
                            or 0
                        ),
                        "intl_cup_goals": int(
                            (
                                get_cell_by_stat(row, "intl_cup_goals")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "intl_cup_goals")
                                else 0
                            )
                            or 0
                        ),
                        "intl_cup_assists": int(
                            (
                                get_cell_by_stat(row, "intl_cup_assists")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "intl_cup_assists")
                                else 0
                            )
                            or 0
                        ),
                        "all_games": int(
                            (
                                get_cell_by_stat(row, "all_games")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "all_games")
                                else 0
                            )
                            or 0
                        ),
                        "all_minutes": int(
                            (
                                get_cell_by_stat(row, "all_minutes")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "all_minutes")
                                else 0
                            )
                            or 0
                        ),
                        "all_goals": int(
                            (
                                get_cell_by_stat(row, "all_goals")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "all_goals")
                                else 0
                            )
                            or 0
                        ),
                        "all_assists": int(
                            (
                                get_cell_by_stat(row, "all_assists")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "all_assists")
                                else 0
                            )
                            or 0
                        ),
                    }
                )

            elif table_type == "wages":
                data[season].update(
                    {
                        "weekly_wages": (
                            get_cell_by_stat(row, "weekly_wages").text.strip()
                            if get_cell_by_stat(row, "weekly_wages")
                            else ""
                        ),
                        "annual_wages": (
                            get_cell_by_stat(row, "annual_wages").text.strip()
                            if get_cell_by_stat(row, "annual_wages")
                            else ""
                        ),
                    }
                )

            elif table_type == "keeper":
                data[season].update(
                    {
                        "gk_pens_save_pct": float(
                            get_cell_by_stat(row, "gk_pens_save_pct").text.strip()
                            if get_cell_by_stat(row, "gk_pens_save_pct")
                            else 0.0
                        ),
                        "gk_games": int(
                            get_cell_by_stat(row, "gk_games")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_games")
                            else 0
                        ),
                        "gk_games_starts": int(
                            get_cell_by_stat(row, "gk_games_starts")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_games_starts")
                            else 0
                        ),
                        "gk_minutes": int(
                            get_cell_by_stat(row, "gk_minutes")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_minutes")
                            else 0
                        ),
                        "minutes_90s": float(
                            get_cell_by_stat(row, "minutes_90s").text.strip()
                            if get_cell_by_stat(row, "minutes_90s")
                            else 0.0
                        ),
                        "gk_goals_against": int(
                            get_cell_by_stat(row, "gk_goals_against")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_goals_against")
                            else 0
                        ),
                        "gk_goals_against_per90": float(
                            get_cell_by_stat(row, "gk_goals_against_per90").text.strip()
                            if get_cell_by_stat(row, "gk_goals_against_per90")
                            else 0.0
                        ),
                        "gk_shots_on_target_against": int(
                            get_cell_by_stat(row, "gk_shots_on_target_against")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_shots_on_target_against")
                            else 0
                        ),
                        "gk_saves": int(
                            get_cell_by_stat(row, "gk_saves")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_saves")
                            else 0
                        ),
                        "gk_save_pct": float(
                            get_cell_by_stat(row, "gk_save_pct").text.strip()
                            if get_cell_by_stat(row, "gk_save_pct")
                            else 0.0
                        ),
                        "gk_wins": int(
                            get_cell_by_stat(row, "gk_wins")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_wins")
                            else 0
                        ),
                        "gk_ties": int(
                            get_cell_by_stat(row, "gk_ties")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_ties")
                            else 0
                        ),
                        "gk_losses": int(
                            get_cell_by_stat(row, "gk_losses")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_losses")
                            else 0
                        ),
                        "gk_clean_sheets": int(
                            get_cell_by_stat(row, "gk_clean_sheets")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_clean_sheets")
                            else 0
                        ),
                        "gk_clean_sheets_pct": float(
                            get_cell_by_stat(row, "gk_clean_sheets_pct").text.strip()
                            if get_cell_by_stat(row, "gk_clean_sheets_pct")
                            else 0.0
                        ),
                        "gk_pens_att": int(
                            get_cell_by_stat(row, "gk_pens_att")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_pens_att")
                            else 0
                        ),
                        "gk_pens_allowed": int(
                            get_cell_by_stat(row, "gk_pens_allowed")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_pens_allowed")
                            else 0
                        ),
                        "gk_pens_saved": int(
                            get_cell_by_stat(row, "gk_pens_saved")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_pens_saved")
                            else 0
                        ),
                        "gk_pens_missed": int(
                            get_cell_by_stat(row, "gk_pens_missed")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_pens_missed")
                            else 0
                        ),
                    }
                )

            elif table_type == "keeper_adv":
                data[season].update(
                    {
                        "minutes_90s": float(
                            get_cell_by_stat(row, "minutes_90s").text.strip()
                            if get_cell_by_stat(row, "minutes_90s")
                            else 0.0
                        ),
                        "gk_goals_against": int(
                            get_cell_by_stat(row, "gk_goals_against")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_goals_against")
                            else 0
                        ),
                        "gk_pens_allowed": int(
                            get_cell_by_stat(row, "gk_pens_allowed")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_pens_allowed")
                            else 0
                        ),
                        "gk_free_kick_goals_against": int(
                            get_cell_by_stat(row, "gk_free_kick_goals_against")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_free_kick_goals_against")
                            else 0
                        ),
                        "gk_corner_kick_goals_against": int(
                            get_cell_by_stat(row, "gk_corner_kick_goals_against")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_corner_kick_goals_against")
                            else 0
                        ),
                        "gk_own_goals_against": int(
                            get_cell_by_stat(row, "gk_own_goals_against")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_own_goals_against")
                            else 0
                        ),
                        "gk_psxg": float(
                            get_cell_by_stat(row, "gk_psxg").text.strip()
                            if get_cell_by_stat(row, "gk_psxg")
                            else 0.0
                        ),
                        "gk_psnpxg_per_shot_on_target_against": float(
                            get_cell_by_stat(
                                row, "gk_psnpxg_per_shot_on_target_against"
                            ).text.strip()
                            if get_cell_by_stat(
                                row, "gk_psnpxg_per_shot_on_target_against"
                            )
                            else 0.0
                        ),
                        "gk_psxg_net": float(
                            get_cell_by_stat(row, "gk_psxg_net").text.strip()
                            if get_cell_by_stat(row, "gk_psxg_net")
                            else 0.0
                        ),
                        "gk_psxg_net_per90": float(
                            get_cell_by_stat(row, "gk_psxg_net_per90").text.strip()
                            if get_cell_by_stat(row, "gk_psxg_net_per90")
                            else 0.0
                        ),
                        "gk_passes_completed_launched": int(
                            get_cell_by_stat(row, "gk_passes_completed_launched")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_passes_completed_launched")
                            else 0
                        ),
                        "gk_passes_launched": int(
                            get_cell_by_stat(row, "gk_passes_launched")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_passes_launched")
                            else 0
                        ),
                        "gk_passes_pct_launched": float(
                            get_cell_by_stat(row, "gk_passes_pct_launched").text.strip()
                            if get_cell_by_stat(row, "gk_passes_pct_launched")
                            else 0.0
                        ),
                        "gk_passes": int(
                            get_cell_by_stat(row, "gk_passes")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_passes")
                            else 0
                        ),
                        "gk_passes_throws": int(
                            get_cell_by_stat(row, "gk_passes_throws")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_passes_throws")
                            else 0
                        ),
                        "gk_pct_passes_launched": float(
                            get_cell_by_stat(row, "gk_pct_passes_launched").text.strip()
                            if get_cell_by_stat(row, "gk_pct_passes_launched")
                            else 0.0
                        ),
                        "gk_passes_length_avg": float(
                            get_cell_by_stat(row, "gk_passes_length_avg").text.strip()
                            if get_cell_by_stat(row, "gk_passes_length_avg")
                            else 0.0
                        ),
                        "gk_goal_kicks": int(
                            get_cell_by_stat(row, "gk_goal_kicks")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_goal_kicks")
                            else 0
                        ),
                        "gk_pct_goal_kicks_launched": float(
                            get_cell_by_stat(
                                row, "gk_pct_goal_kicks_launched"
                            ).text.strip()
                            if get_cell_by_stat(row, "gk_pct_goal_kicks_launched")
                            else 0.0
                        ),
                        "gk_goal_kick_length_avg": float(
                            get_cell_by_stat(
                                row, "gk_goal_kick_length_avg"
                            ).text.strip()
                            if get_cell_by_stat(row, "gk_goal_kick_length_avg")
                            else 0.0
                        ),
                        "gk_crosses": int(
                            get_cell_by_stat(row, "gk_crosses")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_crosses")
                            else 0
                        ),
                        "gk_crosses_stopped": int(
                            get_cell_by_stat(row, "gk_crosses_stopped")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_crosses_stopped")
                            else 0
                        ),
                        "gk_crosses_stopped_pct": float(
                            get_cell_by_stat(row, "gk_crosses_stopped_pct").text.strip()
                            if get_cell_by_stat(row, "gk_crosses_stopped_pct")
                            else 0.0
                        ),
                        "gk_def_actions_outside_pen_area": int(
                            get_cell_by_stat(row, "gk_def_actions_outside_pen_area")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "gk_def_actions_outside_pen_area")
                            else 0
                        ),
                        "gk_def_actions_outside_pen_area_per90": float(
                            get_cell_by_stat(
                                row, "gk_def_actions_outside_pen_area_per90"
                            ).text.strip()
                            if get_cell_by_stat(
                                row, "gk_def_actions_outside_pen_area_per90"
                            )
                            else 0.0
                        ),
                        "gk_avg_distance_def_actions": float(
                            get_cell_by_stat(
                                row, "gk_avg_distance_def_actions"
                            ).text.strip()
                            if get_cell_by_stat(row, "gk_avg_distance_def_actions")
                            else 0.0
                        ),
                    }
                )
            elif table_type == "keeper_summary":
                data[season].update(
                    {
                        # Domestic league
                        "dom_lg_games": int(
                            get_cell_by_stat(row, "dom_lg_games")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "dom_lg_games")
                            else 0
                        ),
                        "dom_lg_minutes": int(
                            get_cell_by_stat(row, "dom_lg_minutes")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "dom_lg_minutes")
                            else 0
                        ),
                        "dom_lg_gk_goals_against": int(
                            get_cell_by_stat(row, "dom_lg_gk_goals_against")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "dom_lg_gk_goals_against")
                            else 0
                        ),
                        "dom_lg_gk_clean_sheets": int(
                            get_cell_by_stat(row, "dom_lg_gk_clean_sheets")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "dom_lg_gk_clean_sheets")
                            else 0
                        ),
                        # Domestic cup
                        "dom_cup_games": int(
                            (
                                get_cell_by_stat(row, "dom_cup_games")
                                .text.strip()
                                .replace(",", "")
                                if get_cell_by_stat(row, "dom_cup_games")
                                and get_cell_by_stat(row, "dom_cup_games")
                                .text.strip()
                                .replace(",", "")
                                else 0
                            )
                            or 0
                        ),
                        "dom_cup_minutes": int(
                            get_cell_by_stat(row, "dom_cup_minutes")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "dom_cup_minutes")
                            else 0
                        ),
                        "dom_cup_gk_goals_against": int(
                            get_cell_by_stat(row, "dom_cup_gk_goals_against")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "dom_cup_gk_goals_against")
                            else 0
                        ),
                        "dom_cup_gk_clean_sheets": int(
                            get_cell_by_stat(row, "dom_cup_gk_clean_sheets")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "dom_cup_gk_clean_sheets")
                            else 0
                        ),
                        # International cup
                        "intl_cup_games": int(
                            get_cell_by_stat(row, "intl_cup_games")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "intl_cup_games")
                            else 0
                        ),
                        "intl_cup_minutes": int(
                            get_cell_by_stat(row, "intl_cup_minutes")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "intl_cup_minutes")
                            else 0
                        ),
                        "intl_cup_gk_goals_against": int(
                            get_cell_by_stat(row, "intl_cup_gk_goals_against")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "intl_cup_gk_goals_against")
                            else 0
                        ),
                        "intl_cup_gk_clean_sheets": int(
                            get_cell_by_stat(row, "intl_cup_gk_clean_sheets")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "intl_cup_gk_clean_sheets")
                            else 0
                        ),
                        "all_games": int(
                            get_cell_by_stat(row, "all_games")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "all_games")
                            else 0
                        ),
                        "all_minutes": int(
                            get_cell_by_stat(row, "all_minutes")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "all_minutes")
                            else 0
                        ),
                        "all_gk_goals_against": int(
                            get_cell_by_stat(row, "all_gk_goals_against")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "all_gk_goals_against")
                            else 0
                        ),
                        "all_gk_clean_sheets": int(
                            get_cell_by_stat(row, "all_gk_clean_sheets")
                            .text.strip()
                            .replace(",", "")
                            if get_cell_by_stat(row, "all_gk_clean_sheets")
                            else 0
                        ),
                    }
                )


if __name__ == "__main__":
    scrape_player(
        "https://fbref.com/en/players/38c7feef/Alex-Oxlade-Chamberlain", "oxlade.csv"
    )
