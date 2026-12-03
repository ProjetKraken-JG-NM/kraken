# Architecture et contrat d’un job

```mermaid
flowchart LR
    A[Dépôt de job] --> B[Détection et validation du manifeste]
    B --> C[Lint et tests]
    C --> D[Build Docker]
    C --> R[Rapports Actions]
    D -->|Push sur main| E[GHCR]
    E -->|Avec manifeste| F[DAG généré dans deployments]
    F -->|git-sync| G[Airflow]
    E -->|Image épinglée| G
```

Le workflow lit la racine du dépôt. Une seule règle doit correspondre. Les commandes de CI s’exécutent depuis la racine du job.

| Type | Fichiers détectés | Lint | Test et artefact | Commande du conteneur |
|---|---|---|---|---|
| Python | `requirements.txt` et `app/main.py` | Ruff | pytest, JUnit XML | `python -m app.main` |
| dbt | `dbt_project.yml` | SQLFluff avec le dialecte DuckDB | `dbt build`, `run_results.json` et `manifest.json` | `dbt build` |
| Notebook | `main.ipynb` | nbQA avec Ruff | Papermill, notebook exécuté | Papermill avec le noyau Python 3 |

Un job dbt fournit aussi `profiles.yml` avec un profil DuckDB. Les trois types peuvent fournir `requirements-dev.txt` pour leurs tests. Pour dbt et notebook, `requirements.txt` est facultatif. En Python, la porte qualité s’exécute si `tests/test_quality.py` existe et publie son propre JUnit.

Un Dockerfile de job commence par `FROM ghcr.io/<organisation>/kraken-<type>`. Ajoutez les fichiers et commandes nécessaires au job, en gardant l’utilisateur d’exécution non-root. Sans Dockerfile, Kraken choisit `images/<type>/Dockerfile.standalone`. Les images de base sont publiées par le workflow [Images de base](https://github.com/ProjetKraken-JG-NM/kraken/actions/workflows/images.yml).

## Manifeste

`kraken.yml` est facultatif. Sa validation a lieu sur chaque PR et chaque push avant le build. Le [schéma JSON](../schema/kraken.schema.json) et le parseur cron sont partagés entre la CI et le générateur du DAG. Git-sync récupère les DAGs sur `deployments/main`. Le DAG trace le commit du job et associe son tag SHA au digest de l’image.

| Champ | Valeur | Défaut |
|---|---|---|
| `schedule` | Cron à cinq champs ou preset Airflow | Obligatoire |
| `retries` | Entier ≥ 0 | 0 |
| `retry_delay_minutes` | Entier > 0 | 5 |
| `timeout_minutes` | Entier > 0 | 60 |
| `env` | Objet avec des valeurs textuelles non secrètes | `{}` |

Utilisez les Connections ou Variables Airflow pour les secrets.
