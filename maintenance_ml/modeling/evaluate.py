from pathlib import Path
from collections.abc import Iterable
import hashlib
import json
import joblib
import mlflow
import pandas as pd
import yaml
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

ROOT = Path(__file__).resolve().parents[2]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parent_run_id(root: Path = ROOT) -> str | None:
    """Lire uniquement le manifeste TP1 conservé dans `models/`."""

    for candidate in (root / "models/run_manifest.json", root / "reports/tp1_run_manifest.json"):
        if candidate.exists():
            try:
                value = json.loads(candidate.read_text(encoding="utf-8"))
                return (
                    value.get("run_id")
                    or value.get("mlflow_run_id")
                    or value.get("candidate_run_id")
                )
            except json.JSONDecodeError:
                continue
    return None


def calculate_metrics(y_true: pd.Series, predictions: Iterable[int]) -> dict[str, float]:
    """Calculer les métriques de classification enregistrées pour un candidat."""

    return {
        "accuracy": float(accuracy_score(y_true, predictions)),
        "precision": float(precision_score(y_true, predictions, zero_division=0)),
        "recall": float(recall_score(y_true, predictions, zero_division=0)),
        "f1": float(f1_score(y_true, predictions, zero_division=0)),
    }


def main():
    params = yaml.safe_load((ROOT/"params.yaml").read_text())
    mcfg = params["mlflow"]
    df = pd.read_csv(ROOT/"data/processed/test.csv")
    X = df.drop(columns=["machine_failure","machine_id"])
    y = df["machine_failure"]
    model = joblib.load(ROOT/"models/model.joblib")
    pred = model.predict(X)

    metrics = calculate_metrics(y, pred)

    reports = ROOT/"reports"
    reports.mkdir(exist_ok=True)
    (reports/"metrics.json").write_text(json.dumps(metrics,indent=2),encoding="utf-8")

    mlflow.set_tracking_uri(mcfg["tracking_uri"])
    mlflow.set_experiment(mcfg["experiment_name"])
    data_path = ROOT / "data/raw/machines.csv"
    with mlflow.start_run() as run:
        run_id = run.info.run_id
        parent_id = parent_run_id()
        mlflow.log_params({
            "tp": 2,
            "seed": params["seed"],
            "test_size": params["test_size"],
            "C": params["model"]["C"],
            "max_iter": params["model"]["max_iter"],
            "data_sha256": sha256(data_path),
        })
        if parent_id:
            mlflow.set_tag("parent_run_id", parent_id)
        mlflow.log_metrics(metrics)
        mlflow.log_artifact(str(ROOT/"models/model.joblib"))
        mlflow.log_artifact(str(reports/"metrics.json"))

        manifest = {
            "tp": 2,
            "run_id": run_id,
            "parent_run_id": parent_id,
            "parent_manifest": "models/run_manifest.json" if parent_id else None,
            "data_path": "data/raw/machines.csv",
            "data_sha256": sha256(data_path),
            "params": params,
            "metrics": metrics,
            "model_artifact": "models/model.joblib",
        }
        manifest_path = reports / "run_manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        mlflow.log_artifact(str(manifest_path))
    print(json.dumps({"run_id": run_id, "metrics": metrics}, indent=2))

if __name__ == "__main__":
    main()
