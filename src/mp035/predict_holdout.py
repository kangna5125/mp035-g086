"""Stage 4: predict pm25_next_day for holdout_features.csv with the @champion model.

Run from the repository root:
    python -m mp035.predict_holdout
"""
import mlflow
import pandas as pd

from mp035.config import ROOT, load_params


def main():
    params = load_params()
    m = params["model"]
    paths = params["paths"]
    features = m["features_numeric"] + m["features_categorical"]

    mlflow.set_tracking_uri(paths["mlflow_uri"])
    model = mlflow.sklearn.load_model(f"models:/{m['name']}@champion")

    holdout = pd.read_csv(ROOT / paths["holdout_csv"])
    out = pd.DataFrame(
        {"record_id": holdout["record_id"], "prediction": model.predict(holdout[features])}
    )
    out_path = ROOT / paths["predictions"]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(out_path, index=False)
    print(f"wrote {len(out)} rows to {out_path}")


if __name__ == "__main__":
    main()
