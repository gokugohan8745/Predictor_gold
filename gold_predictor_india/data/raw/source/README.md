# Phase 1 free-source pipeline

Run from the project root:

```bash
pip install -r requirements.txt
python -m app.fetch_free_data
```

The downloader creates `data/raw/gold_daily.csv` and `data/processed/phase1_quality_report.json`.

Sources:
- Gold: [Crystal Ball Markets historical XAU/USD CSV](https://crystalballmarkets.com/markets/data/xauusd-since-1999.csv). This is a once-daily central-bank reference rate in USD per troy ounce, not an intraday trading quote. Its terms require a visible, unchanged link to [Rates by Crystal Ball Markets](https://crystalballmarkets.com/markets) wherever these figures are displayed. No resale as a data feed.
- USD/INR: [RBI Forex Reference Rates Archive on Zenodo](https://zenodo.org/records/23076503), community-maintained archive, CC0. Validate against RBI/FBIL official records before production use.
- Macro: [FRED DTWEXBGS](https://fred.stlouisfed.org/series/DTWEXBGS) and [FRED DFII10](https://fred.stlouisfed.org/series/DFII10). Cite FRED / the Federal Reserve and review the series notes.

Calculated prices:
- 24K indicative INR/10g = XAU/USD (USD/troy oz) × USD/INR ÷ 31.1034768 × 10.
- 22K indicative INR/10g = 24K × 22/24.

These are **not IBJA rates or jeweller quotes**. They exclude Indian import duties, GST, local premiums and making charges. FX and macro observations are joined backward-only with a maximum five-calendar-day tolerance. No weekend/holiday gold observations are invented.
