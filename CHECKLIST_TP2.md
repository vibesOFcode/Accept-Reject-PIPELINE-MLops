# Checklist TP2 - Vérification de l'énoncé

## ✅ Points COMPLÉTÉS

### 1. Implémentation du Quality Gate
- ✅ Lecture des métriques et baseline (`reports/metrics.json`, `quality_gates/baseline_metrics.json`)
- ✅ Lecture des seuils depuis `params.yaml`
- ✅ Évaluation de toutes les règles (même après premier échec)
- ✅ Explication des règles échouées dans `reasons`
- ✅ Code de sortie cohérent (0 pour ACCEPT, 1 pour REJECT)
- ✅ Écriture de `reports/quality_gate_decision.json`
- ✅ Aucun codage en dur de ACCEPT/REJECT (décision calculée depuis checks)
- ✅ Fichier : `maintenance_ml/modeling/quality_gate.py` (déjà complet)

### 2. Intégration dans le pipeline
- ✅ Stage `quality_gate` dans `dvc.yaml`
- ✅ Dépendances : metrics.json, run_manifest.json, baseline_metrics.json
- ✅ Paramètres : min_recall, min_precision, min_f1, max_recall_drop, max_f1_drop
- ✅ Sortie : reports/quality_gate_decision.json
- ✅ Pipeline s'arrête si quality gate échoue (code sortie ≠ 0)

### 3. Tests logiciels
- ✅ Au moins 6 tests (22 tests dans `reports/test_report.xml`)
- ✅ Tests verts (22 passed, 0 failed, 0 error)
- ✅ Rapport JUnit : `reports/test_report.xml`
- ✅ Test volontairement cassé documenté dans le rapport

### 4. Validation des données
- ✅ Validation du dataset valide (`data/raw/machines.csv` - PASS)
- ✅ Validation du dataset invalide (`data/external/machines_invalid.csv` - FAIL)
- ✅ Fichier de validation : `reports/data_validation.json`
- ✅ Arrêt du pipeline sur données invalides (testé et documenté)

### 5. Baseline et policy
- ✅ Baseline documentée : `quality_gates/baseline_metrics.json`
- ✅ Policy paramétrable : `params.yaml` (section quality_gate)
- ✅ Seuils : min_recall=0.35, min_precision=0.70, min_f1=0.45, max_recall_drop=0.10, max_f1_drop=0.10
- ✅ Aucun seuil caché dans le code Python

### 6. Scénario ACCEPT
- ✅ Artefacts archivés dans `reports/scenarios/accept/`
- ✅ `metrics.json` copié
- ✅ `quality_gate_decision.json` copié (decision=ACCEPT)
- ✅ `command.txt` avec commande exacte
- ✅ Documenté dans le rapport TP2 (section 4)

### 7. Questions Q1-Q7
- ✅ Q1 : Différence test logiciel vs quality gate ML
- ✅ Q2 : Pourquoi rejeter données invalides avant split
- ✅ Q3 : Comment changeraient les seuils si coût faux négatif augmente
- ✅ Q4 : Scénario accuracy ↑ mais recall inacceptable
- ✅ Q5 : Diagnostic d'un rejet
- ✅ Q6 : Règle par segment et risque fragmentation
- ✅ Q7 : Arbitrage technique vs métier
- ✅ Toutes les réponses > 80 caractères

### 8. Rapport TP2
- ✅ Section 0 : Continuité avec TP1 et synthèse du pipeline
- ✅ Section 1 : Tests implémentés
- ✅ Section 2 : Validation des données
- ✅ Section 3 : Baseline, policy et seuils
- ✅ Section 4 : Scénario ACCEPT
- ✅ Section 5 : Scénario REJECT (documenté avec méthode de création)
- ✅ Section 6 : Matrice des contrôles
- ✅ Questions Q1-Q7 : Réponses obligatoires
- ✅ Index des preuves visuelles (chemins documentés)
- ✅ Conclusion

---

## ⏳ Points À FAIRE

