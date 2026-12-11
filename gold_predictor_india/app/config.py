from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_FILE = BASE_DIR / "data" / "raw" / "gold_daily.csv"
MODEL_DIR = BASE_DIR / "models"
HORIZONS = (1, 7, 30, 90)
TARGETS = ("gold_999_inr_10g", "gold_916_inr_10g")
OPTIONAL_FEATURES = (
    "xau_usd_oz", "usdinr", "mcx_close_inr_10g", "dxy", "real_yield"
)
