# Stratégie CI/CD

| Critère | GitHub Actions | GitLab CI/CD |
|---|---|---|
| Efficacité | Les PR, contrôles et paquets GHCR sont accessibles dans GitHub. Un appel de workflow branche un nouveau dépôt sur Kraken. | `needs` permet d’exécuter des jobs en parallèle sans attendre une étape complète. GitLab CI/CD s’intègre naturellement avec les MR et le registre GitLab. |
| Maintenabilité | Un workflow commun garde la détection et les contrôles synchronisés entre les dépôts. Les scripts sont récupérés au SHA du workflow appelé. | Les configurations YAML peuvent être incluses et épinglées à une version. Avec les dépôts et GHCR du projet, une installation GitLab ajoute des accès et une configuration à maintenir. |

GitHub Actions est retenu pour centraliser les contrôles, l’historique des PR et les images dans l’organisation du projet. Les dépendances pip et les couches BuildKit bénéficient d’un cache. [Workflows réutilisables GitHub](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows), [GitLab CI/CD avec `needs`](https://docs.gitlab.com/ci/yaml/needs/).

| Critère | Airflow | Prefect |
|---|---|---|
| Efficacité | Les DAGs exposent le planning, les tentatives et les journaux. DockerOperator exécute directement l’image publiée pour le job. | Les déploiements peuvent planifier les flows et confier leur exécution à des workers et work pools. |
| Maintenabilité | Le DAG est généré depuis le manifeste et révisable dans Git. La pile locale fournit les composants Airflow et git-sync. | Les work pools centralisent la configuration d’exécution. Le projet devrait aussi adapter la génération des déploiements et documenter la gestion des workers. |

Airflow est retenu pour le déploiement GitOps demandé et pour la traçabilité du commit, visible dans l’interface. [Planification Airflow](https://airflow.apache.org/docs/apache-airflow/stable/authoring-and-scheduling/cron.html), [Work pools Prefect](https://docs.prefect.io/v3/concepts/work-pools).

## Collaboration

L’auteur prépare la PR et vérifie les contrôles. Un autre membre relit le diff et approuve avant la fusion. L’équipe protège `main` sur les dépôts de la plateforme, des jobs et de déploiement. La CI seule écrit directement ses DAGs dans `deployments/main` avec sa deploy key. Les mainteneurs passent par une PR pour un rollback.
