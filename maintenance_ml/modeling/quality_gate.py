"""Comparer les métriques du candidat à la politique de qualité."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[2]
METRICS_PATH = ROOT / "reports/metrics.json"
BASELINE_PATH = ROOT / "quality_gates/baseline_metrics.json"
MANIFEST_PATH = ROOT / "reports/run_manifest.json"
DECISION_PATH = ROOT / "reports/quality_gate_decision.json"
PARAMS_PATH = ROOT / "params.yaml"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def evaluate_quality_gate(metrics: dict, baseline: dict, policy: dict) -> dict:
    checks = []

    def minimum(name: str) -> None:
        observed = float(metrics[name])
        threshold = float(policy[f"min_{name}"])
        checks.append(
            {
                "name": f"minimum_{name}",
                "observed": observed,
                "threshold": threshold,
                "passed": observed >= threshold,
            }
        )

    minimum("recall")
    minimum("precision")
    minimum("f1")

    for metric in ("recall", "f1"):
        observed = float(metrics[metric])
        reference = float(baseline[metric])
        allowed_drop = float(policy[f"max_{metric}_drop"])
        checks.append(
            {
                "name": f"baseline_{metric}",
                "observed": observed,
                "baseline": reference,
                "allowed_drop": allowed_drop,
                "passed": observed >= reference - allowed_drop,
            }
        )

    failed = [check["name"] for check in checks if not check["passed"]]
    return {
        "decision": "ACCEPT" if not failed else "REJECT",
        "model_version": "candidate-tp2",
        "baseline_version": baseline.get("model_version", "baseline"),
        "checks": checks,
        "reasons": [f"règle échouée : {name}" for name in failed],
    }


def run_quality_gate(
    metrics_path: Path = METRICS_PATH,
    baseline_path: Path = BASELINE_PATH,
    params_path: Path = PARAMS_PATH,
    manifest_path: Path = MANIFEST_PATH,
    decision_path: Path = DECISION_PATH,
) -> dict:
    params = yaml.safe_load(Path(params_path).read_text(encoding="utf-8"))
    decision = evaluate_quality_gate(
        load_json(Path(metrics_path)),
        load_json(Path(baseline_path)),
        params["quality_gate"],
    )
    manifest_path = Path(manifest_path)
    if manifest_path.exists():
        manifest = load_json(manifest_path)
        decision["candidate_run_id"] = manifest.get("run_id")
        decision["parent_run_id"] = manifest.get("parent_run_id")
        decision["data_sha256"] = manifest.get("data_sha256")
    decision_path = Path(decision_path)
    decision_path.parent.mkdir(parents=True, exist_ok=True)
    decision_path.write_text(json.dumps(decision, indent=2), encoding="utf-8")
    return decision


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate candidate metrics against the quality policy."
    )
    parser.add_argument("--metrics", type=Path, default=METRICS_PATH)
    parser.add_argument("--baseline", type=Path, default=BASELINE_PATH)
    parser.add_argument("--params", type=Path, default=PARAMS_PATH)
    parser.add_argument("--manifest", type=Path, default=MANIFEST_PATH)
    parser.add_argument("--decision", type=Path, default=DECISION_PATH)
    args = parser.parse_args(argv)

    decision = run_quality_gate(
        metrics_path=args.metrics,
        baseline_path=args.baseline,
        params_path=args.params,
        manifest_path=args.manifest,
        decision_path=args.decision,
    )
    print(json.dumps(decision, indent=2))
    return 0 if decision["decision"] == "ACCEPT" else 1


if __name__ == "__main__":
    raise SystemExit(main())
