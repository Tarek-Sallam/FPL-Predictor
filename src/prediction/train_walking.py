import pandas as pd
import optuna
import xgboost as xgb

df = pd.read_csv("../data/features/features.csv")
cols_to_drop = ["player_id", "team_id", "match_id", "opponent_team_id", "season"]
db_path = "../optuna_study.db"
storage = f"sqlite:///{db_path}"
study_name = "xgboost_fpl_prediction"
study = optuna.load_study(study_name=study_name, storage=storage)
best_params = study.best_trial.params
print("Loaded best params:\n", best_params)

all_predictions = []

for year in range(2019, 2023):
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

    # The early stopping value 420 comes from validating using 2023 data for training from 2018-2022 season
    model = xgb.XGBRegressor(
        **xgb_params, tree_method="auto", early_stopping_rounds=None, n_estimators=420
    )

    model.fit(X_train, y_train, verbose=True)

    y_pred = model.predict(X_val)
    df_year = val[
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

    all_predictions.append(df_year)

df_out = pd.concat(all_predictions, ignore_index=True)

df_out.to_csv("../data/predictions/predictions_walking.csv", index=False)
print(f"\nPredictions saved! Total rows: {len(df_out)}")
