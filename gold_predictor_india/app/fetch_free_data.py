"""Fetch free XAU/USD, RBI/FBIL USD-INR and FRED macro data; build indicative India prices."""
from datetime import date
from pathlib import Path
from io import StringIO
import json, re
import pandas as pd
import requests

BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "data/raw"
OUT = RAW / "gold_daily.csv"
REPORT = BASE / "data/processed/phase1_quality_report.json"
URLS = {
    "gold": "https://crystalballmarkets.com/markets/data/xauusd-since-1999.csv",
    "fx": "https://zenodo.org/records/23076503/files/rbi_forex_reference_rates_wide.csv?download=1",
    "macro": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DTWEXBGS,DFII10",
}
GRAMS_PER_TROY_OUNCE = 31.1034768


def fetch(url: str) -> pd.DataFrame:
    r = requests.get(url, headers={"User-Agent": "GoldPredictorIndia/0.1"}, timeout=60)
    r.raise_for_status()
    return pd.read_csv(StringIO(r.text))


def col(df: pd.DataFrame, *names: str) -> str:
    lookup = {re.sub(r"[^a-z0-9]", "", str(c).lower()): c for c in df.columns}
    for name in names:
        key = re.sub(r"[^a-z0-9]", "", name.lower())
        if key in lookup:
            return lookup[key]
    raise ValueError(f"Missing expected column {names}; source columns are {list(df.columns)}")


def dates(s: pd.Series) -> pd.Series:
    return pd.to_datetime(s, errors="coerce", utc=True).dt.tz_convert(None).dt.normalize()


def normalize_gold(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame({"date": dates(df[col(df, "date", "observation_date")]),
                        "xau_usd_oz": pd.to_numeric(df[col(df, "rate", "close", "price", "gold")], errors="coerce")})
    out = out.dropna().sort_values("date")
    return out[out.xau_usd_oz > 0].drop_duplicates("date", keep="last")


def normalize_fx(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame({"date": dates(df[col(df, "date", "observation_date")]),
                        "usdinr": pd.to_numeric(df[col(df, "USD", "US Dollar", "USDINR", "USD/INR")], errors="coerce")})
    out = out.dropna().sort_values("date")
    return out[out.usdinr > 0].drop_duplicates("date", keep="last")


def normalize_macro(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame({"date": dates(df[col(df, "observation_date", "date")]),
                        "dxy": pd.to_numeric(df[col(df, "DTWEXBGS")], errors="coerce"),
                        "real_yield": pd.to_numeric(df[col(df, "DFII10")], errors="coerce")})
    return out.dropna(subset=["date"]).sort_values("date").drop_duplicates("date", keep="last")


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    (BASE / "data/processed").mkdir(parents=True, exist_ok=True)
    print("Fetching gold history...")
    gold = normalize_gold(fetch(URLS["gold"]))

    print("Fetching RBI/FBIL USD-INR archive...")
    fx = normalize_fx(fetch(URLS["fx"]))

    print("Fetching FRED macro data...")
    macro = normalize_macro(fetch(URLS["macro"]))

    # Backward-only as-of alignment prevents future observations leaking into history.
    data = pd.merge_asof(gold, fx, on="date", direction="backward", tolerance=pd.Timedelta(days=5))
    data = pd.merge_asof(data, macro, on="date", direction="backward", tolerance=pd.Timedelta(days=5))
    data["gold_999_inr_10g"] = data.xau_usd_oz * data.usdinr / GRAMS_PER_TROY_OUNCE * 10
    data["gold_916_inr_10g"] = data.gold_999_inr_10g * (22 / 24)
    data["price_type"] = "indicative_calculated_excluding_duties_taxes_premiums"

    end = pd.Timestamp(date.today())
    start = end - pd.DateOffset(years=5)
    data = data[(data.date >= start) & (data.date <= end)].copy()
    data["date"] = data.date.dt.strftime("%Y-%m-%d")
    columns = ["date", "gold_999_inr_10g", "gold_916_inr_10g", "xau_usd_oz", "usdinr", "dxy", "real_yield", "price_type"]
    data[columns].to_csv(OUT, index=False)

    numeric = [c for c in columns if c not in ("date", "price_type")]
    report = {
        "rows": int(len(data)), "date_min": data.date.min() if len(data) else None,
        "date_max": data.date.max() if len(data) else None,
        "missing_by_column": {c: int(data[c].isna().sum()) for c in numeric},
        "source_urls": URLS,
        "calculation": "24K INR/10g = XAUUSD * USDINR / 31.1034768 * 10; 22K = 24K * 22/24.",
        "limitations": [
            "Indicative calculated prices, not official IBJA rates or jeweller retail quotes.",
            "Excludes Indian import duties, GST, local premiums and making charges.",
            "FX and macro observations are backward-as-of joined for at most five calendar days.",
            "No weekend/holiday gold prices are fabricated.",
            "Validate the community-maintained RBI/FBIL archive against official records before publication.",
        ],
        "attribution": "Display a visible unchanged link to https://crystalballmarkets.com/markets wherever its historical gold data is shown.",
    }
    REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Saved {len(data):,} rows: {OUT}")
    print(f"Quality report: {REPORT}")
    print(json.dumps({k: report[k] for k in ("rows", "date_min", "date_max", "missing_by_column")}, indent=2))


if __name__ == "__main__":
    main()
