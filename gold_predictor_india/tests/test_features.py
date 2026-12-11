import pandas as pd
from app.features import add_features

def test_features_do_not_change_row_count():
    df = pd.DataFrame({
        "date": pd.date_range("2024-01-01", periods=100, freq="D"),
        "gold_999_inr_10g": [60000 + i * 10 for i in range(100)],
        "gold_916_inr_10g": [55000 + i * 9 for i in range(100)],
    })
    out = add_features(df, "gold_999_inr_10g")
    assert len(out) == len(df)
    assert "rsi_14" in out.columns
    assert "technical_return" in out.columns
