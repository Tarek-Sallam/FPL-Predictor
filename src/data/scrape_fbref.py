import pandas as pd
import time
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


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
            href = player.get_attribute("href")
            if not href.startswith("https://fbref.com"):
                href = "https://fbref.com" + href
            parts = href.split("/")
            href = f"https://fbref/en/player/{parts[5]}"
            name = player.text.strip()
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
            href = f"https://fbref/en/player/{parts[5]}"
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
                range(start_match if year == start_year else 1, len(matches) + 1),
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


if __name__ == "__main__":
    scrape_all_single_matches(
        2017, 2024, 3, 7, "./data/raw/season_matches", "./data/raw/single_matches"
    )
