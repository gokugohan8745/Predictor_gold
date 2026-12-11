import json
import joblib
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.pipeline import Pipeline
from xgboost import XGBRegressor

from app.config import HORIZONS, MODEL_DIR, TARGETS
from app.data_io import load_daily
from app.features import add_features

def make_xy(featured: pd.DataFrame, target: str, horizon: int):
    # Calendar horizon maps to first available observation on/after target date.
    dates = featured["date"]
    future_dates = dates + pd.to_timedelta(horizon, unit="D")
    future_idx = dates.searchsorted(future_dates, side="left")
    valid = future_idx < len(featured)

    future_price = pd.Series(np.nan, index=featured.index, dtype=float)
    valid_positions = np.flatnonzero(valid)
    future_price.iloc[valid_positions] = (
        featured[target].iloc[future_idx[valid_positions]].to_numpy()
    )
    y = np.log(future_price / featured[target])
    feature_cols = [
        c for c in featured.columns
        if c not in ("date", *TARGETS, "technical_return")
        and pd.api.types.is_numeric_dtype(featured[c])
    ]
    X = featured[feature_cols].replace([np.inf, -np.inf], np.nan)
    valid_rows = y.notna() & featured[target].notna()
    valid_positions = np.flatnonzero(valid_rows.to_numpy())
    rows = featured.loc[valid_rows].copy()
    rows["label_end_date"] = dates.iloc[future_idx[valid_positions]].to_numpy()
    return X.loc[valid_rows], y.loc[valid_rows], rows, feature_cols

def run_training():
    raw = load_daily()
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    report = {}

    for target in TARGETS:
        featured = add_features(raw, target)
        for horizon in HORIZONS:
            X, y, rows, cols = make_xy(featured, target, horizon)
            if len(X) < 250:
                print(f"SKIP {target} h={horizon}: only {len(X)} usable rows")
                continue

            split = int(len(X) * 0.80)
            test_start_date = rows["date"].iloc[split]
            # Purge training rows whose future label reaches into the test period.
            train_mask = rows["label_end_date"] < test_start_date
            X_train, X_test = X.loc[train_mask], X.iloc[split:]
            y_train, y_test = y.loc[train_mask], y.iloc[split:]
            if len(X_train) < 100 or len(X_test) < 20:
                print(f"SKIP {target} h={horizon}: insufficient rows after purge")
                continue

            pipeline = Pipeline([
                ("imputer", SimpleImputer(strategy="median", add_indicator=True)),
                ("model", XGBRegressor(
                    n_estimators=500, max_depth=3, learning_rate=0.025,
                    subsample=0.85, colsample_bytree=0.85,
                    reg_lambda=5, objective="reg:squarederror",
                    random_state=42, n_jobs=2
                ))
            ])
            pipeline.fit(X_train, y_train)
            pred = pipeline.predict(X_test)

            # Naive zero-return baseline: future price equals current price.
            current_prices = rows[target].iloc[split:].to_numpy()
            actual_prices = current_prices * np.exp(y_test.to_numpy())
            predicted_prices = current_prices * np.exp(pred)
            baseline_prices = current_prices

            mae = float(mean_absolute_error(actual_prices, predicted_prices))
            rmse = float(np.sqrt(mean_squared_error(actual_prices, predicted_prices)))
            baseline_mae = float(mean_absolute_error(actual_prices, baseline_prices))

            key = f"{target}_h{horizon}"
            model_path = MODEL_DIR / f"{key}.joblib"
            joblib.dump({
                "pipeline": pipeline,
                "feature_columns": cols,
                "target": target,
                "horizon_days": horizon,
                "trained_through": str(rows.loc[train_mask, "date"].iloc[-1].date())
            }, model_path)

            report[key] = {
                "test_rows": len(X_test),
                "mae_inr_per_10g": mae,
                "rmse_inr_per_10g": rmse,
                "naive_mae_inr_per_10g": baseline_mae,
                "beats_naive_mae": mae < baseline_mae
            }
            print(key, report[key])

    (MODEL_DIR / "evaluation.json").write_text(json.dumps(report, indent=2))
    print(f"Saved models and report under {MODEL_DIR}")

if __name__ == "__main__":
    run_training()
