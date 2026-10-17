# Guide de capture d'écran via Makefile - TP2

## Préparation

Créez d'abord le dossier pour les captures :
```powershell
make report
```
(Cette commande crée le dossier `reports/figures` automatiquement)

---

## Capture 1 : Installation et make doctor

**Commande Makefile :**
```powershell
make doctor
```

**Ce qu'il faut capturer :**
- La sortie complète montrant que uv, git, dvc, pytest, mlflow et pandera sont installés
- Les versions de chaque outil
- Le message final "Environnement TP2 prêt"

**Nom du fichier :** `reports/figures/tp2-installation-doctor.png`

---

## Capture 2 : Tests verts

**Commande Makefile :**
```powershell
make test
```

**Ce qu'il faut capturer :**
- La sortie montrant "22 passed" (ou nombre exact de tests)
- Aucun échec ou erreur
- Le message indiquant que le rapport JUnit a été créé

**Nom du fichier :** `reports/figures/tp2-tests-passed.png`

---

## Capture 3 : Test volontairement cassé

Le rapport mentionne déjà un test temporaire qui a été créé. Pour recréer cette capture :

1. Créez un fichier de test temporaire `tests/test_controlled_failure_tmp.py` avec ce contenu :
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

2. Exécutez le test avec pytest directement :
```powershell
PYTHONPATH=. uv run --locked python -m pytest tests/test_controlled_failure_tmp.py -v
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

**Commande Makefile :**
```powershell
make validate-data
```

**MAIS** pour capturer le dataset invalide, il faut modifier temporairement params.yaml :

1. Sauvegardez params.yaml :
```powershell
Copy-Item params.yaml params.yaml.backup
```

2. Modifiez params.yaml pour pointer vers le dataset invalide :
```yaml
data:
  path: data/external/machines_invalid.csv
```

3. Exécutez :
```powershell
make validate-data
```

4. Capturez l'échec

5. Restaurez params.yaml :
```powershell
Copy-Item params.yaml.backup params.yaml
```

**Ce qu'il faut capturer :**
- La sortie JSON montrant "status": "FAIL"
- Les erreurs identifiées : machine_type=X, tool_wear_min=-10, machine_failure=3
- Le code de sortie 1 (erreur)

**Nom du fichier :** `reports/figures/tp2-invalid-dataset.png`

---

## Capture 5 : Baseline et seuils

**Pas de commande Makefile** - Il faut ouvrir les fichiers dans un éditeur de texte.

**Ce qu'il faut capturer :**
- Ouvrez `quality_gates/baseline_metrics.json` et montrez les métriques de référence
- Ouvrez `params.yaml` et montrez la section quality_gate

Vous pouvez aussi utiliser :
```powershell
Get-Content quality_gates/baseline_metrics.json
Get-Content params.yaml
```

**Nom du fichier :** `reports/figures/tp2-baseline-thresholds.png`

---

## Capture 6 : Scénario ACCEPT

**Commande Makefile :**
```powershell
make quality-gate
```

**Ce qu'il faut capturer :**
- La sortie JSON montrant "decision": "ACCEPT"
- Les 5 checks tous avec "passed": true
- "reasons": [] (vide)
- Le code de sortie 0 (succès)

**Nom du fichier :** `reports/figures/tp2-scenario-accept.png`

---

## Capture 7 : Scénario REJECT

Le scénario REJECT est déjà créé et archivé. Deux options :

**Option A : Utiliser l'archivage déjà créé**
```powershell
Get-Content reports/scenarios/reject/quality_gate_decision.json
```

**Option B : Recréer temporairement avec Makefile**

1. Sauvegardez params.yaml :
```powershell
Copy-Item params.yaml params.yaml.backup
```

2. Modifiez params.yaml (min_recall: 0.40 au lieu de 0.35)

3. Exécutez :
```powershell
make quality-gate
```

4. Capturez le REJECT

5. Restaurez params.yaml :
```powershell
Copy-Item params.yaml.backup params.yaml
```

**Ce qu'il faut capturer :**
- La sortie JSON montrant "decision": "REJECT"
- Au moins un check avec "passed": false
- "reasons": ["règle échouée : minimum_recall"]
- Le code de sortie 1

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
make validate-data
```

4. Capturez l'échec

5. Restaurez le dataset valide :
```powershell
Copy-Item data/raw/machines.csv.backup data/raw/machines.csv
```

**Ce qu'il faut capturer :**
- La commande `make validate-data`
- La sortie montrant l'échec (status: FAIL)
- Les erreurs identifiées
- Le code de sortie 1

**Nom du fichier :** `reports/figures/tp2-pipeline-stop.png`

---

## Résumé des commandes Makefile

| Capture | Commande Makefile | Notes |
|---------|-------------------|-------|
| 1. Installation | `make doctor` | Direct |
| 2. Tests verts | `make test` | Direct |
| 3. Test cassé | pytest manuel | Créer fichier temporaire |
| 4. Dataset invalide | `make validate-data` | Modifier params.yaml temporairement |
| 5. Baseline/seuils | Ouvrir fichiers | Pas de commande |
| 6. Scénario ACCEPT | `make quality-gate` | Direct |
| 7. Scénario REJECT | `make quality-gate` | Modifier params.yaml temporairement |
| 8. Arrêt pipeline | `make validate-data` | Remplacer dataset temporairement |

---

## Vérification finale

Après avoir pris toutes les captures, vérifiez :
```powershell
Get-ChildItem reports/figures/
```

Vous devriez voir les 8 fichiers PNG.
