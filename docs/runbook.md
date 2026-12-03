# Runbook

## Ajouter un job

1. Préparez le job selon le [contrat Kraken](architecture.md). Pour reprendre un job du Lab 4 dont le Dockerfile commence par `FROM python:…`, retirez ce fichier dans la PR du job pour utiliser le mode standalone, ou adaptez-le à la base Kraken et vérifiez le résultat.
2. Rendez publics les trois paquets `kraken-python`, `kraken-dbt` et `kraken-notebook` après leur première publication. Si le job est planifié, configurez le secret `KRAKEN_DEPLOY_KEY` et son accès en écriture à `deployments`.
3. Placez ce workflow dans `.github/workflows/ci.yml` et remplacez `ORGANISATION` par l’organisation qui publie Kraken.

```yaml
name: ci
on:
  push:
  pull_request:
permissions:
  contents: read
  packages: write
jobs:
  kraken:
    uses: ORGANISATION/kraken/.github/workflows/kraken.yml@main
    secrets:
      KRAKEN_DEPLOY_KEY: ${{ secrets.KRAKEN_DEPLOY_KEY }}
```

4. Sur `main`, exigez une review et les checks `kraken / lint-test` et `kraken / build-push`. Le premier couvre la détection, le manifeste, le lint et les tests. Le second couvre le Dockerfile et la construction de l’image.

Le caller optionnel de promotion `prod` du Lab 4 doit installer `kraken/scripts/requirements.txt` avant d’appeler le générateur. Réutilisez le tag SHA avec le digest dans l’argument `--image`.

## Vérifier un déploiement

1. Sur un push de `main`, vérifiez le workflow puis le paquet GHCR du job. Rendez le paquet public pour que Docker puisse le récupérer dans Airflow.
2. Vérifiez le nouveau fichier `dags/dev/<job>-dev.py` dans `deployments`, le tag `commit:<sha>` et le digest de l’image.
3. Ouvrez un terminal dans `airflow/`. Pour une autre organisation, remplacez l’URL par celle de votre dépôt public `deployments`.

```powershell
$env:KRAKEN_DEPLOYMENTS_URL = "https://github.com/ORGANISATION/deployments.git"
docker compose up -d --build
docker compose logs git-sync
docker compose exec airflow airflow dags list-import-errors
```

4. Vérifiez que le DAG est actif, déclenchez-le et consultez les logs de `run_job`. [Airflow local](http://localhost:8080).

## Rollback

Pour l’oral, choisissez un seul dépôt de job. Fusionnez une PR qui change uniquement `schedule` de `0 6 * * *` à `30 6 * * *`. Attendez le commit du DAG dans `deployments/main` et vérifiez le nouveau cron dans Airflow. Depuis la PR fusionnée du job, utilisez **Revert** et faites approuver la PR par un autre membre. Gardez cette PR ouverte jusqu’à la démonstration.

Pendant l’oral, fusionnez le revert. Suivez le run GitHub Actions du job, le commit du DAG et git-sync. Vérifiez le retour à `0 6 * * *` dans Airflow, puis lancez le DAG à la main lorsque le tag `commit:<sha>` correspond au commit attendu.

## Rejouer avant une fusion

Faites pointer les PR temporaires des six dépôts d’exemple vers la branche candidate de Kraken. Gardez le déclencheur `pull_request`. Pour les dépôts reçus au duel, suivez la fiche et faites exécuter leur contenu dans les dépôts de CI dédiés, avec les secrets factices.

| Exemple | Résultat attendu |
|---|---|
| Python, dbt, notebook | Lint, tests et build verts |
| Python avec test cassé | Échec des tests |
| Python avec manifeste invalide | Échec de la validation, avant le build |
| Dépôt à deux types | Échec de la détection avec les deux types affichés |

Pour chaque run, téléchargez `test-report` depuis **Artifacts**. Relevez les liens des runs de vos dépôts pour la soutenance. [Historique Actions de kraken-bootstrap](https://github.com/ProjetKraken-JG-NM/kraken-bootstrap/actions/workflows/ci.yml), [Tests de la plateforme Kraken](https://github.com/ProjetKraken-JG-NM/kraken/actions/workflows/checks.yml).
