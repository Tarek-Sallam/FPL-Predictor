import pandas as pd
import numpy as np
import random
from copy import deepcopy


## GENETIC ALGORITHM OPTIMIZER CLASS
## GIVEN A DATASET CONSISTING OF ONE SEASON WORTH OF PREDICTIONS FROM WEEK 1 ON THE PLAYER/GAME GRANULARITY
class FPLGeneticAlgorithmOptimizer:
    # initializes an instance.
    # params are
    #   df: the dataset to use
    #   population_size: population size
    #   num_generations: number of generations (i.e how many times we reproduce)
    #   tournament_size: how many teams we randomly sample to take the best fit team as a parent
    #   muation_rate: the probability of a mutation occuring (on the position per team grain)
    #   position_limits:these are the number of players per position required on the team
    #   budget: this is the maximum budget of the team (each player has a cost)
    #   num_weeks: this is the number of weeks to consider for our predictions, default is whole season
    def __init__(
        self,
        df,
        population_size=50,
        num_generations=100,
        tournament_size=5,
        mutation_rate=0.2,
        position_limits={"GK": 2, "DEF": 5, "MID": 5, "FWD": 3},
        budget=100,
        max_team_players=3,
        num_weeks=38,
    ):
        self.df = df
        self.POPULATION_SIZE = population_size
        self.NUM_GENERATIONS = num_generations
        self.TOURNAMENT_SIZE = tournament_size
        self.MUTATION_RATE = mutation_rate
        self.POSITION_LIMITS = position_limits
        self.BUDGET = budget
        self.MAX_TEAM_PLAYERS = max_team_players
        self.NUM_WEEKS = num_weeks
        self.fitness_cache = {}
        self.week_pred_cols = [
            f"week_{w}_fpl_points_pred" for w in range(1, self.NUM_WEEKS + 1)
        ]
        self.week_actual_cols = [
            f"week_{w}_fpl_points" for w in range(1, self.NUM_WEEKS + 1)
        ]

    # loops through each week, calculates the starting 11 players with 1GK and at least 3 DEF 2 MID and 1 ATT, from the current 15 player team
    # for each week, selects those starting 11 based on the most predicted points
    # then sum that predicted points of the 11 and sum over all weeks. This is the predicted FPL point output of this fixed team for the entire season
    def fitness(self, team):
        team_tuple = tuple(sorted(team))
        if team_tuple in self.fitness_cache:
            return self.fitness_cache[team_tuple]

        team_df = self.df[self.df["player_id"].isin(team)]
        counts = team_df["position"].value_counts()
        for pos, required in self.POSITION_LIMITS.items():
            if counts.get(pos, 0) != required:
                self.fitness_cache[team_tuple] = -1e6
                return -1e6

        if team_df["price"].sum() > self.BUDGET:
            self.fitness_cache[team_tuple] = -1e6
            return -1e6

        if (team_df["team_id"].value_counts() > self.MAX_TEAM_PLAYERS).any():
            self.fitness_cache[team_tuple] = -1e6
            return -1e6

        gk_df = team_df[team_df["position"] == "GK"]
        def_df = team_df[team_df["position"] == "DEF"]
        mid_df = team_df[team_df["position"] == "MID"]
        fwd_df = team_df[team_df["position"] == "FWD"]

        total_points = 0
        for week_col in self.week_pred_cols:
            start_gk = gk_df.nlargest(1, week_col)
            start_def = def_df.nlargest(3, week_col)
            start_mid = mid_df.nlargest(2, week_col)
            start_fwd = fwd_df.nlargest(1, week_col)

            used_idx = pd.concat([start_gk, start_def, start_mid, start_fwd]).index
            remaining = team_df.drop(used_idx)
            remaining = remaining[remaining["position"] != "GK"]
            start_extra = remaining.nlargest(4, week_col)

            starting_11 = pd.concat(
                [start_gk, start_def, start_mid, start_fwd, start_extra]
            )
            captain_idx = starting_11[week_col].idxmax()
            captain_points = starting_11.loc[captain_idx, week_col]

            week_points = starting_11[week_col].sum() + captain_points
            total_points += week_points

        self.fitness_cache[team_tuple] = total_points
        return total_points

    # generates a random team fitting the constraints of 2GK, 5 DEF, 5 MID, and 3 ATT
    def generate_random_team(self):
        team = []
        for pos, n in self.POSITION_LIMITS.items():
            players = self.df[self.df["position"] == pos]["player_id"].values
            team.extend(np.random.choice(players, n, replace=False))
        return team

    # randomly samples from the population (based on tournament_size), and selects the best parent based on fitness
    def selection(self, population, fitness_scores):
        selected = random.sample(
            list(zip(population, fitness_scores)), self.TOURNAMENT_SIZE
        )
        selected.sort(key=lambda x: x[1], reverse=True)
        return deepcopy(selected[0][0])

    # genetic operator for two teams:
    # for each position, take a slice of players from parent1 and parent2 and concatenate them
    # this ensures we keep the constraints of 2 GK, 5 DEF, 5 MID, and 3 ATT
    def genetic_operator(self, parent1, parent2):
        child = []
        i = 0
        for pos, n in self.POSITION_LIMITS.items():
            p1_pos = parent1[i : i + n]
            p2_pos = parent2[i : i + n]
            cut = random.randint(1, n - 1)
            child.extend(p1_pos[:cut] + p2_pos[cut:])
            i += n
        return child

    # random mutation for a team
    # for each position, if we select a number smaller than mutation rate, then select a random player of that position and replace with a new random player
    def mutate(self, team):
        i = 0
        for pos, n in self.POSITION_LIMITS.items():
            if random.random() < self.MUTATION_RATE:
                replace_idx = random.randint(0, n - 1)
                available_players = self.df[
                    (self.df["position"] == pos) & (~self.df["player_id"].isin(team))
                ]["player_id"].tolist()
                if available_players:
                    new_player = random.choice(available_players)
                    team_idx = i + replace_idx
                    team[team_idx] = new_player
            i += n
        return team

    # main train loop (runs the genetic algorithm, and finds the optimal roster)
    def run(self, verbose=True):
        population = [self.generate_random_team() for _ in range(self.POPULATION_SIZE)]
        best_team = None
        best_score = -np.inf
        best_weekly_avg_actual = -np.inf

        # for each generation, calculate fitness, populate via selection algorithm, and genetic operator, mutate, and kill based on fitness. Return the best team, best score, and best weekly average points
        for gen in range(self.NUM_GENERATIONS):
            fitness_scores = [self.fitness(t) for t in population]

            new_population = []
            while len(new_population) < self.POPULATION_SIZE // 2 + 1:
                parent1 = self.selection(population, fitness_scores)
                parent2 = self.selection(population, fitness_scores)
                child = self.genetic_operator(parent1, parent2)
                child = self.mutate(child)
                new_population.append(child)

            new_fitness = [self.fitness(t) for t in new_population]

            combined_population = population + new_population
            combined_fitness = fitness_scores + new_fitness
            sorted_idx = np.argsort(combined_fitness)[::-1]

            population = [
                combined_population[i] for i in sorted_idx[: self.POPULATION_SIZE]
            ]

            if combined_fitness[sorted_idx[0]] > best_score:
                best_score = combined_fitness[sorted_idx[0]]

                best_team = deepcopy(combined_population[sorted_idx[0]])

            current_best_df = self.df[self.df["player_id"].isin(best_team)]
            weekly_top11_pred = []
            weekly_top11_actual = []

            gk_df = current_best_df[current_best_df["position"] == "GK"]
            def_df = current_best_df[current_best_df["position"] == "DEF"]
            mid_df = current_best_df[current_best_df["position"] == "MID"]
            fwd_df = current_best_df[current_best_df["position"] == "FWD"]

            # this just loops over each week, and finds the best starting 11 (that fits the starting 11 constraints) and records that as the score for the week
            # so fitness is just this but for the predicted score rather than the actual score
            for week_pred_col, week_actual_col in zip(
                self.week_pred_cols, self.week_actual_cols
            ):
                start_gk = gk_df.nlargest(1, week_pred_col)
                start_def = def_df.nlargest(3, week_pred_col)
                start_mid = mid_df.nlargest(2, week_pred_col)
                start_fwd = fwd_df.nlargest(1, week_pred_col)

                used_idx = pd.concat([start_gk, start_def, start_mid, start_fwd]).index
                remaining = current_best_df.drop(used_idx)
                remaining = remaining[remaining["position"] != "GK"]
                start_extra = remaining.nlargest(4, week_pred_col)

                starting_11 = pd.concat(
                    [start_gk, start_def, start_mid, start_fwd, start_extra]
                )
                captain_idx = starting_11[week_pred_col].idxmax()
                captain_pred_points = starting_11.loc[captain_idx, week_pred_col]
                captain_actual_points = starting_11.loc[captain_idx, week_actual_col]

                weekly_team_pred = (
                    starting_11[week_pred_col].sum() + captain_pred_points
                )
                weekly_team_actual = (
                    starting_11[week_actual_col].sum() + captain_actual_points
                )

                weekly_top11_pred.append(weekly_team_pred)
                weekly_top11_actual.append(weekly_team_actual)

            current_weekly_avg_pred = np.mean(weekly_top11_pred)
            current_weekly_avg_actual = np.mean(weekly_top11_actual)
            if current_weekly_avg_actual > best_weekly_avg_actual:
                best_weekly_avg_actual = current_weekly_avg_actual

            if verbose:
                print(
                    f"Generation {gen+1}: Best Fitness = {best_score}, "
                    f"Current Weekly Avg Pred = {current_weekly_avg_pred:.2f}, "
                    f"Actual = {current_weekly_avg_actual:.2f}"
                )

        return best_team, best_score, best_weekly_avg_actual
