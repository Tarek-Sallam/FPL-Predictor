# FPL Player Points Prediction

This repository contains a Fantasy Premier League (FPL) prediction model that estimates the number of points a player is likely to score in a given gameweek.

## Project Structure

```text
fin_models/
|--- prediction_model.bin            # Trained prediction model
notebooks/
|--- model_run.ipynb                 # Notebook for running the prediction model
|--- prediction_model_results.ipynb  # Analysis of prediction results
|---prediction_model_train.ipynb    # Notebook for training the model
src/
|--- data/
|   |--- clean_fbref.py              # Cleans raw data from FBref
|   |--- get_manager_dist.py         # Processes manager-specific data
|   |---prediction_feature_creation.py  # Generates features for prediction
|   |---scrape_fbref.py             # Scrapes player and match data from FBref
|--- prediction_model.py             # Core prediction model code
```
