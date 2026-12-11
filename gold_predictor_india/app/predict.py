import joblib
import numpy as np
import pandas as pd
from app.config import MODEL_DIR
from app.features import add_features

def predict_latest(raw: pd.DataFrame, target: str, horizon: int) -> dict:
    key = f"{target}_h{horizon}"
    path = MODEL_DIR / f"{key}.joblib"
    if not path.exists():
        raise FileNotFoundError(f"Model not trained: {key}. Run python -m app.train")

    artifact = joblib.load(path)
    featured = add_features(raw, target)
    latest = featured.iloc[[-1]]
    X = latest.reindex(columns=artifact["feature_columns"])
    X = X.replace([np.inf, -np.inf], np.nan)

    ml_log_return = float(artifact["pipeline"].predict(X)[0])
    last_price = float(latest[target].iloc[0])

    # Initial transparent blend. Replace 0.80/0.20 with weights selected
    # exclusively on rolling validation folds before production use.
    technical_return = float(latest["technical_return"].fillna(0).iloc[0])
    ml_weight, technical_weight = 0.80, 0.20
    hybrid_log_return = ml_weight * ml_log_return + technical_weight * technical_return
    forecast = last_price * float(np.exp(hybrid_log_return))

    return {
        "target": target,
        "horizon_calendar_days": horizon,
        "as_of": str(latest["date"].iloc[0].date()),
        "last_price_inr_per_10g": last_price,
        "predicted_price_inr_per_10g": forecast,
        "predicted_return_pct": (np.exp(hybrid_log_return) - 1) * 100,
        "ml_return_pct": (np.exp(ml_log_return) - 1) * 100,
        "technical_trend_return_pct": (np.exp(technical_return) - 1) * 100,
        "blend_weights": {"ml": ml_weight, "technical": technical_weight},
        "model_trained_through": artifact["trained_through"],
        "warning": "Point forecast only; prediction intervals and calibrated probabilities are not included yet."
    }
