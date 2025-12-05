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
```

## Data sources

- Player, team and league data: [FBRef](https://fbref.com/en/)
- Manager data: [Premier League](https://www.premierleague.com/en/)
- Player Price data: [vaastav Fantasy-Premier-League Github Repo](https://github.com/vaastav/Fantasy-Premier-League/tree/master/data)
