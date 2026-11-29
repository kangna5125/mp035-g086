"""Stage 4: PSI per numeric column and v1 MAE per station_zone on later.csv.

Run from the repository root:
    python -m mp035.monitoring
"""
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error

from mp035.cleaning import clean, load_raw
from mp035.config import ROOT, load_params

DRIFT_COLUMNS = [
    "pm25_today",
    "wind_kmph",
    "humidity_pct",
    "temp_c",
    "traffic_index",
    "stubble_fires",
]


def psi(expected, actual, bins=10):
    """Population Stability Index between two samples, using bins from the expected sample."""
    edges = np.percentile(expected, np.linspace(0, 100, bins + 1))
    edges[0] = -np.inf
    edges[-1] = np.inf
    expected_pct = np.histogram(expected, bins=edges)[0] / len(expected)
    actual_pct = np.histogram(actual, bins=edges)[0] / len(actual)
    expected_pct = np.clip(expected_pct, 1e-6, None)
    actual_pct = np.clip(actual_pct, 1e-6, None)
    return float(np.sum((actual_pct - expected_pct) * np.log(actual_pct / expected_pct)))


def main():
    params = load_params()
    m = params["model"]
    features = m["features_numeric"] + m["features_categorical"]

    train = clean(load_raw())
    later = pd.read_csv(ROOT / params["paths"]["later_csv"])

    scores = {c: psi(train[c], later[c]) for c in DRIFT_COLUMNS}
    print("PSI, cleaned train vs later.csv:")
    for c, v in scores.items():
        print(f"  {c}: {v:.4f}")
    print(f"most_drifted_feature: {max(scores, key=scores.get)}")

    model = joblib.load(ROOT / params["paths"]["model_file"])
    later["prediction"] = model.predict(later[features])
    print("v1 MAE by station_zone on later.csv:")
    maes = {}
    for zone, sub in later.groupby("station_zone"):
        maes[zone] = mean_absolute_error(sub[m["target"]], sub["prediction"])
        print(f"  {zone}: {maes[zone]:.3f}")
    print(f"worst_served_group: {max(maes, key=maes.get)}")


if __name__ == "__main__":
    main()
