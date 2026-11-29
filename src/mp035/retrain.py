"""Stage 4: retrain v2 and apply the client's promotion rule.

v2 is trained on cleaned train.csv plus the first 70% of later.csv (sorted by date).
Both models are compared on the last 30%. v2 is promoted only if its MAE is at
least 10% lower than v1's.

Run from the repository root:
    python -m mp035.retrain
"""
import joblib
import mlflow
import pandas as pd
from mlflow import MlflowClient
from sklearn.metrics import mean_absolute_error

from mp035.cleaning import clean, load_raw
from mp035.config import ROOT, load_params
from mp035.train import build_estimator, build_pipeline, sha256_file

PROMOTE_RATIO = 0.9


def main():
    params = load_params()
    m = params["model"]
    paths = params["paths"]
    features = m["features_numeric"] + m["features_categorical"]
    target = m["target"]
    cols = features + [target]

    later = pd.read_csv(ROOT / paths["later_csv"]).sort_values("date").reset_index(drop=True)
    cut = int(len(later) * 0.7)
    first, last = later.iloc[:cut], later.iloc[cut:]

    train = clean(load_raw())
    v2_train = pd.concat([train[cols], first[cols]], ignore_index=True)

    spec = next(c for c in m["candidates"] if c["name"] == "ridge_alpha1")
    v2 = build_pipeline(m, build_estimator(spec, m["random_state"]))
    v2.fit(v2_train[features], v2_train[target])

    v1 = joblib.load(ROOT / paths["model_file"])
    mae_v1 = mean_absolute_error(last[target], v1.predict(last[features]))
    mae_v2 = mean_absolute_error(last[target], v2.predict(last[features]))

    promote = mae_v2 <= PROMOTE_RATIO * mae_v1
    decision = "promote" if promote else "keep"

    mlflow.set_tracking_uri(paths["mlflow_uri"])
    mlflow.set_experiment(m["experiment"])
    with mlflow.start_run(run_name="v2_retrain") as run:
        mlflow.log_param("data_sha256", sha256_file(ROOT / paths["train_csv"]))
        mlflow.log_param("candidate", spec["name"])
        mlflow.log_param("train_rows", len(v2_train))
        mlflow.log_metric("mae_check_v1", mae_v1)
        mlflow.log_metric("mae_check_v2", mae_v2)
        mlflow.sklearn.log_model(v2, name="model", serialization_format="cloudpickle")

    version = mlflow.register_model(f"runs:/{run.info.run_id}/model", m["name"])
    if promote:
        MlflowClient().set_registered_model_alias(m["name"], "champion", version.version)
        joblib.dump(v2, ROOT / paths["model_file"])

    print(f"mae_v1_on_check: {mae_v1:.3f}")
    print(f"mae_v2_on_check: {mae_v2:.3f}")
    print(f"v2_run_id: {run.info.run_id}")
    print(f"registered version: {version.version}")
    print(f"decision: {decision}")


if __name__ == "__main__":
    main()
