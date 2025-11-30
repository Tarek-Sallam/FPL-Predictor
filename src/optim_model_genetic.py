import pandas as pd
import numpy as np
import random
from copy import deepcopy

POPULATION_SIZE = 50
NUM_GENERATIONS = 100
TOURNAMENT_SIZE = 5
MUTATION_RATE = 0.2
POSITION_LIMITS = {"GK": 2, "DEF": 5, "MID": 5, "ATT": 3}
BUDGET = 100
MAX_TEAM_PLAYERS = 3
NUM_WEEKS = 38


def fitness(team, df):
    team_df = df[df["player_id"].isin(team)]

    # violating constraints make fitness worthless
    counts = team_df["position"].value_counts()
    for pos, required in POSITION_LIMITS.items():
        if counts.get(pos, 0) != required:
            return -1e6

    if team_df["value"].sum() > BUDGET:
        return -1e6

    if (team_df["team_id"].value_counts() > MAX_TEAM_PLAYERS).any():
        return -1e6

    for week in range(1, NUM_WEEKS + 1):
        week_pred_col = f"week_{week}_fpl_points_pred"
        start_gk = team_df[team_df["position"] == "GK"].nlargest(1, week_pred_col)
        start_def = team_df[team_df["position"] == "DEF"].nlargest(3, week_pred_col)
        start_mid = team_df[team_df["position"] == "MID"].nlargest(2, week_pred_col)
        start_att = team_df[team_df["position"] == "ATT"].nlargest(1, week_pred_col)

        used_idx = pd.concat([start_gk, start_def, start_mid, start_att]).index
        remaining = team_df.drop(used_idx)
        start_extra = remaining.nlargest(4, week_pred_col)

        total_points += (
            start_gk[week_pred_col].sum()
            + start_def[week_pred_col].sum()
            + start_mid[week_pred_col].sum()
            + start_att[week_pred_col].sum()
            + start_extra[week_pred_col].sum()
        )

    return total_points


def generate_random_team(df):
    team = []
    for pos, n in POSITION_LIMITS.items():
        players = df[df["position"] == pos]["player_id"].sample(n).tolist()
        team.extend(players)
    return team


def selection(population, fitness_scores):
    selected = random.sample(list(zip(population, fitness_scores)), TOURNAMENT_SIZE)
    selected.sort(key=lambda x: x[1], reverse=True)
    return deepcopy(selected[0][0])


def genetic_operator(parent1, parent2):
    child = []
    i = 0
    for pos, n in POSITION_LIMITS.items():
        p1_pos = parent1[i : i + n]
        p2_pos = parent2[i : i + n]
        cut = random.randint(1, n - 1)
        child.extend(p1_pos[:cut] + p2_pos[cut:])
        i += n
    return child


def mutate(team, df):
    i = 0
    for pos, n in POSITION_LIMITS.items():
        if random.random() < MUTATION_RATE:
            replace_idx = random.randint(0, n - 1)
            available_players = df[
                (df["position"] == pos) & (~df["player_id"].isin(team))
            ]["player_id"].tolist()
            if available_players:
                new_player = random.choice(available_players)
                team_idx = i + replace_idx
                team[team_idx] = new_player
        i += n
    return team


def genetic_algorithm(df):
    population = [generate_random_team(df) for _ in range(POPULATION_SIZE)]

    best_team = None
    best_score = -np.inf

    for gen in range(NUM_GENERATIONS):
        new_population = []

        while len(new_population) < POPULATION_SIZE // 2 + 1:
            parent1 = selection(population, [fitness(t, df) for t in population])
            parent2 = selection(population, [fitness(t, df) for t in population])

            child = genetic_operator(parent1, parent2)
            child = mutate(child, df)
            new_population.append(child)

        combined_population = population + new_population
        combined_fitness = [fitness(team, df) for team in combined_population]
        sorted_idx = np.argsort(combined_fitness)[::-1]
        population = [combined_population[i] for i in sorted_idx[:POPULATION_SIZE]]
        if combined_fitness[sorted_idx[0]] > best_score:
            best_score = combined_fitness[sorted_idx[0]]
            best_team = deepcopy(combined_population[sorted_idx[0]])

        print(f"Generation {gen+1}: Best Fitness = {best_score}")

    return best_team, best_score
