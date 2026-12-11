# Gold Predictor India — starter project

A research-oriented daily forecasting scaffold for indicative Indian 24K (999) and 22K (916) gold prices. It is designed for 1, 7, 30 and 90 calendar-day horizons.

## Important
- This is a starter, not a validated trading system or investment advice.
- The free Phase 1 downloader is `python -m app.fetch_free_data`.
- The calculated Indian prices are indicative proxies, not official IBJA rates or jeweller retail prices.
- All rows must be daily, dated in ISO format, and use INR per 10 grams for Indian prices.
- Do not fill missing market observations with zero. Leave them blank and inspect gaps.
- The starter model uses the next available trading observation at or after each
  calendar horizon. For production, explicitly define holiday/calendar rules.
- The initial hybrid blend is 80% ML / 20% technical as a transparent placeholder.
  Tune weights only on rolling validation folds; do not assume these are optimal.
- Do not interpret example/sample data as actual current prices.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Create `data/raw/gold_daily.csv` with these columns:

`date,gold_999_inr_10g,gold_916_inr_10g,xau_usd_oz,usdinr,mcx_close_inr_10g,dxy,real_yield`

Required target columns:
- `date`
- `gold_999_inr_10g`
- `gold_916_inr_10g`

Optional feature columns can be blank. The pipeline preserves missing values and
uses only available columns. Do not use zero as a missing-value substitute.

Train:
```bash
python -m app.train
```

Run API:
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open `/docs` for API documentation.

## Data source plan

1. IBJA: use published benchmark rates / a permitted data arrangement for 999 and 916.
2. MCX: use official historical/EOD data or a licensed vendor feed for futures OHLC,
   volume and open interest.
3. RBI/FBIL: daily USD/INR reference rate. Note publication time and avoid look-ahead.
4. GoldPrice.org: use an authorized data export/feed only; do not scrape private
   endpoints or assume the displayed page grants automated reuse rights.
5. FRED: real yields and other US macro series; store observation date and release
   date separately when available.
6. World Gold Council: lower-frequency demand/central-bank information. Forward-fill
   only after the actual publication date, not the period the data describes.

## Data timing and leakage controls

- Store `observed_at`, `published_at`, `source`, `unit`, `purity`, and `license_note`
  in a production database.
- At prediction time, use only data published by that timestamp.
- Never randomly shuffle time-series rows.
- Never fit scalers/imputers on the full dataset before the time split.
- Compare forecasts against naive last-price and drift baselines.
- Save each prediction with its creation timestamp, model version and input cutoff.

## Evaluation

The included chronological holdout is a first smoke test, not a full walk-forward
backtest. Before relying on the system, run rolling-origin backtests across several
market regimes and report:
- MAE and RMSE in INR/10g
- MAPE (with care around denominators)
- directional accuracy
- interval coverage (after adding calibrated prediction intervals)
- performance by horizon, purity and market regime

Use trading-day horizons if that is what users actually need; this starter uses
calendar horizons mapped to the next available observation.

## Phase 1: download the free five-year dataset

From the project root, run:

```bash
python -m app.fetch_free_data
```

The script downloads XAU/USD, USD/INR, DXY and the US 10-year real yield, aligns external observations backward-only, and writes:
- `data/raw/gold_daily.csv`
- `data/processed/phase1_quality_report.json`

Inspect the quality report before training. It reports the actual date coverage and missing values. If a source changes its CSV schema or blocks downloads, the script will stop with an error rather than fabricate data.

**Important:** the output target columns `gold_999_inr_10g` and `gold_916_inr_10g` are calculated indicative prices, not official Indian benchmark rates. The app must preserve that label in charts and forecast responses.
