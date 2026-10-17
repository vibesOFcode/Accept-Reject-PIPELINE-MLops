# TP2 Quality Gate Scenarios Guide

## Step 1: Create scenario directories
```powershell
New-Item -ItemType Directory -Force -Path reports/scenarios/accept
New-Item -ItemType Directory -Force -Path reports/scenarios/reject
```

## Step 2: Run the pipeline for ACCEPT scenario
First, ensure MLflow server is running (in one terminal):
```powershell
uv run --locked mlflow server --backend-store-uri sqlite:///mlflow.db --host 127.0.0.1 --port 5000 --workers 1
```

Then in another terminal, run the pipeline:
```powershell
# Option 1: Using UV directly
$env:PYTHONPATH="."
uv run --locked python -m pytest -q --junitxml=reports/test_report.xml
uv run --locked python -m maintenance_ml.data.validate
uv run --locked python -m maintenance_ml.data.prepare
uv run --locked python -m maintenance_ml.modeling.train
uv run --locked python -m maintenance_ml.modeling.evaluate
uv run --locked python -m maintenance_ml.modeling.quality_gate

# Option 2: If make works in your environment
make pipeline
```

## Step 3: Archive ACCEPT scenario artifacts
```powershell
Copy-Item reports/metrics.json reports/scenarios/accept/
Copy-Item reports/quality_gate_decision.json reports/scenarios/accept/
"PYTHONPATH=. uv run --locked python -m maintenance_ml.modeling.quality_gate" | Out-File -Encoding utf8 reports/scenarios/accept/command.txt
```

## Step 4: Create REJECT scenario

### Option A: Modify a threshold (easier)
```powershell
# Backup original params.yaml
Copy-Item params.yaml params.yaml.backup

# Modify params.yaml to make it impossible to pass
# Change min_recall to 0.99 (unrealistically high)
# Change min_precision to 0.99 (unrealistically high)
# Change min_f1 to 0.99 (unrealistically high)
```

Edit params.yaml:
```yaml
quality_gate:
  min_recall: 0.99      # Changed from 0.35
  min_precision: 0.99   # Changed from 0.70
  min_f1: 0.99          # Changed from 0.45
  max_recall_drop: 0.10
  max_f1_drop: 0.10
```

Then run quality gate again:
```powershell
$env:PYTHONPATH="."
uv run --locked python -m maintenance_ml.modeling.quality_gate
```

Archive REJECT scenario:
```powershell
Copy-Item reports/quality_gate_decision.json reports/scenarios/reject/
Copy-Item reports/metrics.json reports/scenarios/reject/
"PYTHONPATH=. uv run --locked python -m maintenance_ml.modeling.quality_gate (with modified thresholds)" | Out-File -Encoding utf8 reports/scenarios/reject/command.txt

# Restore original params.yaml
Copy-Item params.yaml.backup params.yaml
```

### Option B: Use invalid dataset (as suggested in instructions)
```powershell
# Backup original dataset
Copy-Item data/raw/machines.csv data/raw/machines.csv.backup

# Replace with invalid dataset
Copy-Item data/external/machines_invalid.csv data/raw/machines.csv

# Run pipeline - it should fail at validation stage
$env:PYTHONPATH="."
uv run --locked python -m maintenance_ml.data.validate
# This should fail with non-zero exit code

# Archive the failure
Copy-Item reports/data_validation.json reports/scenarios/reject/
"PYTHONPATH=. uv run --locked python -m maintenance_ml.data.validate --data data/raw/machines.csv (invalid dataset)" | Out-File -Encoding utf8 reports/scenarios/reject/command.txt

# Restore valid dataset
Copy-Item data/raw/machines.csv.backup data/raw/machines.csv
```

## Step 5: Re-run pipeline with valid config
```powershell
$env:PYTHONPATH="."
uv run --locked python -m pytest -q --junitxml=reports/test_report.xml
uv run --locked python -m maintenance_ml.data.validate
uv run --locked python -m maintenance_ml.data.prepare
uv run --locked python -m maintenance_ml.modeling.train
uv run --locked python -m maintenance_ml.modeling.evaluate
uv run --locked python -m maintenance_ml.modeling.quality_gate
```

## Step 6: Validate submission
```powershell
$env:PYTHONPATH="."
uv run --locked python tests/validate_submission.py
```

## Step 7: Package submission
```powershell
make package ARCHIVE=MLOps_TP2_Nom_Prenom.zip
```

Or with UV:
```powershell
$env:PYTHONPATH="."
uv run --locked python scripts/package_submission.py --output "MLOps_TP2_Nom_Prenom.zip"
```

## Important Notes

1. **Do not mix artifacts** between ACCEPT and REJECT scenarios
2. **Keep the final state as ACCEPT** - the submission must pass all checks
3. **Document both scenarios** in your report (reports/tp2_report.md)
4. **Take screenshots** for all 8 required visual evidences
5. **Answer questions Q1-Q7** in the report with at least 80 characters each

## Report Sections Required

- ## 0. Continuité avec le TP1 et synthèse du pipeline
- ## 1. Tests implémentés
- ## 2. Validation des données
- ## 3. Baseline, policy et seuils
- ## 4. Scénario ACCEPT
- ## 5. Scénario REJECT
- ## 6. Matrice des contrôles
- ## Questions du TP — réponses obligatoires (Q1-Q7)
- ## Index des preuves visuelles
- ## Conclusion

## Required Visual Evidences

1. Installation et `make doctor`
2. Tests verts
3. Test volontairement cassé
4. Dataset invalide
5. Baseline et seuils
6. Scénario `ACCEPT`
7. Scénario `REJECT`
8. Arrêt du pipeline
