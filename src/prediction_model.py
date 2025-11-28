import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import mlflow
import mlflow.xgboost
import optuna
from datetime import datetime
import os

ROOT = "./data/features"
ARTIFACTS_DIR = "./artifacts"


def load_features():
    features = pd.read_csv(f"{ROOT}/features.csv")
    return features


def split_data_temporal(features):
    features["season_year"] = features["season"].str.split("-").str[0].astype(int)

    train_mask = (features["season_year"] >= 2018) & (features["season_year"] <= 2022)
    val_mask = features["season_year"] == 2023
    test_mask = features["season_year"] == 2024

    train_data = features[train_mask].copy()
    val_data = features[val_mask].copy()
    test_data = features[test_mask].copy()

    print(f"Train seasons: 2018-2022 ({len(train_data)} samples)")
    print(f"Val season: 2023 ({len(val_data)} samples)")
    print(f"Test season: 2024 ({len(test_data)} samples)")

    cols_to_drop = [
        "player_id",
        "team_id",
        "match_id",
        "opponent_team_id",
        "season",
        "season_year",
        "target_week",
        "referee",
        "fpl_points",
    ]

    cols_to_drop = [col for col in cols_to_drop if col in features.columns]

    X_train = train_data.drop(columns=cols_to_drop).fillna(0)
    y_train = train_data["fpl_points"]

    X_val = val_data.drop(columns=cols_to_drop).fillna(0)
    y_val = val_data["fpl_points"]

    X_test = test_data.drop(columns=cols_to_drop).fillna(0)
    y_test = test_data["fpl_points"]

    return X_train, X_val, X_test, y_train, y_val, y_test


def evaluate_model(model, X, y, dataset_name=""):
    y_pred = model.predict(X)

    mse = mean_squared_error(y, y_pred)
    rmse = np.sqrt(mse)
    mae = mean_absolute_error(y, y_pred)
    r2 = r2_score(y, y_pred)

    metrics = {
        f"{dataset_name}_mse": mse,
        f"{dataset_name}_rmse": rmse,
        f"{dataset_name}_mae": mae,
        f"{dataset_name}_r2": r2,
    }

    print(f"\n{dataset_name.upper()} Metrics:")
    print(f"  MSE:  {mse:.4f}")
    print(f"  RMSE: {rmse:.4f}")
    print(f"  MAE:  {mae:.4f}")
    print(f"  R2:   {r2:.4f}")

    return metrics


def objective(trial, X_train, y_train, X_val, y_val):
    # Define hyperparameter search space
    params = {
        "objective": "reg:squarederror",
        "tree_method": "hist",
        "random_state": 42,
        "n_jobs": -1,
        "early_stopping_rounds": 20,  # Move it here
        # Hyperparameters to tune
        "max_depth": trial.suggest_int("max_depth", 3, 12),
        "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3, log=True),
        "n_estimators": trial.suggest_int("n_estimators", 100, 500),
        "subsample": trial.suggest_float("subsample", 0.6, 1.0),
        "colsample_bytree": trial.suggest_float("colsample_bytree", 0.6, 1.0),
        "min_child_weight": trial.suggest_int("min_child_weight", 1, 10),
        "gamma": trial.suggest_float("gamma", 0, 0.5),
        "reg_alpha": trial.suggest_float("reg_alpha", 0, 1.0),
        "reg_lambda": trial.suggest_float("reg_lambda", 0, 1.0),
    }

    # Train model
    model = xgb.XGBRegressor(**params)
    model.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)

    # Evaluate on validation set
    y_pred = model.predict(X_val)
    rmse = np.sqrt(mean_squared_error(y_val, y_pred))

    # Log additional metrics as trial user attributes
    mae = mean_absolute_error(y_val, y_pred)
    r2 = r2_score(y_val, y_pred)
    trial.set_user_attr("mae", mae)
    trial.set_user_attr("r2", r2)

    return rmse


