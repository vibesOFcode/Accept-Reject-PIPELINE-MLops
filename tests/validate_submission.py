"""Contrôle final du contrat de remise du TP2."""
from __future__ import annotations

import json
import hashlib
import math
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

import pandas as pd
import yaml

from maintenance_ml.data.validate import validate_dataframe
from maintenance_ml.modeling.quality_gate import evaluate_quality_gate


ROOT = Path(__file__).resolve().parents[1]
METRICS = ("accuracy", "precision", "recall", "f1")
REPORT_SECTIONS = (
    "## 0. Continuité avec le TP1 et synthèse du pipeline",
    "## 1. Tests implémentés",
    "## 2. Validation des données",
    "## 3. Baseline, policy et seuils",
    "## 4. Scénario ACCEPT",
    "## 5. Scénario REJECT",
    "## 6. Matrice des contrôles",
    "## Questions du TP — réponses obligatoires",
    "## Index des preuves visuelles",
    "## Conclusion",
)
QUESTION_NUMBERS = tuple(range(1, 8))
RESPONSE_MARKER = "**Réponse de l'étudiant :**"
REQUIRED_EVIDENCE_LABELS = (
    "Installation et `make doctor`",
    "Tests verts",
    "Test volontairement cassé",
    "Dataset invalide",
    "Baseline et seuils",
    "Scénario `ACCEPT`",
    "Scénario `REJECT`",
    "Arrêt du pipeline",
)
PLACEHOLDER_PATTERNS = (
    re.compile(r"\[\s*à\s+compléter\s*\]", re.IGNORECASE),
    re.compile(r"\bà\s+compléter\b", re.IGNORECASE),
    re.compile(r"\bTODO\b", re.IGNORECASE),
    re.compile(r"\.\.\."),
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path: Path, label: str, errors: list[str]) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"{label} JSON invalide: {exc}")
    return None


def close_metrics(left: dict, right: dict) -> bool:
    try:
        return all(
            name in left and name in right
            and math.isclose(float(left[name]), float(right[name]), rel_tol=1e-9, abs_tol=1e-12)
            for name in METRICS
        )
    except (TypeError, ValueError):
        return False


def validate_report(path: Path) -> list[str]:
    """Vérifie que le compte rendu couvre les sections et les sept questions."""
    errors: list[str] = []
    try:
        content = path.read_text(encoding="utf-8")
    except OSError as exc:
        return [f"rapport TP2 illisible: {exc}"]

    if not content.strip():
        return ["rapport TP2 vide"]

    for heading in REPORT_SECTIONS:
        if heading not in content:
            errors.append(f"rapport TP2: section obligatoire absente: {heading}")
    for label in REQUIRED_EVIDENCE_LABELS:
        if label not in content:
            errors.append(f"rapport TP2: preuve visuelle obligatoire absente: {label}")

    for pattern in PLACEHOLDER_PATTERNS:
        if pattern.search(content):
            errors.append(
                "rapport TP2: marqueur de réponse non remplacé "
                f"({pattern.pattern})"
            )
            break

    question_matches = list(re.finditer(r"^### Q(\d+) — .+$", content, re.MULTILINE))
    question_numbers = [int(match.group(1)) for match in question_matches]
    if question_numbers != list(QUESTION_NUMBERS):
        errors.append(
            "rapport TP2: les questions obligatoires doivent apparaître dans l'ordre Q1 à Q7"
        )
    else:
        for index, match in enumerate(question_matches):
            following_headings = list(
                re.finditer(r"^##(?:#)? ", content[match.end():], re.MULTILINE)
            )
            end = (
                match.end() + following_headings[0].start()
                if following_headings
                else len(content)
            )
            block = content[match.start():end]
            if RESPONSE_MARKER not in block:
                errors.append(f"rapport TP2: réponse absente pour Q{match.group(1)}")
                continue
            answer = block.split(RESPONSE_MARKER, 1)[1]
            for pattern in PLACEHOLDER_PATTERNS:
                answer = pattern.sub("", answer)
            answer = re.sub(r"<!--.*?-->", "", answer, flags=re.DOTALL).strip()
            if len(answer) < 80:
                errors.append(
                    f"rapport TP2: réponse Q{match.group(1)} trop courte ou absente "
                    "(au moins 80 caractères ; développez la réponse sur environ 8 lignes)"
                )

    return errors


