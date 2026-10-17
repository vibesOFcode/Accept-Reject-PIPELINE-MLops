from pathlib import Path
import joblib
import pandas as pd
import yaml
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[2]

def main():
    params = yaml.safe_load((ROOT/"params.yaml").read_text())
    df = pd.read_csv(ROOT/"data/processed/train.csv")
    X = df.drop(columns=["machine_failure","machine_id"])
    y = df["machine_failure"]

    categorical = ["machine_type"]
    numeric = [c for c in X.columns if c not in categorical]

    preprocess = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), categorical),
        ("num", StandardScaler(), numeric),
    ])

    model = LogisticRegression(
        C=params["model"]["C"],
        max_iter=params["model"]["max_iter"],
        random_state=params["seed"],
    )

    pipeline = Pipeline([
        ("preprocess", preprocess),
        ("model", model),
    ])

    pipeline.fit(X, y)
    out = ROOT/"models/model.joblib"
    out.parent.mkdir(exist_ok=True)
    joblib.dump(pipeline, out)

if __name__ == "__main__":
    main()