def main():
    os.makedirs(ARTIFACTS_DIR, exist_ok=True)

    mlflow.set_tracking_uri("sqlite:///mlflow.db")
    mlflow.set_experiment("fpl_optuna_optimization")

    print("Loading features...")
    features = load_features()

    print("\nSplitting data temporally...")
    X_train, X_val, X_test, y_train, y_val, y_test = split_data_temporal(features)

    print(f"\nTrain set: {X_train.shape}")
    print(f"Val set:   {X_val.shape}")
    print(f"Test set:  {X_test.shape}")

    print("\nStarting Optuna hyperparameter optimization...")
    print("=" * 70)
    print("Monitor real-time:")
    print("  optuna-dashboard sqlite:///optuna_study.db")
    print("Then open: http://localhost:8080")
    print("=" * 70)

    study = optuna.create_study(
        direction="minimize",
        study_name="xgboost_fpl_prediction",
        storage="sqlite:///optuna_study.db",
        load_if_exists=True,
        sampler=optuna.samplers.TPESampler(seed=42),
    )

    study.optimize(
        lambda trial: objective(trial, X_train, y_train, X_val, y_val),
        n_trials=100,
        show_progress_bar=True,
        n_jobs=1,
    )

    print("\n" + "=" * 70)
    print("Optimization Complete!")
    print("=" * 70)
    print(f"\nBest trial: {study.best_trial.number}")
    print(f"Best RMSE: {study.best_trial.value:.4f}")
    if "mae" in study.best_trial.user_attrs:
        print(f"Best MAE: {study.best_trial.user_attrs['mae']:.4f}")
    if "r2" in study.best_trial.user_attrs:
        print(f"Best R2: {study.best_trial.user_attrs['r2']:.4f}")

    print("\nBest hyperparameters:")
    for key, value in study.best_params.items():
        print(f"  {key}: {value}")

    with mlflow.start_run(
        run_name=f"best_optuna_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    ):

        best_params = study.best_params.copy()
        best_params.update(
            {
                "objective": "reg:squarederror",
                "tree_method": "hist",
                "random_state": 42,
                "n_jobs": -1,
            }
        )

        # Log parameters
        mlflow.log_params(best_params)
        mlflow.log_param("n_trials", len(study.trials))
        mlflow.log_param("best_trial_number", study.best_trial.number)
        mlflow.log_param("optuna_study_name", "xgboost_fpl_prediction")

        print("\nTraining final model with best parameters...")
        best_model = xgb.XGBRegressor(**best_params)
        best_model.fit(
            X_train,
            y_train,
            eval_set=[(X_train, y_train), (X_val, y_val)],
            verbose=True,
        )

        # Evaluate on all sets
        train_metrics = evaluate_model(best_model, X_train, y_train, "train")
        val_metrics = evaluate_model(best_model, X_val, y_val, "val")
        test_metrics = evaluate_model(best_model, X_test, y_test, "test")

        mlflow.log_metrics({**train_metrics, **val_metrics, **test_metrics})

        # Save optimization history
        optimization_history = pd.DataFrame(
            {
                "trial": [t.number for t in study.trials],
                "value": [t.value for t in study.trials],
                "params": [str(t.params) for t in study.trials],
                "mae": [t.user_attrs.get("mae", None) for t in study.trials],
                "r2": [t.user_attrs.get("r2", None) for t in study.trials],
            }
        )

        history_path = os.path.join(ARTIFACTS_DIR, "optimization_history.csv")
        optimization_history.to_csv(history_path, index=False)
        mlflow.log_artifact(history_path)

        # Log feature importance
        feature_importance = pd.DataFrame(
            {"feature": X_train.columns, "importance": best_model.feature_importances_}
        ).sort_values("importance", ascending=False)

        print("\nTop 20 Most Important Features:")
        print(feature_importance.head(20))

        feature_importance_path = os.path.join(ARTIFACTS_DIR, "feature_importance.csv")
        feature_importance.to_csv(feature_importance_path, index=False)
        mlflow.log_artifact(feature_importance_path)

        # Log the model
        mlflow.xgboost.log_model(best_model, "model")

        print(f"\nBest model saved!")
        print(f"\nView results:")
        print(f"  MLflow UI: run `mlflow ui` then go to http://localhost:5000")
        print(
            f"  Optuna UI: run `optuna-dashboard sqlite:///optuna_study.db` then go tohttp://localhost:8080"
        )


if __name__ == "__main__":
    main()
