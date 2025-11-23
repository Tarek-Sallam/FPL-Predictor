import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import mlflow
import mlflow.xgboost
from datetime import datetime

ROOT = "./data/features"


def load_features():
    features = pd.read_csv(f"{ROOT}/features.csv")
    return features


def split_data(features):
    # Split by season to prevent data leakage
    # Assuming season column is in format "2017-2018" or "2017"

    # Extract year from season for splitting
    features["season_year"] = features["season"].str.split("-").str[0].astype(int)

    # Define splits
    train_mask = (features["season_year"] >= 2018) & (features["season_year"] <= 2022)
    val_mask = features["season_year"] == 2023
    test_mask = features["season_year"] == 2024

    train_data = features[train_mask].copy()
    val_data = features[val_mask].copy()
    test_data = features[test_mask].copy()

    print(f"Train seasons: 2018-2022 ({len(train_data)} samples)")
    print(f"Val season: 2023 ({len(val_data)} samples)")
    print(f"Test season: 2024 ({len(test_data)} samples)")

    # Drop columns for X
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


def train_xgboost(X_train, y_train, X_val, y_val, params=None):
    if params is None:
        params = {
            "objective": "reg:squarederror",
            "max_depth": 6,
            "learning_rate": 0.1,
            "n_estimators": 100,
            "subsample": 0.8,
            "colsample_bytree": 0.8,
            "random_state": 42,
            "tree_method": "hist",
            "early_stopping_rounds": 10,
        }

    model = xgb.XGBRegressor(**params)

    model.fit(
        X_train,
        y_train,
        eval_set=[(X_train, y_train), (X_val, y_val)],
        verbose=True,
    )

    return model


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


def main():
    mlflow.set_experiment("fpl_points_prediction")

    print("Loading features...")
    features = load_features()

    print(f"Dataset shape: {features.shape}")

    print("\nSplitting data...")
    X_train, X_val, X_test, y_train, y_val, y_test = split_data(features)

    print(f"\nTrain set: {X_train.shape}")
    print(f"Val set:   {X_val.shape}")
    print(f"Test set:  {X_test.shape}")

    print(f"\nTarget distribution:")
    print(f"  Train - Mean: {y_train.mean():.2f}, Std: {y_train.std():.2f}")
    print(f"  Val   - Mean: {y_val.mean():.2f}, Std: {y_val.std():.2f}")
    print(f"  Test  - Mean: {y_test.mean():.2f}, Std: {y_test.std():.2f}")

    with mlflow.start_run(
        run_name=f"xgboost_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    ):
        # Log parameters
        params = {
            "objective": "reg:squarederror",
            "max_depth": 6,
            "learning_rate": 0.1,
            "n_estimators": 100,
            "subsample": 0.8,
            "colsample_bytree": 0.8,
        }
        mlflow.log_params(params)
        mlflow.log_param("test_size", 0.2)
        mlflow.log_param("val_size", 0.1)

        print("\nTraining XGBoost model...")
        model = train_xgboost(X_train, y_train, X_val, y_val, params)

        # Evaluate on all sets
        train_metrics = evaluate_model(model, X_train, y_train, "train")
        val_metrics = evaluate_model(model, X_val, y_val, "val")
        test_metrics = evaluate_model(model, X_test, y_test, "test")

        # Log all metrics
        mlflow.log_metrics({**train_metrics, **val_metrics, **test_metrics})

        # Log feature importance
        feature_importance = pd.DataFrame(
            {"feature": X.columns, "importance": model.feature_importances_}
        ).sort_values("importance", ascending=False)

        print("\nTop 20 Most Important Features:")
        print(feature_importance.head(20))

        # Save feature importance as artifact
        feature_importance.to_csv("feature_importance.csv", index=False)
        mlflow.log_artifact("feature_importance.csv")

        # Log the model
        mlflow.xgboost.log_model(model, "model")

        print(f"\nModel saved! Run 'mlflow ui' to view results.")
        print(f"Then navigate to http://localhost:5000")


if __name__ == "__main__":
    main()
