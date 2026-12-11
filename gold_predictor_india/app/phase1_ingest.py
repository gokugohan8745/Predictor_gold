"""Normalize permissioned source CSVs into the Phase 1 daily dataset.

Expected files under data/raw/source:
  ibja.csv: date,gold_999_inr_10g,gold_916_inr_10g
  xau.csv: date,xau_usd_oz
  fx.csv: date,usdinr
  mcx.csv: date,mcx_close_inr_10g
  macro.csv: date,dxy,real_yield

IBJA rates must be the same session convention (prefer PM) and INR per 10g.
Do not use a retail jewellery quote as an IBJA benchmark.
"""
from pathlib import Path
import json
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
SOURCE = BASE / "data" / "raw" / "source"
OUTPUT = BASE / "data" / "raw" / "gold_daily.csv"
REPORT = BASE / "data" / "processed" / "phase1_quality_report.json"

SPECS = {
    "ibja.csv": ["gold_999_inr_10g", "gold_916_inr_10g"],
    "xau.csv": ["xau_usd_oz"],
    "fx.csv": ["usdinr"],
    "mcx.csv": ["mcx_close_inr_10g"],
    "macro.csv": ["dxy", "real_yield"],
}

def load_source(filename: str, value_columns: list[str]) -> pd.DataFrame | None:
    path = SOURCE / filename
    if not path.exists():
        return None
    df = pd.read_csv(path)
    required = {"date", *value_columns}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"{path.name}: missing columns {sorted(missing)}")
    df = df[["date", *value_columns]].copy()
    df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.normalize()
    for col in value_columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["date"]).sort_values("date")
    if df["date"].duplicated().any():
        duplicates = df.loc[df["date"].duplicated(False), "date"].dt.strftime("%Y-%m-%d").tolist()
        raise ValueError(f"{filename}: duplicate dates found: {duplicates[:10]}. "
                         "Resolve AM/PM or contract-expiry duplicates before merging.")
    return df

def main():
    SOURCE.mkdir(parents=True, exist_ok=True)
    (BASE / "data" / "processed").mkdir(parents=True, exist_ok=True)

    master = load_source("ibja.csv", SPECS["ibja.csv"])
    if master is None:
        raise FileNotFoundError(
            f"Required benchmark file missing: {SOURCE / 'ibja.csv'}. "
            "Obtain an authorized IBJA historical export or use another clearly "
            "identified Indian benchmark source."
        )

    for filename, columns in SPECS.items():
        if filename == "ibja.csv":
            continue
        frame = load_source(filename, columns)
        if frame is not None:
            master = master.merge(frame, on="date", how="left", validate="one_to_one")

    master = master.sort_values("date").reset_index(drop=True)
    for col in SPECS["ibja.csv"]:
        if master[col].isna().any():
            pass
        if (master[col].dropna() <= 0).any():
            raise ValueError(f"{col} contains zero/negative values.")

    start = pd.Timestamp("2021-12-11")
    end = pd.Timestamp("2026-12-11")
    master = master[(master["date"] >= start) & (master["date"] <= end)]

    ordered = [
        "date", "gold_999_inr_10g", "gold_916_inr_10g", "xau_usd_oz",
        "usdinr", "mcx_close_inr_10g", "dxy", "real_yield"
    ]
    for col in ordered:
        if col not in master:
            master[col] = pd.NA
    master = master[ordered]
    master["date"] = master["date"].dt.strftime("%Y-%m-%d")
    master.to_csv(OUTPUT, index=False)

    numeric = [c for c in ordered if c != "date"]
    report = {
        "rows": int(len(master)),
        "date_min": master["date"].min() if len(master) else None,
        "date_max": master["date"].max() if len(master) else None,
        "missing_by_column": {c: int(master[c].isna().sum()) for c in numeric},
        "source_files_found": [f for f in SPECS if (SOURCE / f).exists()],
        "notes": [
            "IBJA 999/916 are the benchmark target series.",
            "Other sources are left-joined; missing values are not fabricated.",
            "No forward-fill is applied in this ingestion stage.",
            "All gold prices in this output are INR per 10 grams except xau_usd_oz."
        ]
    }
    REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Wrote {OUTPUT}")
    print(f"Wrote {REPORT}")
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
