# Guide de capture d'écran - TP2

## Préparation

Créez d'abord le dossier pour les captures :
```powershell
mkdir reports/figures
```

---

## Capture 1 : Installation et make doctor

**Commande à exécuter :**
```powershell
make doctor
```

**Ou avec UV directement (si make ne fonctionne pas) :**
```powershell
uv --version
git --version
uv run --locked dvc --version
uv run --locked pytest --version
uv run --locked mlflow --version
uv run --locked python -c 'import pandera; print("Pandera", pandera.__version__)'
```

**Ce qu'il faut capturer :**
- La sortie complète montrant que uv, git, dvc, pytest, mlflow et pandera sont installés
- Les versions de chaque outil
- Le message final "Environnement TP2 prêt"

**Nom du fichier :** `reports/figures/tp2-installation-doctor.png`

---

## Capture 2 : Tests verts

**Commande à exécuter :**
```powershell
make test
```

**Ou avec UV :**
```powershell
$env:PYTHONPATH="."
uv run --locked python -m pytest -q --junitxml=reports/test_report.xml
```

**Ce qu'il faut capturer :**
- La sortie montrant "22 passed" (ou nombre exact de tests)
- Aucun échec ou erreur
- Le message indiquant que le rapport JUnit a été créé

**Nom du fichier :** `reports/figures/tp2-tests-passed.png`

---

## Capture 3 : Test volontairement cassé

**Note :** Le rapport mentionne déjà un test temporaire qui a été créé et supprimé. Si vous voulez recréer cette capture :

1. Créez un fichier de test temporaire `tests/test_controlled_failure_tmp.py` :
```python
"""Test temporaire pour démontrer un échec contrôlé."""
import sys
sys.path.insert(0, ".")
from maintenance_ml.modeling.quality_gate import evaluate_quality_gate

def test_quality_gate_rejects_low_recall():
    """Ce test échoue volontairement car on attend ACCEPT mais le recall est trop bas."""
    metrics = {"accuracy": 0.97, "precision": 0.76, "recall": 0.20, "f1": 0.31}
    baseline = {"accuracy": 0.97, "precision": 0.76, "recall": 0.38, "f1": 0.51}
    policy = {"min_recall": 0.50, "min_precision": 0.70, "min_f1": 0.45, "max_recall_drop": 0.10, "max_f1_drop": 0.10}
    decision = evaluate_quality_gate(metrics, baseline, policy)
    # Cette assertion échouera car recall=0.20 < min_recall=0.50 → REJECT
    assert decision["decision"] == "ACCEPT", f"Attendu ACCEPT, obtenu {decision['decision']}"
```

2. Exécutez le test :
```powershell
$env:PYTHONPATH="."
uv run --locked python -m pytest tests/test_controlled_failure_tmp.py -v
```

3. Capturez l'échec
4. Supprimez le fichier temporaire :
```powershell
Remove-Item tests/test_controlled_failure_tmp.py
```

**Ce qu'il faut capturer :**
- La sortie rouge montrant l'échec du test
- Le message d'erreur indiquant que la décision est REJECT au lieu de ACCEPT
- Le code de sortie 1

**Nom du fichier :** `reports/figures/tp2-test-failed.png`

---

## Capture 4 : Dataset invalide

**Commande à exécuter :**
```powershell
$env:PYTHONPATH="."
uv run --locked python -m maintenance_ml.data.validate --data data/external/machines_invalid.csv
```

**Ce qu'il faut capturer :**
- La sortie JSON montrant "status": "FAIL"
- Les erreurs identifiées : machine_type=X, tool_wear_min=-10, machine_failure=3
- Le code de sortie 1 (erreur)

**Nom du fichier :** `reports/figures/tp2-invalid-dataset.png`

---

## Capture 5 : Baseline et seuils

**Pas de commande** - Il faut ouvrir les fichiers dans un éditeur de texte.

**Ce qu'il faut capturer :**
- Ouvrez `quality_gates/baseline_metrics.json` et montrez les métriques de référence :
  - accuracy: 0.9704
  - precision: 0.76
  - recall: 0.38
  - f1: 0.5066666667
