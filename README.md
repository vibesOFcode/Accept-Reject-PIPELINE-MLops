# Kit TP2 de référence — Tests, validation et quality gate

Le TP2 commence avec votre livrable du TP1. Ne recréez pas un projet parallèle :
copiez le projet TP1 validé dans ce dossier de travail et conservez son modèle,
sa configuration, ses métriques, son manifeste et son run MLflow.

Le kit fourni est une référence exécutable de secours lorsque le livrable TP1
n'est pas disponible. Il contient une implémentation complète des contrôles
pour permettre la reproduction et la comparaison ; le travail évalué doit
toutefois partir de votre propre livrable TP1.

## Transition TP1 → TP2

Le TP1 répond à la question :

> Avec quelles données, quels paramètres et quel code ce modèle a-t-il été produit ?

Le TP2 ajoute la question :

> Cette expérience et ce modèle peuvent-ils être acceptés ?

Le TP2 conserve le pipeline scikit-learn et la traçabilité MLflow du TP1, puis
ajoute un contrat de données, des tests, une baseline et une décision explicable.

## Technologies

- Python, pandas et scikit-learn : données, modèle et métriques ;
- Pandera : implémentation de référence du contrat de validation du DataFrame ;
- pytest : tests des règles et des scénarios ;
- DVC : orchestration des stages et des dépendances ;
- MLflow : traçabilité des runs et des artefacts ;
- YAML et JSON : configuration et preuves ;
- Make, uv et Git : exécution et environnement reproductibles.

Vous pouvez conserver Pandera ou choisir Great Expectations ou Soda. Dans tous
les cas, l'outil doit vérifier les mêmes règles et produire le même contrat
`reports/data_validation.json` avec les champs `status`, `rows`, `checks` et
`errors`. Deequ, Spark, Docker, FastAPI et CI/CD ne font pas partie du TP2.

## Démarrage

Depuis la racine du projet :

```bash
make install
make report
make doctor
make dvc-init
make validate-data
make pipeline
make validate-submission
make package ARCHIVE=MLOps_TP2_Nom_Prenom.zip
```

Le `Makefile` choisit un environnement Python selon le système : `.venv` sous
Windows et Linux natif, et `$HOME/.venvs/maintenance-ml-tp2` sous WSL. Sous
WSL, l'environnement reste ainsi dans le système de fichiers Linux : `uv`
n'essaie ni de réutiliser les fichiers `Scripts` de l'environnement Windows,
ni d'installer des paquets dans le dossier du projet monté depuis `/mnt/c`.
Utilisez les cibles `make` pour appliquer automatiquement ce choix ; pour lancer
`uv` directement sous WSL, préfixez la commande avec
`UV_PROJECT_ENVIRONMENT="$HOME/.venvs/maintenance-ml-tp2"`.

Lancez MLflow dans un autre terminal avant `make pipeline` :

```bash
make mlflow-server
```

`make dvc-init` initialise un dépôt DVC local sans exiger de dépôt Git. Cette
initialisation est nécessaire après l'extraction de l'archive. `make pipeline`
exécute d'abord `make test`, puis attend jusqu'à 30 secondes que le serveur
MLflow soit accessible avant de lancer DVC ; l'URL peut être modifiée avec
`MLFLOW_URL=...`. Le rapport JUnit est écrit dans
`reports/test_report.xml`.

## Pipeline final

```text
tests → validate → prepare → train → evaluate → quality_gate
     │                                      │
     └── données invalides : arrêt          ├── ACCEPT
                                            └── REJECT
```

Les stages `prepare`, `train` et `evaluate` reprennent la logique du TP1. Le
stage `quality_gate` compare les métriques du candidat à la baseline et aux
seuils de `params.yaml`.

Après `make pipeline`, les deux décisions reproductibles peuvent être
réenregistrées séparément avec `make scenario-accept` et `make scenario-reject`.
Le scénario de rejet utilise `reports/scenarios/reject/params_reject.yaml` et
vérifie que le CLI du quality gate retourne bien le code `1`.

## Sorties attendues

```text
dvc.lock
reports/data_validation.json
reports/metrics.json
reports/run_manifest.json
reports/quality_gate_decision.json
reports/test_report.xml
reports/tp2_report.md
reports/scenarios/accept/{metrics.json,quality_gate_decision.json,command.txt}
reports/scenarios/reject/{metrics.json,quality_gate_decision.json,command.txt}
```

Le manifeste TP2 conserve le hash des données, le run MLflow et, lorsqu'il est
disponible, le `parent_run_id` du TP1. La décision doit être calculée à partir
des métriques, de la baseline et de la policy : aucun statut ne doit être codé
en dur.

Lorsque vous partez réellement du TP1, conservez son manifeste dans
`models/run_manifest.json`. Le manifeste TP2 le référencera comme parent ; le
manifeste `reports/run_manifest.json` produit par TP2 ne doit jamais devenir
son propre parent lors d'une nouvelle exécution.

## Scénarios à conserver

Produisez deux scénarios séparés :

```text
reports/scenarios/accept/
reports/scenarios/reject/
```

Pour chacun, conservez les métriques, le JSON de décision, la commande exécutée
et une preuve commentée dans `reports/figures/`. La commande exacte doit être
copiée dans `command.txt` du scénario correspondant.

Le TP3 consommera le modèle accepté, son manifeste et
`reports/quality_gate_decision.json`.

Un seul compte rendu est attendu : `reports/tp2_report.md`. Il doit contenir
les réponses Q1 à Q7 du sujet, la matrice des contrôles et l'index des preuves.
`make validate-submission` vérifie la présence de ces sections, le remplacement
des marqueurs de réponse, le rapport JUnit vert, les huit preuves visuelles et
les deux scénarios. Créez ensuite l'archive avec `make package` : cette commande
rejoue le contrôle final et inclut les artefacts générés, y compris ceux ignorés
par Git. Nommez l'archive finale `MLOps_TP2_Nom_Prenom.zip`.
