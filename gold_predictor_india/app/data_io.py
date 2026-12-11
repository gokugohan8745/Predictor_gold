import pandas as pd
from app.config import DATA_FILE, OPTIONAL_FEATURES, TARGETS

REQUIRED = ["date", *TARGETS]

def load_daily() -> pd.DataFrame:
    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Missing {DATA_FILE}. Add a permissioned daily CSV; see README."
        )
    df = pd.read_csv(DATA_FILE)
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"CSV missing required columns: {missing}")

    for col in OPTIONAL_FEATURES:
        if col not in df.columns:
            df[col] = pd.NA

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    for col in [*TARGETS, *OPTIONAL_FEATURES]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=["date"]).sort_values("date")
    df = df.drop_duplicates(subset=["date"], keep="last").reset_index(drop=True)

    for target in TARGETS:
        if (df[target].dropna() <= 0).any():
            raise ValueError(f"{target} contains non-positive prices.")
    return df