- Ouvrez `params.yaml` et montrez la section quality_gate :
  - min_recall: 0.35
  - min_precision: 0.70
  - min_f1: 0.45
  - max_recall_drop: 0.10
  - max_f1_drop: 0.10

Vous pouvez capturer les deux fichiers côte à côte ou les afficher dans un terminal avec :
```powershell
Get-Content quality_gates/baseline_metrics.json
Get-Content params.yaml
```

**Nom du fichier :** `reports/figures/tp2-baseline-thresholds.png`

---

## Capture 6 : Scénario ACCEPT

**Commande à exécuter :**
```powershell
$env:PYTHONPATH="."
uv run --locked python -m maintenance_ml.modeling.quality_gate
```

**Ce qu'il faut capturer :**
- La sortie JSON montrant "decision": "ACCEPT"
- Les 5 checks tous avec "passed": true
- "reasons": [] (vide, car aucune règle échouée)
- Le code de sortie 0 (succès)

**Nom du fichier :** `reports/figures/tp2-scenario-accept.png`

---

## Capture 7 : Scénario REJECT

Le scénario REJECT est déjà créé et archivé. Pour capturer la sortie :

**Option A :** Utiliser l'archivage déjà créé
```powershell
Get-Content reports/scenarios/reject/quality_gate_decision.json
```

**Option B :** Recréer temporairement (et restaurer après)
```powershell
# Sauvegarder
Copy-Item params.yaml params.yaml.backup

# Modifier params.yaml (min_recall: 0.40)
# [Modifier manuellement dans l'éditeur]

# Lancer
$env:PYTHONPATH="."
uv run --locked python -m maintenance_ml.modeling.quality_gate

# CAPTURER ICI

# Restaurer
Copy-Item params.yaml.backup params.yaml
```

**Ce qu'il faut capturer :**
- La sortie JSON montrant "decision": "REJECT"
- Au moins un check avec "passed": false (minimum_recall)
- "reasons": ["règle échouée : minimum_recall"]
- Le code de sortie 1 (échec)

**Nom du fichier :** `reports/figures/tp2-scenario-reject.png`

---

## Capture 8 : Arrêt du pipeline

**Pour démontrer l'arrêt sur données invalides :**

1. Sauvegardez le dataset valide :
```powershell
Copy-Item data/raw/machines.csv data/raw/machines.csv.backup
```

2. Remplacez par le dataset invalide :
```powershell
Copy-Item data/external/machines_invalid.csv data/raw/machines.csv
```

3. Essayez de lancer la validation :
```powershell
$env:PYTHONPATH="."
uv run --locked python -m maintenance_ml.data.validate --data data/raw/machines.csv
```

4. Capturez l'échec

5. Restaurez le dataset valide :
```powershell
Copy-Item data/raw/machines.csv.backup data/raw/machines.csv
```

**Ce qu'il faut capturer :**
- La commande de validation
- La sortie montrant l'échec (status: FAIL)
- Les erreurs identifiées
- Le code de sortie 1
- (Optionnel) Montrez que les artefacts train/test n'ont pas été créés

**Nom du fichier :** `reports/figures/tp2-pipeline-stop.png`

---

## Conseils pour de bonnes captures

1. **Montrez la commande et la sortie** : La capture doit inclure la commande exécutée ET le résultat
2. **Contexte lisible** : Utilisez un fond clair et une police lisible
3. **Taille raisonnable** : Les captures ne doivent pas être trop grandes
4. **Légende** : Ajoutez une légende explicite dans le rapport expliquant ce que la capture démontre
5. **Format PNG** : Utilisez PNG pour la qualité

---

## Vérification finale

Après avoir pris toutes les captures, vérifiez :
```powershell
Get-ChildItem reports/figures/
```

Vous devriez voir :
- tp2-installation-doctor.png
- tp2-tests-passed.png
- tp2-test-failed.png
- tp2-invalid-dataset.png
- tp2-baseline-thresholds.png
- tp2-scenario-accept.png
- tp2-scenario-reject.png
- tp2-pipeline-stop.png
