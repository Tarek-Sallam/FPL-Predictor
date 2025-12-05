# this script loads optimal hyperparams for xgboost fpl point prediction model
# then it creates models for each year from 2019 through 2024. The 2019 model is trained on 2018-2019 features and makes predictions for the 2019-2020 season
# Then the other models do the same (i.e. the 2023 model is trained on 2018-2023 features and makes predictions for the 2023-2024 season)

import pandas as pd
import optuna
import xgboost as xgb

df = pd.read_csv("./data/features/features.csv")
cols_to_drop = ["player_id", "team_id", "match_id", "opponent_team_id", "season"]
db_path = "./optuna_study.db"
storage = f"sqlite:///{db_path}"
study_name = "xgboost_fpl_prediction"
study = optuna.load_study(study_name=study_name, storage=storage)
best_params = study.best_trial.params
print("Loaded best params:\n", best_params)
players = pd.read_csv("./data/dataset/players.csv")
all_predictions = []

for year in range(2019, 2025):
    print(f"\nTraining for year {year}...")

    train = df[df["season"].str.split("-").str[0].astype(int) < year]
    X_train = train.drop(cols_to_drop, axis=1).drop("fpl_points", axis=1)
    y_train = train["fpl_points"]

    val = df[df["season"].str.split("-").str[0].astype(int) == year]
    X_val = val.drop(cols_to_drop, axis=1).drop("fpl_points", axis=1)
    y_val = val["fpl_points"]

    xgb_params = best_params.copy()
    xgb_params.setdefault("objective", "reg:squarederror")
    xgb_params.setdefault("eval_metric", "rmse")

    model = xgb.XGBRegressor(
        **xgb_params,
        tree_method="auto",
        early_stopping_rounds=None,
    )

    model.fit(X_train, y_train, verbose=True)

    y_pred = model.predict(X_val)
    df_val = val.copy()
    df_val["fpl_points_pred"] = y_pred

    df_val = df_val.merge(
        players[["player_id", "position"]], on=["player_id"], how="left"
    )

    def getpos(pos):
        if pd.isna(pos):
            return "FWD"
        pos_str = str(pos).upper()
        if "GK" in pos_str:
            return "GK"
        elif any(x in pos_str for x in ["DF", "DEF", "CB", "LB", "RB", "WB"]):
            return "DEF"
        elif any(x in pos_str for x in ["FW", "FWD"]):
            return "FWD"
        else:
            return "MID"

    df_val["position"] = df_val["position"].apply(getpos)
    df_year = df_val[
        [
            "player_id",
            "team_id",
            "match_id",
            "season",
            "current_week",
            "target_week",
            "position",
        ]
    ].copy()
    df_year["fpl_points"] = y_val.values
    df_year["fpl_points_pred"] = y_pred
    model.save_model(f"./fin_models/prediction_model_{year}.bin")
    all_predictions.append(df_year)

df_out = pd.concat(all_predictions, ignore_index=True)

df_out.to_csv("./data/predictions/predictions.csv", index=False)
print(f"\nPredictions saved! Total rows: {len(df_out)}")
