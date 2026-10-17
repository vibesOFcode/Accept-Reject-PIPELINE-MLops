"""Valider le contrat de données avant toute étape ML."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
import pandera.pandas as pa

from maintenance_ml.data.schema import DATA_SCHEMA


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA = ROOT / "data/raw/machines.csv"
REPORT_PATH = ROOT / "reports/data_validation.json"
MIN_ROWS = 1_000
MIN_FAILURE_RATE = 0.0
MAX_FAILURE_RATE = 0.50


def validate_dataframe(frame: pd.DataFrame) -> dict:
    """Retourner un rapport stable, exploitable par pytest et DVC."""

    checks = []
    errors: list[str] = []
    actual_columns = set(frame.columns)
    missing_columns = sorted(DATA_SCHEMA.columns.keys() - actual_columns)
    unexpected_columns = sorted(actual_columns - DATA_SCHEMA.columns.keys())
    column_check = not missing_columns and not unexpected_columns
    checks.append(
        {
            "name": "expected_columns",
            "status": "PASS" if column_check else "FAIL",
            "missing": missing_columns,
            "unexpected": unexpected_columns,
        }
    )
    if missing_columns:
        errors.append(f"missing required columns: {', '.join(missing_columns)}")
    if unexpected_columns:
        errors.append(f"unexpected columns: {', '.join(unexpected_columns)}")

    missing_values = {
        str(column): int(
            (
                frame[column].isna()
                | frame[column].astype("string").str.strip().eq("").fillna(False)
            ).sum()
        )
        for column in frame.columns
    }
    missing_count = sum(missing_values.values())
    checks.append(
        {
            "name": "no_missing_values",
            "status": "PASS" if missing_count == 0 else "FAIL",
            "observed": missing_count,
            "by_column": missing_values,
        }
    )
    if missing_count:
        affected = {name: count for name, count in missing_values.items() if count}
        errors.append(f"missing values found: {affected}")

    try:
        DATA_SCHEMA.validate(frame, lazy=True)
        checks.append({"name": "pandera_schema", "status": "PASS"})
    except pa.errors.SchemaErrors as exc:
        checks.append({"name": "pandera_schema", "status": "FAIL"})
        for failure in exc.failure_cases.head(20).to_dict(orient="records"):
            errors.append(
                f"{failure.get('check', 'schema')}: "
                f"{failure.get('column', 'dataframe')}="
                f"{failure.get('failure_case')}"
            )

    row_count = int(len(frame))
    row_check = row_count >= MIN_ROWS
    checks.append(
        {
            "name": "minimum_rows",
            "status": "PASS" if row_check else "FAIL",
            "observed": row_count,
            "minimum": MIN_ROWS,
        }
    )
    if not row_check:
        errors.append(f"dataset must contain at least {MIN_ROWS} rows")

    if "machine_failure" in frame:
        target = pd.to_numeric(frame["machine_failure"], errors="coerce")
        class_count = int(target[target.isin([0, 1])].nunique(dropna=True))
        class_check = class_count == 2
        checks.append(
            {
                "name": "target_has_two_classes",
                "status": "PASS" if class_check else "FAIL",
                "observed": class_count,
            }
        )
        if not class_check:
            errors.append("machine_failure must contain both classes 0 and 1")
        positive_count = int(target.eq(1).sum())
        positive_rate = positive_count / row_count if row_count else 0.0
        rate_check = MIN_FAILURE_RATE < positive_rate < MAX_FAILURE_RATE
        checks.append(
            {
                "name": "target_positive_rate",
                "status": "PASS" if rate_check else "FAIL",
                "positive_count": positive_count,
                "observed": positive_rate,
                "minimum_exclusive": MIN_FAILURE_RATE,
                "maximum_exclusive": MAX_FAILURE_RATE,
            }
        )
        if not rate_check:
            errors.append(
                "machine_failure positive rate must be greater than "
                f"{MIN_FAILURE_RATE:.0%} and less than {MAX_FAILURE_RATE:.0%}; "
                f"observed {positive_rate:.2%} ({positive_count}/{row_count})"
            )

    return {
        "status": "PASS" if not errors else "FAIL",
        "rows": row_count,
        "checks": checks,
        "errors": errors,
    }


def validate_file(data_path: Path = DEFAULT_DATA, report_path: Path | None = None) -> dict:
    data_path = Path(data_path)
    if not data_path.is_absolute():
        data_path = ROOT / data_path
    data_path = data_path.resolve()
    frame = pd.read_csv(data_path)
    report = validate_dataframe(frame)
    try:
        report["dataset"] = str(data_path.relative_to(ROOT))
    except ValueError:
        report["dataset"] = str(data_path)
    report_path = Path(report_path or REPORT_PATH)
    if not report_path.is_absolute():
        report_path = ROOT / report_path
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--report", type=Path, default=REPORT_PATH)
    args = parser.parse_args()
    report = validate_file(args.data, args.report)
    print(json.dumps(report, indent=2))
    if report["status"] != "PASS":
        raise ValueError("; ".join(report["errors"]))


if __name__ == "__main__":
    main()
