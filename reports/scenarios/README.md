# Scénarios Quality Gate

## Scénario ACCEPT
Le scénario ACCEPT est archivé dans `reports/scenarios/accept/` avec:
- `metrics.json` - Les métriques actuelles du modèle
- `quality_gate_decision.json` - La décision ACCEPT avec tous les checks passés
- `command.txt` - La commande exacte utilisée

## Scénario REJECT
Le scénario REJECT doit être créé manuellement avant la soumission finale car le script de validation utilise params.yaml et baseline_metrics.json actuels pour vérifier les deux scénarios, ce qui crée un conflit si les scénarios ne sont pas cohérents avec la configuration actuelle.

### Méthode 1: Modifier un seuil (recommandée)
```powershell
# Sauvegarder params.yaml
Copy-Item params.yaml params.yaml.backup

# Modifier params.yaml pour rendre le modèle rejeté
# Par exemple, augmenter min_recall à 0.40 (au-dessus de 0.38 actuel)
# Ou augmenter min_precision à 0.80 (au-dessus de 0.76 actuel)

# Lancer le quality gate
$env:PYTHONPATH="."
uv run --locked python -m maintenance_ml.modeling.quality_gate

# Archiver les résultats
New-Item -ItemType Directory -Force -Path reports/scenarios/reject
Copy-Item reports/quality_gate_decision.json reports/scenarios/reject/
Copy-Item reports/metrics.json reports/scenarios/reject/
Copy-Item params.yaml reports/scenarios/reject/params_reject.yaml
"# REJECT scenario with modified thresholds" | Out-File reports/scenarios/reject/command.txt

# Restaurer params.yaml
Copy-Item params.yaml.backup params.yaml
```

### Méthode 2: Modifier la baseline
```powershell
# Sauvegarder baseline_metrics.json
Copy-Item quality_gates/baseline_metrics.json quality_gates/baseline_metrics.json.backup

# Modifier baseline_metrics.json pour créer un échec
# Par exemple, augmenter recall de 0.38 à 0.50
# Cela déclenchera l'échec de max_recall_drop car 0.38 < 0.50 - 0.10

# Lancer le quality gate
$env:PYTHONPATH="."
uv run --locked python -m maintenance_ml.modeling.quality_gate

# Archiver les résultats
New-Item -ItemType Directory -Force -Path reports/scenarios/reject
Copy-Item reports/quality_gate_decision.json reports/scenarios/reject/
Copy-Item reports/metrics.json reports/scenarios/reject/
Copy-Item quality_gates/baseline_metrics.json reports/scenarios/reject/baseline_reject.yaml
"# REJECT scenario with modified baseline" | Out-File reports/scenarios/reject/command.txt

# Restaurer baseline_metrics.json
Copy-Item quality_gates/baseline_metrics.json.backup quality_gates/baseline_metrics.json
```

### Note importante
Après avoir créé le scénario REJECT, vous devez restaurer params.yaml et baseline_metrics.json à leur état original pour que le scénario ACCEPT reste valide. Le script de validation échouera si les deux scénarios ne sont pas cohérents avec la configuration actuelle.

Dans le rapport TP2, documentez:
- La méthode utilisée pour créer le scénario REJECT
- Les modifications apportées
- La commande exacte exécutée
- Le résultat (code de sortie non nul)
