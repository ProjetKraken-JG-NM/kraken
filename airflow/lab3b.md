# Lab 3b — Déploiement GitOps du job Stations

Le manifeste à la racine de `kraken-bootstrap` définit le cron, les retries et le timeout. Sur un push sur `main`, la CI publie l'image GHCR et génère `dags/kraken-bootstrap.py` dans le dépôt `deployments`. Le DAG épingle l'image au SHA du commit. Airflow lit le dépôt toutes les 30 secondes via git-sync.

## Vérification locale

Depuis la racine de `kraken`, utilise le SHA d'une image déjà publiée.

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install PyYAML==6.0.3
.venv/Scripts/python scripts/render_dag.py --manifest ../kraken-bootstrap/kraken.yml --dag-id kraken-bootstrap --image ghcr.io/jgbry/kraken-bootstrap:05e1d2c3411b7c4a8f8cebc05fabe6380d3fe86b --commit 05e1d2c3411b7c4a8f8cebc05fabe6380d3fe86b --out-dir "$env:TEMP/kraken-dags"
.venv/Scripts/python -m py_compile "$env:TEMP/kraken-dags/kraken-bootstrap.py"
```

Le run de test local `lab3b_local` a réussi dans une stack Airflow isolée et a produit `stations.parquet`. git-sync a lu un dépôt temporaire pour ce test.

## Mise en service sur GitHub

Le dépôt local `deployments` contient son commit d'initialisation avec `dags/.gitkeep`. Crée le dépôt public `ProjetKraken-JG-NM/deployments` et initialise `main` avec ce commit avant d'activer le ruleset. Impose ensuite une PR avec zéro approbation et une exception réservée aux deploy keys. Crée une clé SSH dédiée hors des dépôts, ajoute la clé publique en tant que deploy key avec droit d'écriture sur `deployments`, et stocke la clé privée dans le secret `KRAKEN_DEPLOY_KEY` de `kraken-bootstrap`. Une fois le secret enregistré, supprime la copie locale de la clé dédiée. Publie ensuite les fichiers de `kraken` avant les PR qui ajoutent le manifeste puis l'appelant dans `kraken-bootstrap`.

Quand le premier DAG est publié, arrête la stack Airflow du Lab 3 avec `docker compose down` depuis `kraken/airflow`, puis lance `docker compose -f docker-compose.gitsync.yml up -d --build`. Ouvre [Airflow](http://localhost:8080), active `kraken-bootstrap` et déclenche un run.

Pour le rollback, ouvre une PR dans `kraken-bootstrap` qui annule, avec `git revert`, le commit de modification du cron. Une fois la PR fusionnée, la CI reconstruit l'image sous le nouveau SHA, génère le DAG avec le cron restauré et le publie. git-sync récupère ce DAG pour Airflow.