def validate_report_evidence(root: Path) -> list[str]:
    """Vérifie les preuves archivées annoncées dans le rapport."""
    errors: list[str] = []
    figures = root / "reports/figures"
    figure_files = [
        path for path in figures.rglob("*")
        if path.is_file() and path.name != ".gitkeep"
    ] if figures.exists() else []
    if len(figure_files) < len(REQUIRED_EVIDENCE_LABELS):
        errors.append(
            "rapports: reports/figures doit contenir au moins "
            f"{len(REQUIRED_EVIDENCE_LABELS)} preuves réelles"
        )

    for scenario in ("accept", "reject"):
        scenario_root = root / "reports/scenarios" / scenario
        if not scenario_root.is_dir():
            errors.append(f"scénario {scenario}: dossier absent")
            continue
        for filename in ("metrics.json", "quality_gate_decision.json"):
            if not (scenario_root / filename).is_file():
                errors.append(f"scénario {scenario}: fichier manquant: {filename}")
        command_files = tuple(
            scenario_root / filename
            for filename in ("command.txt", "command.md", "commands.txt")
        )
        if not any(path.is_file() and path.stat().st_size > 0 for path in command_files):
            errors.append(
                f"scénario {scenario}: commande exacte manquante "
                "(command.txt, command.md ou commands.txt)"
            )
    return errors


def validate_test_report(path: Path) -> list[str]:
    """Vérifier que make test a produit un rapport vert et exploitable."""
    errors: list[str] = []
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError) as exc:
        return [f"test_report.xml invalide: {exc}"]

    suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
    total = sum(int(suite.attrib.get("tests", 0)) for suite in suites)
    skipped = sum(int(suite.attrib.get("skipped", 0)) for suite in suites)
    failures = sum(int(suite.attrib.get("failures", 0)) for suite in suites)
    errors_count = sum(int(suite.attrib.get("errors", 0)) for suite in suites)
    if total - skipped < 6:
        errors.append("test_report.xml: au moins six tests doivent être exécutés")
    if failures or errors_count:
        errors.append(
            f"test_report.xml: tests en échec (failures={failures}, errors={errors_count})"
        )
    return errors


def validate_scenario_evidence(
    root: Path,
    baseline_path: Path,
    params_path: Path,
    errors: list[str],
) -> None:
    """Contrôler le contenu et la décision des deux scénarios archivés."""
    baseline = read_json(baseline_path, "baseline_metrics.json", errors)
    params = yaml.safe_load(params_path.read_text(encoding="utf-8")) or {}
    policy = params.get("quality_gate")
    if baseline is None or not isinstance(policy, dict):
        return

    for scenario in ("accept", "reject"):
        scenario_root = root / "reports/scenarios" / scenario
        metrics_path = scenario_root / "metrics.json"
        decision_path = scenario_root / "quality_gate_decision.json"
        if not metrics_path.is_file() or not decision_path.is_file():
            continue
        metrics = read_json(metrics_path, f"scénario {scenario}/metrics.json", errors)
        decision = read_json(
            decision_path,
            f"scénario {scenario}/quality_gate_decision.json",
            errors,
        )
        if metrics is None or decision is None:
            continue
        scenario_policy = policy
        scenario_params_path = scenario_root / "params_reject.yaml"
        if scenario == "reject" and scenario_params_path.is_file():
            scenario_params = yaml.safe_load(
                scenario_params_path.read_text(encoding="utf-8")
            ) or {}
            configured_policy = scenario_params.get("quality_gate")
            if not isinstance(configured_policy, dict):
                errors.append(
                    "scénario reject: params_reject.yaml doit contenir "
                    "une section quality_gate"
                )
                continue
            scenario_policy = configured_policy
        try:
            expected = evaluate_quality_gate(metrics, baseline, scenario_policy)
        except (KeyError, TypeError, ValueError) as exc:
            errors.append(f"scénario {scenario}: métriques ou policy invalides: {exc}")
            continue
        if decision.get("decision") != expected["decision"]:
            errors.append(f"scénario {scenario}: décision incohérente avec la policy")
        if decision.get("checks") != expected["checks"]:
            errors.append(f"scénario {scenario}: checks incohérents avec la policy")
        if decision.get("reasons") != expected["reasons"]:
            errors.append(f"scénario {scenario}: reasons incohérentes avec la policy")


