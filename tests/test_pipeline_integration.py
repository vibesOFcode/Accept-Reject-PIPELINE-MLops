import json
import math
from pathlib import Path
import subprocess
import sys

import pandas as pd
import pytest

from maintenance_ml.data.validate import validate_dataframe, validate_file
from maintenance_ml.data.prepare import require_validated_data
import maintenance_ml.data.validate as data_validate
from maintenance_ml.modeling.evaluate import calculate_metrics, parent_run_id
from maintenance_ml.modeling.quality_gate import evaluate_quality_gate


ROOT = Path(__file__).resolve().parents[1]


def _valid_frame():
    row_count = 1_000
    return pd.DataFrame(
        {
            "machine_id": [f"M{i:04d}" for i in range(row_count)],
            "machine_type": ["A"] * row_count,
            "air_temperature_k": [300.0] * row_count,
            "process_temperature_k": [310.0] * row_count,
            "rotational_speed_rpm": [1500] * row_count,
            "torque_nm": [40.0] * row_count,
            "tool_wear_min": [0] * row_count,
            "machine_failure": [1] * 40 + [0] * (row_count - 40),
        }
    )


def _write_quality_gate_inputs(tmp_path, metrics):
    metrics_path = tmp_path / "metrics.json"
    baseline_path = tmp_path / "baseline_metrics.json"
    params_path = tmp_path / "params.yaml"
    manifest_path = tmp_path / "run_manifest.json"
    metrics_path.write_text(json.dumps(metrics), encoding="utf-8")
    baseline_path.write_text(
        json.dumps({"model_version": "reference", "recall": 0.38, "f1": 0.51}),
        encoding="utf-8",
    )
    params_path.write_text(
        "quality_gate:\n"
        "  min_recall: 0.35\n"
        "  min_precision: 0.70\n"
        "  min_f1: 0.45\n"
        "  max_recall_drop: 0.10\n"
        "  max_f1_drop: 0.10\n",
        encoding="utf-8",
    )
    manifest_path.write_text(
        json.dumps(
            {
                "run_id": "candidate-run",
                "parent_run_id": "reference-run",
                "data_sha256": "test-data-hash",
            }
        ),
        encoding="utf-8",
    )
    return metrics_path, baseline_path, params_path, manifest_path


