# FPL Player Points Prediction

This repository contains a Fantasy Premier League (FPL) prediction model that estimates the number of points a player is likely to score in a given gameweek.

## Project Structure

```text
fin_models/
|--- prediction_model.bin                # Trained prediction model
notebooks/
|--- prediction_model_results.ipynb      # Prediction test results
|--- prediction_model_train.ipynb        # Training the prediction model
src/
|--- data/
|   |--- clean_fbref.py                  # Cleans raw data from FBref
|   |--- get_manager_dist.py             # Gets fpl manager samples for model comparison
|   |--- prediction_feature_creation.py  # Generates features for prediction
|   |--- scrape_fbref.py                 # Scrapes player and match data from FBref
|--- prediction_model.py                 # Prediction model training and hyperparam optimization
```
