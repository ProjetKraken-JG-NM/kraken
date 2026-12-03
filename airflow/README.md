# Airflow

Depuis `kraken/airflow`, lance la pile GitOps avec `docker compose up -d --build`.
Le dépôt synchronisé est configurable via `KRAKEN_DEPLOYMENTS_URL`.
Le [runbook](../docs/runbook.md) détaille les vérifications de déploiement.

## Lab 3

Avec Docker Desktop en mode conteneurs Linux, ouvre PowerShell dans `kraken/airflow`.

```powershell
docker compose -f docker-compose.lab.yml up -d --build
docker compose -f docker-compose.lab.yml exec airflow airflow dags list-import-errors
```

Ouvre [Airflow](http://localhost:8080), active `kraken_stations` et lance-le manuellement. Dans la vue **Grid**, sélectionne la tâche `stations`, puis **Logs**. Un run normal doit afficher `Écrit : output/stations.parquet`. Le cron est `0 6 * * *` en UTC et le DAG ne rattrape pas les dates passées.

Le scénario se choisit dans le formulaire de déclenchement.

| Scénario | Résultat attendu |
|---|---|
| `normal` | Le conteneur exécute le job Python. |
| `retry` | Le conteneur sort en erreur. Airflow retente deux fois à 30 secondes d'intervalle. |
| `timeout` | Le conteneur attend plus d'une minute. Airflow interrompt chaque tentative au bout d'une minute. |

L'image par défaut correspond au SHA complet du commit du Lab 2. Pour tester une autre version publiée, renseigne `$env:KRAKEN_JOB_IMAGE` avec son URL GHCR et son tag SHA complet, puis relance `docker compose -f docker-compose.lab.yml up -d`. Pour revenir à la version précédente, rétablis son tag SHA. Si le DAG signale un refus d'accès au socket Docker, définis `DOCKER_SOCKET_GID` avec le groupe numérique du socket du moteur Linux.

Ce mode charge le DAG d'exercice depuis `dags/`. Le [Lab 3b](lab3b.md) utilise le dépôt `deployments` et git-sync pour charger le DAG généré par la CI.