def test_validation_module_imports_and_cli_help_executes():
    result = subprocess.run(
        [sys.executable, "-m", "maintenance_ml.data.validate", "--help"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "usage:" in result.stdout.lower()
    assert "--data" in result.stdout


def test_schema_rejects_missing_and_unexpected_columns():
    missing_column = _valid_frame().drop(columns=["machine_type"])
    extra_column = _valid_frame().assign(unexpected_sensor=1)

    missing_result = validate_dataframe(missing_column)
    extra_result = validate_dataframe(extra_column)

    assert missing_result["status"] == "FAIL"
    assert any("machine_type" in error for error in missing_result["errors"])
    assert extra_result["status"] == "FAIL"
    assert any("unexpected_sensor" in error for error in extra_result["errors"])


def test_schema_rejects_invalid_column_types():
    frame = _valid_frame()
    frame["rotational_speed_rpm"] = frame["rotational_speed_rpm"].astype(str)

    result = validate_dataframe(frame)

    assert result["status"] == "FAIL"
    assert any("rotational_speed_rpm" in error for error in result["errors"])


def test_validation_rejects_values_outside_business_contract():
    frame = _valid_frame()
    frame.loc[0, "machine_type"] = "Z"
    frame.loc[1, "tool_wear_min"] = -1
    frame.loc[2, "machine_failure"] = 2

    result = validate_dataframe(frame)
    errors = " ".join(result["errors"])

    assert result["status"] == "FAIL"
    assert "machine_type" in errors
    assert "tool_wear_min" in errors
    assert "machine_failure" in errors


def test_validation_rejects_missing_values_and_reports_their_column():
    frame = _valid_frame()
    frame.loc[0, "machine_type"] = None

    result = validate_dataframe(frame)
    missing_check = next(
        check for check in result["checks"] if check["name"] == "no_missing_values"
    )

    assert result["status"] == "FAIL"
    assert missing_check["status"] == "FAIL"
    assert missing_check["observed"] == 1
    assert missing_check["by_column"]["machine_type"] == 1
    assert any("missing values" in error for error in result["errors"])


def test_validation_reports_reference_volume_and_failure_rate():
    frame = pd.read_csv(ROOT / "data/raw/machines.csv")

    result = validate_dataframe(frame)
    volume_check = next(
        check for check in result["checks"] if check["name"] == "minimum_rows"
    )
    failure_check = next(
        check for check in result["checks"] if check["name"] == "target_positive_rate"
    )

    assert volume_check["status"] == "PASS"
    assert volume_check["observed"] == 5_000
    assert volume_check["minimum"] == 1_000
    assert failure_check["status"] == "PASS"
    assert failure_check["positive_count"] == 200
    assert failure_check["observed"] == pytest.approx(0.04)
    assert failure_check["minimum_exclusive"] == 0.0
    assert failure_check["maximum_exclusive"] == 0.50


def test_validation_writes_json_report_to_configured_output(tmp_path, monkeypatch):
    input_path = tmp_path / "machines.csv"
    output_path = tmp_path / "data_validation.json"
    _valid_frame().to_csv(input_path, index=False)
    monkeypatch.setattr(data_validate, "REPORT_PATH", output_path)

    result = validate_file(input_path)

    assert output_path.is_file()
    saved_report = json.loads(output_path.read_text(encoding="utf-8"))
    assert saved_report["status"] == "PASS"
    assert saved_report["rows"] == 1_000
    assert result["dataset"] == str(input_path.resolve())


def test_evaluation_metrics_include_all_required_numeric_values():
    metrics = calculate_metrics(
        pd.Series([0, 1, 1, 0]),
        [0, 1, 0, 0],
    )

    assert set(metrics) == {"accuracy", "precision", "recall", "f1"}
    assert all(isinstance(value, float) and math.isfinite(value) for value in metrics.values())
    assert metrics == pytest.approx(
        {"accuracy": 0.75, "precision": 1.0, "recall": 0.5, "f1": 2 / 3}
    )


def test_quality_gate_decision_has_structured_checks_and_reasons():
    decision = evaluate_quality_gate(
        {"accuracy": 0.97, "precision": 0.90, "recall": 0.20, "f1": 0.33},
        {"model_version": "tp1-reference", "recall": 0.62, "f1": 0.66},
        {
            "min_recall": 0.50,
            "min_precision": 0.50,
            "min_f1": 0.45,
            "max_recall_drop": 0.20,
            "max_f1_drop": 0.20,
        },
    )

    assert decision["decision"] == "REJECT"
    assert len(decision["checks"]) == 5
    assert all({"name", "observed", "passed"} <= set(check) for check in decision["checks"])
    assert decision["reasons"]
    assert all(isinstance(reason, str) for reason in decision["reasons"])


def test_valid_dataset_passes_data_contract():
    frame = pd.read_csv(ROOT / "data/raw/machines.csv")
    result = validate_dataframe(frame)
    assert result["status"] == "PASS"


def test_invalid_dataset_is_rejected_before_training():
    frame = pd.read_csv(ROOT / "data/external/machines_invalid.csv")
    result = validate_dataframe(frame)
    assert result["status"] == "FAIL"
    assert result["errors"]


def test_invalid_dataset_reports_each_business_violation():
    frame = pd.read_csv(ROOT / "data/external/machines_invalid.csv")
    result = validate_dataframe(frame)
    message = " ".join(result["errors"])
    assert "machine_type" in message
    assert "tool_wear_min" in message
    assert "machine_failure" in message


def test_validation_report_has_stable_contract():
    frame = pd.read_csv(ROOT / "data/raw/machines.csv")
    result = validate_dataframe(frame)
    assert set(result) == {"status", "rows", "checks", "errors"}
    assert result["rows"] == len(frame)
    assert all(check["status"] == "PASS" for check in result["checks"])


def test_validation_file_accepts_relative_dataset_path(tmp_path, monkeypatch):
    monkeypatch.setattr(data_validate, "REPORT_PATH", tmp_path / "data_validation.json")

    result = validate_file(Path("data/raw/machines.csv"))

    assert result["status"] == "PASS"
    assert Path(result["dataset"]).as_posix() == "data/raw/machines.csv"


def test_prepare_requires_a_passing_validation_report(tmp_path):
    report = tmp_path / "data_validation.json"
    report.write_text('{"status": "FAIL"}', encoding="utf-8")
    with pytest.raises(RuntimeError, match="prepare is blocked"):
        require_validated_data(report)


def test_tp2_links_to_the_tp1_manifest_not_the_current_tp2_report(tmp_path):
    models = tmp_path / "models"
    reports = tmp_path / "reports"
    models.mkdir()
    reports.mkdir()
    (models / "run_manifest.json").write_text('{"run_id": "tp1-run"}', encoding="utf-8")
    (reports / "run_manifest.json").write_text('{"run_id": "tp2-run"}', encoding="utf-8")
    assert parent_run_id(tmp_path) == "tp1-run"


def test_tp2_accepts_the_tp1_mlflow_manifest_field(tmp_path):
    models = tmp_path / "models"
    models.mkdir()
    (models / "run_manifest.json").write_text(
        '{"mlflow_run_id": "tp1-mlflow-run"}', encoding="utf-8"
    )
    assert parent_run_id(tmp_path) == "tp1-mlflow-run"


def test_quality_gate_accepts_candidate_above_policy():
    metrics = {"accuracy": 0.92, "precision": 0.75, "recall": 0.70, "f1": 0.72}
    baseline = {"model_version": "tp1-reference", "recall": 0.62, "f1": 0.66}
    policy = {
        "min_recall": 0.50,
        "min_precision": 0.50,
        "min_f1": 0.45,
        "max_recall_drop": 0.20,
        "max_f1_drop": 0.20,
    }
    decision = evaluate_quality_gate(metrics, baseline, policy)
    assert decision["decision"] == "ACCEPT"
    assert all(check["passed"] for check in decision["checks"])


def test_quality_gate_rejects_candidate_below_recall_policy():
    metrics = {"accuracy": 0.97, "precision": 0.90, "recall": 0.20, "f1": 0.33}
    baseline = {"model_version": "tp1-reference", "recall": 0.62, "f1": 0.66}
    policy = {
        "min_recall": 0.50,
        "min_precision": 0.50,
        "min_f1": 0.45,
        "max_recall_drop": 0.20,
        "max_f1_drop": 0.20,
    }
    decision = evaluate_quality_gate(metrics, baseline, policy)
    assert decision["decision"] == "REJECT"
    assert decision["reasons"]


def test_quality_gate_decision_explains_all_rules():
    metrics = {"accuracy": 0.90, "precision": 0.30, "recall": 0.30, "f1": 0.30}
    baseline = {"model_version": "tp1-reference", "recall": 0.62, "f1": 0.66}
    policy = {
        "min_recall": 0.50,
        "min_precision": 0.50,
        "min_f1": 0.45,
        "max_recall_drop": 0.20,
        "max_f1_drop": 0.20,
    }
    decision = evaluate_quality_gate(metrics, baseline, policy)
    assert len(decision["checks"]) == 5
    assert len(decision["reasons"]) >= 3


@pytest.mark.parametrize(
    ("metrics", "expected_decision", "expected_exit"),
    [
        (
            {"accuracy": 0.97, "precision": 0.76, "recall": 0.38, "f1": 0.51},
            "ACCEPT",
            0,
        ),
        (
            {"accuracy": 0.97, "precision": 0.30, "recall": 0.20, "f1": 0.33},
            "REJECT",
            1,
        ),
    ],
)
def test_quality_gate_cli_writes_complete_decision_and_returns_status(
    tmp_path, metrics, expected_decision, expected_exit
):
    metrics_path, baseline_path, params_path, manifest_path = _write_quality_gate_inputs(
        tmp_path, metrics
    )
    decision_path = tmp_path / "output" / "quality_gate_decision.json"
    command = [
        sys.executable,
        "-m",
        "maintenance_ml.modeling.quality_gate",
        "--metrics",
        str(metrics_path),
        "--baseline",
        str(baseline_path),
        "--params",
        str(params_path),
        "--manifest",
        str(manifest_path),
        "--decision",
        str(decision_path),
    ]

    result = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == expected_exit
    assert decision_path.is_file()
    decision = json.loads(decision_path.read_text(encoding="utf-8"))
    assert decision["decision"] == expected_decision
    assert len(decision["checks"]) == 5
    assert all({"name", "observed", "passed"} <= set(check) for check in decision["checks"])
    assert decision["candidate_run_id"] == "candidate-run"
    assert decision["data_sha256"] == "test-data-hash"
    if expected_decision == "ACCEPT":
        assert decision["reasons"] == []
    else:
        assert len(decision["reasons"]) == 5
        assert "minimum_recall" in result.stdout
        assert "minimum_precision" in result.stdout
        assert "minimum_f1" in result.stdout
        assert "baseline_recall" in result.stdout
        assert "baseline_f1" in result.stdout
