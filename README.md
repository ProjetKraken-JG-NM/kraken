# Kraken

Kraken détecte les jobs Python, dbt DuckDB et notebook, exécute leurs contrôles et les conteneurise. Sur `main`, la CI publie l’image dans GHCR et génère un DAG Airflow si le job fournit un manifeste.

- [Architecture et contrat d’un job](docs/architecture.md)
- [Déploiement, rollback et vérifications du duel](docs/runbook.md)
- [Choix de la CI et de l’orchestrateur](docs/strategy.md)
