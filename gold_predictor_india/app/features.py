import numpy as np
import pandas as pd

def rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/period, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/period, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))

def add_features(df: pd.DataFrame, target: str) -> pd.DataFrame:
    out = df.copy().sort_values("date").reset_index(drop=True)
    price = pd.to_numeric(out[target], errors="coerce")

    out["ret_1"] = price.pct_change()
    for n in (3, 7, 14, 30, 60):
        out[f"momentum_{n}"] = price.pct_change(n)

    out["sma_20_gap"] = price / price.rolling(20).mean() - 1
    out["sma_50_gap"] = price / price.rolling(50).mean() - 1
    out["rsi_14"] = rsi(price, 14)

    ema12 = price.ewm(span=12, adjust=False).mean()
    ema26 = price.ewm(span=26, adjust=False).mean()
    macd = ema12 - ema26
    signal = macd.ewm(span=9, adjust=False).mean()
    out["macd_gap"] = (macd - signal) / price

    out["volatility_20"] = out["ret_1"].rolling(20).std()
    out["volatility_60"] = out["ret_1"].rolling(60).std()

    for col in ("xau_usd_oz", "usdinr", "mcx_close_inr_10g", "dxy", "real_yield"):
        if col in out.columns:
            s = pd.to_numeric(out[col], errors="coerce")
            out[f"{col}_ret_1"] = s.pct_change() if col != "real_yield" else s.diff()
            out[f"{col}_ret_5"] = s.pct_change(5) if col != "real_yield" else s.diff(5)

    # Technical trend estimate in return space; intentionally simple baseline.
    out["technical_return"] = (
        0.40 * out["momentum_7"].fillna(0) +
        0.35 * out["momentum_30"].fillna(0) +
        0.25 * out["sma_20_gap"].fillna(0)
    )
    return out
