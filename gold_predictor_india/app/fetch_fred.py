"""Download selected FRED daily macro series as a CSV.

FRED graph CSV endpoints are used for public series retrieval. Respect FRED
terms and source attribution. If the endpoint changes or blocks automated use,
download the series CSV manually from FRED and place it in data/raw/source.
"""
from pathlib import Path
import io
import pandas as pd
import requests

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "data" / "raw" / "source" / "macro.csv"
START = "2021-12-11"
END = "2026-12-11"
SERIES = {
    "DTWEXBGS": "dxy",       # trade-weighted U.S. dollar index, broad goods/services
    "DFII10": "real_yield",  # 10-year TIPS real yield, percent
}

def fetch_series(series_id: str, output_name: str) -> pd.DataFrame:
    url = (
        "https://fred.stlouisfed.org/graph/fredgraph.csv"
        f"?id={series_id}&cosd={START}&coed={END}"
    )
    response = requests.get(url, timeout=30, headers={"User-Agent": "GoldPredictorIndia/0.1"})
    response.raise_for_status()
    df = pd.read_csv(io.StringIO(response.text))
    if len(df.columns) < 2:
        raise ValueError(f"Unexpected FRED CSV for {series_id}: {df.columns.tolist()}")
    df = df.iloc[:, :2]
    df.columns = ["date", output_name]
    df[output_name] = pd.to_numeric(df[output_name], errors="coerce")
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    return df.dropna(subset=["date"])

def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    merged = None
    for sid, name in SERIES.items():
        frame = fetch_series(sid, name)
        merged = frame if merged is None else merged.merge(frame, on="date", how="outer")
    merged = merged.sort_values("date")
    merged["date"] = merged["date"].dt.strftime("%Y-%m-%d")
    merged.to_csv(OUT, index=False)
    print(f"Saved {len(merged)} macro observations to {OUT}")

if __name__ == "__main__":
    main()
