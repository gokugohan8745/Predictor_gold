from fastapi import FastAPI, HTTPException
from app.config import HORIZONS, TARGETS
from app.data_io import load_daily
from app.predict import predict_latest

app = FastAPI(title="Gold Predictor India", version="0.1.0")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/forecast")
def forecast():
    try:
        raw = load_daily()
        results = []
        for target in TARGETS:
            for horizon in HORIZONS:
                try:
                    results.append(predict_latest(raw, target, horizon))
                except FileNotFoundError:
                    continue
        if not results:
            raise HTTPException(503, "No trained models. Run python -m app.train.")
        return {"market": "India", "unit": "INR per 10 grams", "forecasts": results}
    except FileNotFoundError as exc:
        raise HTTPException(503, str(exc))
    except Exception as exc:
        raise HTTPException(500, str(exc))
