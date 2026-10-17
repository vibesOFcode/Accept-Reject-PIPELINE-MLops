from pathlib import Path
import json

import pandas as pd
import yaml
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[2]
VALIDATION_REPORT = ROOT / "reports/data_validation.json"


def require_validated_data(report_path: Path = VALIDATION_REPORT) -> None:
    """Refuser le split si le contrôle de données n'est pas PASS."""

    if not report_path.exists():
        raise RuntimeError("data validation report is missing; run the validate stage first")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if report.get("status") != "PASS":
        raise RuntimeError("data validation did not pass; prepare is blocked")

def main():
    require_validated_data()
    params = yaml.safe_load((ROOT/"params.yaml").read_text())
    data_path = Path(params["data"]["path"])
    if not data_path.is_absolute():
        data_path = ROOT / data_path
    df = pd.read_csv(data_path)
    train_df, test_df = train_test_split(
        df,
        test_size=params["test_size"],
        random_state=params["seed"],
        stratify=df["machine_failure"],
    )
    out = ROOT/"data/processed"
    out.mkdir(parents=True, exist_ok=True)
    train_df.to_csv(out/"train.csv", index=False)
    test_df.to_csv(out/"test.csv", index=False)

if __name__ == "__main__":
    main()