def main() -> int:
    required = (
        "dvc.yaml",
        "dvc.lock",
        "params.yaml",
        "quality_gates/baseline_metrics.json",
        "reports/data_validation.json",
        "reports/metrics.json",
        "reports/run_manifest.json",
        "reports/quality_gate_decision.json",
        "reports/test_report.xml",
        "reports/tp2_report.md",
    )
    errors = [f"fichier manquant: {p}" for p in required if not (ROOT / p).exists()]
    test_report = ROOT / "reports/test_report.xml"
    if test_report.exists():
        errors.extend(validate_test_report(test_report))
    report_path = ROOT / "reports/tp2_report.md"
    if report_path.exists():
        errors.extend(validate_report(report_path))
    errors.extend(validate_report_evidence(ROOT))

    raw_data = ROOT / "data/raw/machines.csv"
    data_report_path = ROOT / "reports/data_validation.json"
    metrics_path = ROOT / "reports/metrics.json"
    baseline_path = ROOT / "quality_gates/baseline_metrics.json"
    params_path = ROOT / "params.yaml"
    if raw_data.exists() and data_report_path.exists():
        data_report = read_json(data_report_path, "data_validation.json", errors)
        if data_report is not None:
            actual_validation = validate_dataframe(pd.read_csv(raw_data))
            if data_report.get("status") != actual_validation["status"]:
                errors.append("data_validation.json: status incohérent avec le dataset courant")
            if data_report.get("rows") != actual_validation["rows"]:
                errors.append("data_validation.json: rows incohérent avec le dataset courant")
            if actual_validation["status"] != "PASS":
                errors.append("dataset courant invalide : la remise doit repartir d'un scénario ACCEPT")

    metrics = read_json(metrics_path, "metrics.json", errors) if metrics_path.exists() else None
    if metrics is not None:
        for name in METRICS:
            value = metrics.get(name)
            if not isinstance(value, (int, float)) or not math.isfinite(float(value)):
                errors.append(f"metrics.json: métrique numérique manquante ou invalide: {name}")

    manifest = ROOT / "reports/run_manifest.json"
    manifest_payload = read_json(manifest, "run_manifest.json", errors) if manifest.exists() else None
    if manifest_payload is not None:
        for field in ("run_id", "data_sha256", "metrics", "model_artifact"):
            if field not in manifest_payload:
                errors.append(f"run_manifest.json: champ manquant {field}")
        if raw_data.exists() and manifest_payload.get("data_sha256") != sha256(raw_data):
            errors.append("run_manifest.json: data_sha256 ne correspond pas au dataset courant")
        artifact = manifest_payload.get("model_artifact")
        if isinstance(artifact, str) and not (ROOT / artifact).exists():
            errors.append(f"run_manifest.json: artefact absent: {artifact}")
        if metrics is not None and isinstance(manifest_payload.get("metrics"), dict):
            if not close_metrics(metrics, manifest_payload["metrics"]):
                errors.append("run_manifest.json: métriques différentes de reports/metrics.json")

    lock_path = ROOT / "dvc.lock"
    if lock_path.exists():
        try:
            lock = yaml.safe_load(lock_path.read_text(encoding="utf-8")) or {}
            stages = set((lock.get("stages") or {}).keys())
            expected_stages = {"validate", "prepare", "train", "evaluate", "quality_gate"}
            missing_stages = sorted(expected_stages - stages)
            if missing_stages:
                errors.append(f"dvc.lock: stages manquants: {', '.join(missing_stages)}")
        except yaml.YAMLError as exc:
            errors.append(f"dvc.lock YAML invalide: {exc}")

    decision = ROOT / "reports/quality_gate_decision.json"
    if decision.exists():
        payload = read_json(decision, "quality_gate_decision.json", errors)
        if payload is not None:
            value = payload.get("decision")
            if value not in {"ACCEPT", "REJECT"}:
                errors.append("quality_gate_decision.json: decision doit être ACCEPT ou REJECT")
            elif value != "ACCEPT":
                errors.append("quality_gate_decision.json: la remise finale doit être ACCEPT")
            if not isinstance(payload.get("checks"), list) or not payload["checks"]:
                errors.append("quality_gate_decision.json: checks doit être une liste non vide")
            if not isinstance(payload.get("reasons"), list):
                errors.append("quality_gate_decision.json: reasons doit être une liste")
            if metrics is not None and baseline_path.exists() and params_path.exists():
                baseline = read_json(baseline_path, "baseline_metrics.json", errors)
                params = yaml.safe_load(params_path.read_text(encoding="utf-8")) or {}
                if baseline is not None and isinstance(params.get("quality_gate"), dict):
                    expected = evaluate_quality_gate(metrics, baseline, params["quality_gate"])
                    if payload.get("decision") != expected["decision"]:
                        errors.append("quality_gate_decision.json: décision différente de la policy")
                    if payload.get("checks") != expected["checks"]:
                        errors.append("quality_gate_decision.json: checks différents de la policy")
                    if payload.get("reasons") != expected["reasons"]:
                        errors.append("quality_gate_decision.json: reasons différents de la policy")
            if manifest_payload is not None and payload.get("candidate_run_id") != manifest_payload.get("run_id"):
                errors.append("quality_gate_decision.json: candidate_run_id incohérent")
            if manifest_payload is not None and payload.get("data_sha256") != manifest_payload.get("data_sha256"):
                errors.append("quality_gate_decision.json: data_sha256 incohérent")
    if baseline_path.exists() and params_path.exists():
        validate_scenario_evidence(ROOT, baseline_path, params_path, errors)
    if errors:
        print("VALIDATION TP2: REJECT")
        print("\n".join(f"- {error}" for error in errors))
        return 1
    print("VALIDATION TP2: ACCEPT — contrat de remise complet")
    return 0


if __name__ == "__main__":
    sys.exit(main())
