from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def test_predictions_have_two_columns():
    p = pd.read_csv(ROOT / "predictions/holdout_predictions.csv")
    assert list(p.columns) == ["record_id", "prediction"]


def test_predictions_cover_every_holdout_row():
    p = pd.read_csv(ROOT / "predictions/holdout_predictions.csv")
    h = pd.read_csv(ROOT / "data/raw/holdout_features.csv")
    assert set(p["record_id"]) == set(h["record_id"])
    assert p["prediction"].notna().all()