### 1. Scénario REJECT (CRITIQUE - à faire juste avant soumission)
- ⏳ Créer le dossier `reports/scenarios/reject/`
- ⏳ Modifier temporairement `params.yaml` (ex: min_recall: 0.40)
- ⏳ Lancer le quality gate pour obtenir REJECT
- ⏳ Copier `reports/quality_gate_decision.json` dans `reports/scenarios/reject/`
- ⏳ Copier `reports/metrics.json` dans `reports/scenarios/reject/`
- ⏳ Créer `command.txt` avec la commande exacte
- ⏳ **RESTAURER IMMÉDIATEMENT** `params.yaml` à l'état ACCEPT
- ⏳ Prendre la capture `tp2-scenario-reject.png`

**Note** : Le script de validation utilise params.yaml actuel pour vérifier les deux scénarios, donc params.yaml doit être à l'état ACCEPT lors de la soumission finale.

### 2. Preuves visuelles (8 captures)
- ⏳ `reports/figures/tp2-installation-doctor.png` - Sortie de `make doctor`
- ⏳ `reports/figures/tp2-tests-passed.png` - Sortie de `make test` (22 passed)
- ⏳ `reports/figures/tp2-test-failed.png` - Test volontairement cassé
- ⏳ `reports/figures/tp2-invalid-dataset.png` - Validation sur machines_invalid.csv
- ⏳ `reports/figures/tp2-baseline-thresholds.png` - Contenu baseline_metrics.json et params.yaml
- ⏳ `reports/figures/tp2-scenario-accept.png` - Quality gate ACCEPT
- ⏳ `reports/figures/tp2-scenario-reject.png` - Quality gate REJECT (après création scénario)
- ⏳ `reports/figures/tp2-pipeline-stop.png` - Pipeline arrêté sur données invalides

### 3. Validation finale
- ⏳ Exécuter `make validate-submission`
- ⏳ Corriger les erreurs si nécessaire

### 4. Création de l'archive
- ⏳ Exécuter `make package ARCHIVE=MLOps_TP2_Nom_Prenom.zip`
- ⏳ Vérifier que l'archive contient tous les artefacts

---

## 🔄 Points OPTIONNELS (Extension)

### Extension proposée
- ⏳ Choisir une extension parmi :
  - Quality gate par type de machine
  - Seuils adaptatifs
  - Rapport HTML
  - Test de robustesse aux perturbations
  - Analyse de calibration
  - Politique multi-objectifs
- ⏳ Présenter : besoin, règle/fichier ajouté, scénario de test, gain attendu, coût et risque

---

## 📝 Ordre recommandé avant soumission

1. **Créer le dossier figures**
   ```powershell
   mkdir reports/figures
   ```

2. **Prendre les 8 captures d'écran**
   - Installation et make doctor
   - Tests verts
   - Test cassé volontairement
   - Dataset invalide
   - Baseline et seuils
   - Scénario ACCEPT
   - (Après création REJECT) Scénario REJECT
   - Arrêt du pipeline

3. **Créer le scénario REJECT** (juste avant soumission)
   - Suivre les instructions dans `reports/scenarios/README.md`
   - Important : restaurer params.yaml immédiatement après

4. **Valider la soumission**
   ```powershell
   make validate-submission
   ```

5. **Créer l'archive**
   ```powershell
   make package ARCHIVE=MLOps_TP2_Nom_Prenom.zip
   ```

---

## ✅ État actuel

- **Quality gate** : ✅ Implémenté et fonctionnel
- **Pipeline** : ✅ Intégré avec DVC
- **Tests** : ✅ 22 tests verts
- **Validation données** : ✅ Fonctionne pour valides et invalides
- **Baseline/Policy** : ✅ Documentée et paramétrable
- **Scénario ACCEPT** : ✅ Créé et archivé
- **Scénario REJECT** : ⏳ À créer manuellement avant soumission
- **Rapport TP2** : ✅ Complété avec Q1-Q7
- **Preuves visuelles** : ⏳ 8 captures à prendre
- **Extension** : ⏳ Optionnelle (non requise)
