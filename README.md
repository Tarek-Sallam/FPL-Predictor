# FPL Player Points Prediction

This repository contains a Fantasy Premier League (FPL) prediction model that estimates the number of points a player is likely to score in a given gameweek.

## Project Structure

```text
fin_models/
|--- prediction_model_2019.bin              # Prediction model trained with data from 2018-2019 season
|--- prediction_model_2020.bin              # Prediction model trained with data from 2018-2020 seasons
|--- prediction_model_2021.bin              # Prediction model trained with data from 2018-2021 seasons
|--- prediction_model_2022.bin              # Prediction model trained with data from 2018-2022 seasons
|--- prediction_model_2023.bin              # Prediction model trained with data from 2018-2023 seasons
|--- prediction_model_2024.bin              # Prediction model trained with data from 2018-2024 seasons
|--- prediction_model.bin                   # Trained prediction model from notebook prediction_model_train.ipynb
notebooks/
|--- dqn_optimization_train.ipynb           # Training the Deep Q-Network optimization model
|--- optimization_results.ipynb             # The results of the three optimization models (ILP, Genetic and DQN)
|--- prediction_model_results.ipynb         # The prediction model test results (various statistics)
|--- prediction_model_train.ipynb           # Training the prediction model
src/
|--- data/
|    |--- clean_fbref.py                    # Cleans raw data from FBref into database style csvs
|    |--- get_manager_dist.py               # Gets fpl manager samples for model comparison
|    |--- make_prices.py                    # Downloads and makes price csvs from the Github Data
|    |--- optimization_feature_creation.py  # Merges predictions + prices for the optimization models
|    |--- prediction_feature_creation.py    # Generates features for prediction
|    |--- scrape_fbref.py                   # Scrapes player and match data from FBref
|--- optimization/
|    |--- FPLDQNOptimizer.py                # The class for the Deep Q-Network Optimizer
|    |--- FPLGeneticAlgorithmOptimizer.py   # The class for the Genetic Algorithm Optimizer
|    |--- FPLILPOptimizer.py                # The class for the ILP Optimizer
|--- prediction/
|    |--- prediction_model.py               # Uses Optuna to find the optimal hyperparameters for prediction model
|    |--- train_walking.py                  # trains the prediction model for various windows (2018-2019, 2018-2020 etc)
sample_data/
# This folder contains a **SAMPLE** of the actual data used for training. I cannot include the full datasets in the repo due to the size (over 6gb). The samples here follow the same format used for the full datasets.
|--- dataset/
|    |--- games.csv                         # cleaned dataset of each premier league game from 2017-2018 through 2024-2025
|    |--- leagues.csv                       # cleaned dataset of league information for (almost) all leagues in the world
|    |--- player_games.csv                  # cleaned dataset of player per premier leauge game statistics for each game in games.csv
|    |--- player_seasons.csv                # cleaned dataset of player per season (any league) statistics for players.csv
|    |--- players.csv                       # cleaned dataset of player information (as long as they played in premier league at some point)
|    |--- team_seasons.csv                  # team performance per season (includes teams from each team in teams.csv)
|    |--- teams.csv                         # team information from each team in each league in leagues.csv
|--- manager_data/
|    |--- managers_avg_points               # sampled managers from FPL and their average weekly points
|--- optim_features/
|    |--- features.csv                      # the features used for training the optimization models. (predicted points and price per player per game)
|--- prediction_features/
|    |--- features.csv                      # the features used for training the prediction model. Includes statistics about player, team and opponent. Each example is player per game grain
|--- predictions
|    |--- predictions.csv                   # the outputted predictions by the prediction model. Each season predictions were predicted by the model trained on previous seasons (to prevent leakage)
|--- prices
|    |--- prices_2018.csv                   # the prices of each player for each week from the 2018-2019 season
|    |--- prices_2019.csv                   # the prices of each player for each week from the 2019-2020 season
|    |--- prices_2020.csv                   # the prices of each player for each week from the 2020-2021 season
|    |--- prices_2021.csv                   # the prices of each player for each week from the 2021-2022 season
|    |--- prices_2022.csv                   # the prices of each player for each week from the 2022-2023 season
|    |--- prices_2023.csv                   # the prices of each player for each week from the 2023-2024 season
|    |--- prices_2024.csv                   # the prices of each player for each week from the 2024-2025 season

```

## Data sources

- Player, team and league data: [FBRef](https://fbref.com/en/)
- Manager data: [Premier League](https://www.premierleague.com/en/)
- Player Price data: [vaastav Fantasy-Premier-League Github Repo](https://github.com/vaastav/Fantasy-Premier-League/tree/master/data)
