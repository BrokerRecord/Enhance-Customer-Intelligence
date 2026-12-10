# 🎯 Enhance Customer Intelligence — Analyse du comportement client et modélisation prédictive

**Projet personnel · Data Analytics · Data Engineering · Machine Learning · Business Intelligence**

[![CI](https://github.com/BrokerRecord/Enhance-Customer-Intelligence/actions/workflows/ci.yml/badge.svg)](https://github.com/BrokerRecord/Enhance-Customer-Intelligence/actions/workflows/ci.yml)

## Présentation

> Ce dépôt prolonge le projet [Customer Intelligence](https://github.com/BrokerRecord/Customer-Intelligence) en y ajoutant une chaîne data engineering : Docker, Airflow, dbt, PySpark et intégration continue.

Ce projet explore les données transactionnelles historiques **Online Retail II (2009–2011)** pour analyser les ventes, segmenter les clients, estimer le risque d'attrition et prévoir leur valeur future. Il combine préparation des données avec Python, analyses RFM, modèles de machine learning, modélisation de la valeur vie client et visualisation dans Power BI.

La chaîne de préparation est aussi industrialisée : **Airflow** orchestre l'ingestion, le nettoyage (pandas ou **PySpark**) et le chargement dans **PostgreSQL**, puis **dbt** construit un schéma en étoile testé. L'ensemble tourne avec **Docker Compose** et chaque modification est vérifiée par **GitHub Actions**.

> Projet de portfolio réalisé sur des données historiques : les prévisions ne sont pas des revenus réalisés et l'expérimentation marketing est entièrement simulée. Le dépôt ne constitue pas une application déployée en production.

### Chiffres clés

| Indicateur                                    |        Résultat |
| --------------------------------------------- | --------------: |
| Lignes transactionnelles initiales            |       1 067 371 |
| Lignes conservées après nettoyage             |         779 425 |
| Clients uniques                               |           5 878 |
| Produits distincts                            |           4 631 |
| Pays représentés                              |              41 |
| Chiffre d'affaires historique calculé         | 17 374 804,27 £ |
| Segments RFM                                  |              11 |
| Modèles de classification comparés            |               4 |
| Clients inclus dans la modélisation du churn  |           5 281 |
| Clients avec prévision de CLV                 |           3 626 |
| Tests dbt automatisés                         |              88 |
| Pages Power BI sur l'entrepôt                 |               5 |
| Moteurs de nettoyage aux résultats identiques | pandas, PySpark |

## Tableau de bord Power BI

Le rapport [`Customer Intelligence Warehouse Dashboard.pbix`](powerbi/Customer%20Intelligence%20Warehouse%20Dashboard.pbix) est construit directement sur l'entrepôt PostgreSQL alimenté par le pipeline (`localhost:5433`, base `warehouse`, schéma `marts`, mode Import). Il exploite le schéma en étoile dbt : la table de faits `fct_sales` est reliée à `dim_date`, `dim_customer`, `dim_product` et `dim_country` (relations plusieurs-à-un, filtrage unidirectionnel), et `dim_date` est marquée comme table de dates pour les calculs temporels. Toutes les mesures DAX sont documentées dans [`powerbi/dax_measures.md`](powerbi/dax_measures.md).

Le chiffre d'affaires affiché par la mesure `[Revenue]` (**17 374 804,27 £**) est identique au total de la table d'audit `raw.load_audit` : le rapport et le pipeline sont cohérents de bout en bout.

| Page             | Question traitée                                                  | À retenir                                                                             |
| ---------------- | ----------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| Vue d'ensemble   | L'activité progresse-t-elle et qui génère le chiffre d'affaires ? | 17,37 M£ · 36 969 commandes · 5 878 clients · panier moyen de 469,98 £                |
| Segmentation RFM | Quels clients récompenser, lesquels reconquérir ?                 | 1 811 Champions (30,8 % des clients) génèrent 75,7 % du CA ; 694 clients « At Risk »  |
| Produits         | Quels produits et catégories portent le CA ?                      | 4 631 produits, 10,5 millions d'unités vendues, prix unitaire moyen pondéré de 1,65 £ |
| Géographie       | Quelle dépendance au Royaume-Uni, où croître à l'étranger ?       | 82,8 % du CA au Royaume-Uni ; 41 pays ; l'Irlande (EIRE) est le 1er marché étranger   |
| Saisonnalité     | Quand les clients achètent-ils ?                                  | Pic en novembre ; le T4 pèse 35,5 % du CA ; commandes concentrées autour de midi      |

### Vue d'ensemble

![Vue d'ensemble](powerbi/screenshots/warehouse/01_vue_ensemble.png)

### Segmentation RFM

![Segmentation RFM](powerbi/screenshots/warehouse/02_segmentation_rfm.png)

### Géographie

![Géographie](powerbi/screenshots/warehouse/04_geographie.png)

<details>
<summary><b>Voir les pages Produits et Saisonnalité</b></summary>

![Produits](powerbi/screenshots/warehouse/03_produits.png)

![Saisonnalité](powerbi/screenshots/warehouse/05_saisonnalite.png)

</details>

### Enseignements métier

- **Concentration du revenu :** moins d'un tiers des clients (Champions) génère les trois quarts du chiffre d'affaires. Les fidéliser est la priorité.
- **Reconquête :** les 694 clients « At Risk » n'ont pas acheté depuis 486 jours en moyenne mais dépensaient 1 145 £ chacun : c'est la cible naturelle d'une campagne de réactivation.
- **International :** quelques grossistes concentrent le CA à l'étranger (EIRE : 616 571 £ pour seulement 5 clients ; Pays-Bas : panier moyen de 2 430 £). La croissance hors Royaume-Uni passe par des comptes B2B.
- **Saisonnalité :** septembre à novembre préparent Noël ; stocks et campagnes doivent être prêts dès la fin de l'été. Le samedi ne compte quasiment aucune commande.

> Le tableau de bord d'origine (churn, CLV, campagne marketing simulée) reste disponible dans le projet [Customer Intelligence](https://github.com/BrokerRecord/Customer-Intelligence).

## Pipeline data engineering

```mermaid
flowchart LR
    A[UCI Online Retail II<br/>Excel, 2 feuilles] -->|ingest| B[(data/raw<br/>Parquet)]
    B -->|clean_pandas| C[(data/processed<br/>Parquet)]
    B -->|clean_spark| C
    C -->|load COPY| D[(Postgres<br/>raw.transactions_clean)]
    D -->|dbt staging| E[stg_transactions]
    E -->|dbt intermediate| F[int_customer_metrics<br/>int_customer_rfm]
    E & F -->|dbt marts| G[fct_sales + dim_customer<br/>dim_product, dim_date, dim_country]
    G --> H[mart_segment_kpis<br/>mart_monthly_revenue]
    G & H --> I[Power BI / SQL]
```

Le DAG Airflow `customer_intelligence_pipeline` enchaîne :

```text
ingest ─> choose_cleaning_engine ─┬─> clean_pandas ─┬─> load_warehouse ─> dbt_build
                                  └─> clean_spark  ─┘
```

| Étape             | Code                                                         | Rôle                                                                                                                                                                                                    |
| ----------------- | ------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Ingestion         | [`ingest.py`](src/customer_intelligence/ingest.py)           | Lit les deux feuilles Excel (ou les télécharge depuis l'UCI), harmonise les colonnes et les types, attribue un identifiant à chaque ligne source, écrit un fichier Parquet.                             |
| Nettoyage pandas  | [`clean.py`](src/customer_intelligence/clean.py)             | Reprend les règles du notebook 01 : valeurs manquantes, doublons, annulations, quantités et prix non positifs, puis marquage des transactions _Wholesale_ / _Bulk Corporate_ et des clients grossistes. |
| Nettoyage PySpark | [`spark_clean.py`](src/customer_intelligence/spark_clean.py) | Mêmes règles avec l'API DataFrame de Spark (fenêtres, percentiles exacts). Un test vérifie que pandas et Spark produisent exactement les mêmes lignes.                                                  |
| Chargement        | [`load.py`](src/customer_intelligence/load.py)               | `TRUNCATE` + `COPY` dans une seule transaction vers `raw.transactions_clean`, plus une ligne d'audit dans `raw.load_audit`.                                                                             |
| Transformations   | [`dbt/`](dbt/)                                               | Staging, calcul RFM en SQL, schéma en étoile et tables d'analyse. `dbt build` exécute les modèles et les tests dans l'ordre des dépendances.                                                            |

### Résultats du pipeline sur le jeu de données complet

Le DAG a été exécuté sur le fichier complet `online_retail_II.xlsx`, une fois avec chaque moteur de nettoyage. La tâche du moteur non choisi est ignorée (_skipped_) grâce à la branche `choose_cleaning_engine`.

**Exécution avec pandas**

![DAG Airflow exécuté avec pandas](reports/airflow_dag_pandas.png)

**Exécution avec PySpark**

![DAG Airflow exécuté avec PySpark](reports/airflow_dag_spark.png)

La table d'audit `raw.load_audit` enregistre chaque chargement. Les deux moteurs produisent exactement le même résultat, identique à celui du notebook 01 :

| Chargement | Moteur  | Lignes chargées | Chiffre d'affaires |
| ---------: | ------- | --------------: | -----------------: |
|          1 | pandas  |         779 425 |    17 374 804,27 £ |
|          2 | PySpark |         779 425 |    17 374 804,27 £ |

**Segmentation RFM recalculée en SQL (dbt)** — comparaison avec le notebook 02 :

| Segment             | Notebook 02 (pandas) | dbt (SQL) |
| ------------------- | -------------------: | --------: |
| Champions           |                1 821 |     1 811 |
| At Risk             |                  687 |       694 |
| Need Attention      |                  677 |       675 |
| Hibernating         |                  571 |       574 |
| Other               |                  517 |       517 |
| Loyal Customers     |                  488 |       493 |
| Potential Loyalists |                  483 |       482 |
| New Customers       |                  336 |       336 |
| Lost                |                  161 |       161 |
| Promising           |                  110 |       109 |
| About to Sleep      |                   27 |        26 |

Les écarts, inférieurs à 1 %, viennent du découpage en quartiles : `ntile(4)` en SQL et `pandas.qcut` ne répartissent pas les clients ex aequo de la même façon. Les Champions représentent **75,70 %** du chiffre d'affaires (75,89 % dans le notebook).

**Tendance mensuelle** (`marts.mart_monthly_revenue`) :

- **Forte saisonnalité au quatrième trimestre** : le chiffre d'affaires augmente dès septembre et culmine en novembre (1,17 M£ en novembre 2010, 1,16 M£ en novembre 2011), soit environ deux fois un mois ordinaire (550 000 à 650 000 £). Le nombre de commandes et de clients actifs suit la même courbe : le pic vient de clients plus nombreux, pas seulement de paniers plus gros.
- **Novembre plutôt que décembre** : une grande partie des clients sont des grossistes qui s'approvisionnent avant Noël ; décembre retombe à environ la moitié de novembre.
- **Activité stable d'une année sur l'autre** : les mois de 2011 sont proches des mêmes mois de 2010.
- **Décembre 2011 est incomplet** : les données s'arrêtent le 9 décembre 2011. Son montant (517 208 £) ne couvre que neuf jours et ne doit pas être lu comme une baisse.

### Schéma en étoile (dbt)

```mermaid
erDiagram
    fct_sales }o--|| dim_date : date_key
    fct_sales }o--|| dim_customer : customer_key
    fct_sales }o--|| dim_product : product_key
    fct_sales }o--|| dim_country : country_key
    fct_sales {
        bigint sales_key PK
        int date_key FK
        int customer_key FK
        text product_key FK
        text country_key FK
        text invoice_number
        int quantity
        numeric unit_price
        numeric line_amount
        text transaction_type
    }
    dim_customer {
        int customer_key PK
        text customer_segment
        text value_tier
        int rfm_total
        numeric total_spent
    }
    dim_product {
        text product_key PK
        text stock_code
        text product_category
    }
    dim_date {
        int date_key PK
        date full_date
        text year_month
        bool is_weekend
    }
    dim_country {
        text country_key PK
        text country
        text region
    }
```

| Couche (schéma Postgres) | Modèles                                                                                                            | Matérialisation |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------ | --------------- |
| `raw`                    | `transactions_clean`, `load_audit` (écrits par Python)                                                             | table           |
| `staging`                | `stg_transactions`, seeds `product_category_keywords` et `country_regions`                                         | vue             |
| `intermediate`           | `int_customer_metrics`, `int_customer_rfm`                                                                         | vue             |
| `marts`                  | `fct_sales`, `dim_customer`, `dim_product`, `dim_date`, `dim_country`, `mart_segment_kpis`, `mart_monthly_revenue` | table           |

**Grain de la table de faits :** une ligne par ligne de facture. Le numéro de facture reste dans la table de faits comme dimension dégénérée.

### Tests de qualité des données

`dbt build` exécute **88 tests**, tous réussis sur le jeu de données complet :

- **Tests génériques dbt** : `unique`, `not_null`, `accepted_values` et `relationships` (chaque clé étrangère de `fct_sales` existe dans sa dimension).
- **Tests génériques maison** ([`dbt/tests/generic/`](dbt/tests/generic/)) : `positive_value` et `not_cancelled_invoice`.
- **Tests singuliers** ([`dbt/tests/`](dbt/tests/)) : rapprochement du nombre de lignes et du chiffre d'affaires entre `raw` et `fct_sales`, somme des segments égale au total, un seul type de client par client, pays sans région (avertissement).
- **Test unitaire dbt** : `rfm_scores_and_segments` vérifie le sens des scores RFM et les règles de segmentation sur quatre clients fictifs.
- **pytest** : une règle de nettoyage par test, parité pandas/PySpark, ingestion Excel multi-feuilles, chargement Postgres (intégration) et intégrité du DAG Airflow.

### Intégration continue

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) lance quatre jobs à chaque push et pull request :

| Job            | Contenu                                                                                                     |
| -------------- | ----------------------------------------------------------------------------------------------------------- |
| Lint + pytest  | Ruff, tests unitaires pandas et parité PySpark (Java 17)                                                    |
| Pipeline + dbt | Service Postgres, pipeline complet sur l'échantillon, tests d'intégration, `dbt build`, `dbt docs generate` |
| Airflow DAG    | Installation d'Airflow avec son fichier de contraintes, import du DAG et vérification du graphe de tâches   |
| Docker         | Validation de `docker-compose.yml` et construction de l'image Airflow                                       |

La CI utilise [`data/sample/online_retail_sample.csv`](data/sample/online_retail_sample.csv), un extrait **synthétique** de 3 190 lignes ayant les mêmes colonnes et les mêmes anomalies que les vraies données (annulations, doublons, clients manquants, prix nuls, commandes en gros). Il est généré par [`scripts/generate_sample_data.py`](scripts/generate_sample_data.py) ; le jeu de données réel n'est pas redistribué dans le dépôt.

### Pourquoi PySpark ?

Sur 1 million de lignes, pandas suffit. La version Spark montre comment la même étape passe à l'échelle lorsque les données ne tiennent plus en mémoire sur une seule machine : Spark découpe les données en partitions traitées en parallèle, en local (`local[*]`) ou sur un cluster sans changer le code (`SPARK_MASTER=spark://...`). Le module [`spark_clean.py`](src/customer_intelligence/spark_clean.py) commente les différences avec pandas : absence d'ordre des lignes, évaluation paresseuse, percentiles exacts ou approchés, agrégats par fenêtre au lieu d'une jointure.

## Technologies

| Domaine                           | Outils                                                  |
| --------------------------------- | ------------------------------------------------------- |
| Préparation et analyse            | Python, Pandas, NumPy                                   |
| Machine learning                  | scikit-learn, XGBoost, imbalanced-learn                 |
| CLV                               | Lifetimes : BG/NBD et Gamma-Gamma                       |
| Statistiques                      | SciPy, Statsmodels                                      |
| Orchestration                     | Apache Airflow 3 (LocalExecutor)                        |
| Big data                          | PySpark 4 (nettoyage distribuable)                      |
| Entrepôt et transformations       | PostgreSQL 16, dbt (schéma en étoile, tests de qualité) |
| Conteneurs                        | Docker, Docker Compose                                  |
| Qualité et CI                     | pytest, Ruff, tests dbt, GitHub Actions                 |
| Stockage et requêtes (historique) | MySQL                                                   |
| Visualisation                     | Power BI, Matplotlib, Seaborn                           |
| Environnement                     | Jupyter Notebook, Git, GitHub                           |

## Méthodologie et résultats

### 1. Préparation des données

**Notebook :** [`01_data_cleaning.ipynb`](notebooks/01_data_cleaning.ipynb)

Les deux feuilles du fichier `online_retail_II.xlsx` sont réunies, puis les noms de colonnes sont harmonisés. Le nettoyage traite les doublons, les valeurs manquantes, les commandes annulées et les quantités ou prix non positifs. Des variables temporelles et un montant de ligne (`quantity × price`) sont calculés.

**Sortie :** 779 425 lignes, 19 colonnes, 5 878 clients et 4 631 produits distincts. Le chiffre d'affaires historique calculé sur les lignes retenues est de **17 374 804,27 £**. Les mêmes règles sont reprises dans le pipeline (pandas et PySpark), qui retrouve exactement ces chiffres.

### 2. Segmentation RFM

**Notebook :** [`02_rfm_analysis.ipynb`](notebooks/02_rfm_analysis.ipynb)

La segmentation s'appuie sur la **récence** du dernier achat, la **fréquence** des commandes et le **montant** des achats. Des scores RFM répartissent les 5 878 clients en **11 segments**.

| Segment             | Clients | Part des clients |
| ------------------- | ------: | ---------------: |
| Champions           |   1 821 |          30,98 % |
| At Risk             |     687 |          11,69 % |
| Need Attention      |     677 |          11,52 % |
| Hibernating         |     571 |           9,71 % |
| Other               |     517 |           8,80 % |
| Loyal Customers     |     488 |           8,30 % |
| Potential Loyalists |     483 |           8,22 % |
| New Customers       |     336 |           5,72 % |
| Lost                |     161 |           2,74 % |
| Promising           |     110 |           1,87 % |
| About to Sleep      |      27 |           0,46 % |

Les **Champions** génèrent **13 186 331,03 £**, soit **75,89 %** du chiffre d'affaires historique. Le segment **At Risk** regroupe 687 clients ayant précédemment généré **787 723,78 £** : ce montant est historique et ne représente pas une perte future certaine.

### 3. Prédiction du churn

**Notebook :** [`03_churn_prediction.ipynb`](notebooks/03_churn_prediction.ipynb)

**Définition opérationnelle :** un client est étiqueté « churn » lorsqu'aucun achat n'est enregistré pendant les 90 derniers jours du jeu de données.

- Fin des données : **9 décembre 2011**.
- Fin de la période d'observation des variables : **10 septembre 2011**.
- Fenêtre utilisée pour l'étiquette : **90 jours**.
- Transactions antérieures à la date de coupure utilisées pour construire les variables : **620 572**.
- Clients présents dans le jeu de modélisation : **5 281**, avec **25 variables**.
- Répartition entraînement/test : **4 224 / 1 057 clients**, triés selon la date de leur premier achat.
- Standardisation ajustée sur l'entraînement et SMOTE appliqué uniquement à l'entraînement.

**Deux taux distincts :** le taux calculé sur l'ensemble des **5 878 clients** est de **50,85 %** ; celui du sous-ensemble de **5 281 clients** utilisé pour la modélisation est de **56,60 %**.

#### Comparaison des modèles sur le jeu de test

| Modèle                |    ROC-AUC | F1 au seuil de 0,5 |
| --------------------- | ---------: | -----------------: |
| Régression logistique | **0,7294** |             0,6226 |
| Random Forest         |     0,7095 |         **0,7428** |
| Gradient Boosting     |     0,7073 |             0,6984 |
| XGBoost               |     0,7034 |             0,7134 |

La régression logistique obtient une ROC-AUC de 0,7294. L'optimisation du seuil de classification à 0,10 conduit à un F1-score de 0,7413.

Le seuil ayant été sélectionné sur le jeu de test, ce F1-score constitue un résultat exploratoire. Une validation indépendante serait nécessaire pour confirmer cette performance.

La séparation des données repose sur la date du premier achat des clients. Elle ne constitue pas une validation temporelle glissante. Une évaluation sur une période ultérieure permettrait de mieux mesurer la capacité du modèle à généraliser dans le temps.

### 4. Prévision de la valeur vie client (CLV)

**Notebook :** [`04_clv_analysis.ipynb`](notebooks/04_clv_analysis.ipynb)

Les modèles **BG/NBD** et **Gamma-Gamma** sont utilisés pour estimer la fréquence future des achats et leur valeur monétaire.

| Indicateur                                                   |       Résultat |
| ------------------------------------------------------------ | -------------: |
| Clients avec prévision                                       |          3 626 |
| Horizon de prévision                                         |        12 mois |
| CLV totale prédite                                           | 6 485 330,27 £ |
| Corrélation entre achats prédits et observés dans le holdout |          0,783 |
| Erreur absolue moyenne rapportée sur les achats              |          1,325 |

La corrélation est calculée entre le **nombre d'achats prédit sur 12 mois** et le **nombre d'achats observé sur une période de 90 jours**. Ces horizons différents limitent l'interprétation de cette mesure comme validation directe d'une prévision à 12 mois. La CLV totale reste une estimation, et non un revenu effectivement constaté.

### 5. Simulation d'une campagne marketing

**Notebook :** [`05_ab_testing_simulation.ipynb`](notebooks/05_ab_testing_simulation.ipynb)

Une campagne hypothétique de réengagement est simulée sur **1 446 clients** issus des segments At Risk, About to Sleep, Hibernating et Lost. La répartition aléatoire est stratifiée selon le montant historique dépensé.

| Indicateur                   | Résultat de simulation |
| ---------------------------- | ---------------------: |
| Groupe témoin                |            718 clients |
| Groupe test                  |            728 clients |
| Conversion simulée du témoin |                 5,71 % |
| Conversion simulée du test   |                 9,20 % |
| Hausse relative simulée      |                 61,2 % |
| Valeur p du test du Chi-deux |                0,01526 |

**Limites :** les conversions sont générées artificiellement à partir d'hypothèses, et non observées lors d'une campagne réelle. Le calcul de puissance du notebook indique qu'il faudrait **14 178 clients par groupe** pour détecter l'effet initialement envisagé de 15 %, contre environ 723 disponibles par groupe. Le scénario simulé utilise donc un effet attendu plus important. Le scénario annonce une réduction de **15 %**, mais le calcul financier applique **10 %** : les projections de ROI ne sont pas présentées ici tant que ces paramètres ne sont pas harmonisés. La significativité obtenue sur des données simulées ne démontre pas l'efficacité d'une campagne réelle.

## Structure du dépôt

```text
Enhance-Customer-Intelligence/
├── .github/workflows/ci.yml    # CI : pytest, dbt, DAG Airflow, image Docker
├── airflow/
│   ├── Dockerfile              # Airflow 3 + Java 17 + environnements pipeline et dbt
│   └── dags/customer_intelligence_pipeline.py
├── data/
│   ├── raw/                    # Excel source et Parquet d'ingestion (non versionnés)
│   ├── processed/              # Parquet nettoyé (non versionné)
│   └── sample/                 # échantillon synthétique pour la CI
├── dbt/
│   ├── models/{staging,intermediate,marts}/
│   ├── seeds/  macros/  tests/
│   ├── dbt_project.yml
│   └── profiles.yml
├── docker/postgres/            # création des bases airflow et warehouse
├── docker-compose.yml
├── scripts/generate_sample_data.py
├── src/customer_intelligence/  # ingest, clean, spark_clean, load, cli
├── tests/                      # pytest
├── notebooks/
│   ├── 01_data_cleaning.ipynb
│   ├── 02_rfm_analysis.ipynb
│   ├── 03_churn_prediction.ipynb
│   ├── 04_clv_analysis.ipynb
│   └── 05_ab_testing_simulation.ipynb
├── sql/
│   ├── 01_create_tables.sql
│   ├── 02_load_data.sql
│   └── 03_kpi_queries.sql
├── models/
├── reports/                    # graphiques des notebooks et captures du DAG Airflow
├── powerbi/
│   ├── Customer Intelligence Warehouse Dashboard.pbix   # rapport sur le schéma en étoile dbt
│   ├── dax_measures.md
│   └── screenshots/
│       └── warehouse/          # captures des 5 pages du rapport entrepôt
├── Makefile
├── pyproject.toml
├── requirements.txt            # dépendances des notebooks
└── README.md
```

## Installation et exécution

### Prérequis

Python 3.10 ou ultérieur et Docker pour le pipeline ; Jupyter Notebook et les dépendances du fichier `requirements.txt` pour les notebooks ; Power BI Desktop pour ouvrir le tableau de bord.

### Récupérer le projet

```bash
git clone https://github.com/BrokerRecord/Enhance-Customer-Intelligence.git
cd Enhance-Customer-Intelligence
```

### Option A : pipeline complet avec Docker (recommandé)

Prérequis : Docker Desktop (Windows/macOS) ou Docker Engine avec le plugin Compose (Linux), environ 4 Go de mémoire disponibles.

Créer le fichier de configuration. Sous Linux/macOS :

```bash
cp .env.example .env
```

Sous Windows (PowerShell) :

```powershell
copy .env.example .env
```

Sous Linux, indiquer aussi votre identifiant utilisateur dans `.env` pour que les fichiers écrits dans `data/` vous appartiennent :

```bash
echo "AIRFLOW_UID=$(id -u)" >> .env
```

> **Ports déjà utilisés :** l'interface Airflow est publiée sur le port `8081` et l'entrepôt sur le port défini par `WAREHOUSE_PORT_ON_HOST` dans `.env` (`5433` dans cette configuration). Si un autre programme utilise déjà l'un de ces ports, par exemple un PostgreSQL installé localement, modifier ces valeurs.

Construire l'image et démarrer les services (environ 5 minutes la première fois) :

```bash
docker compose up -d --build
```

Ouvrir l'interface Airflow sur <http://localhost:8081> (pas d'authentification : configuration réservée au développement local). Activer le DAG `customer_intelligence_pipeline`, puis **Trigger** avec les paramètres :

- `source` : `sample` pour un essai rapide, `local` pour utiliser `data/raw/online_retail_II.xlsx`, `auto` pour utiliser ce fichier s'il existe ou le télécharger depuis l'UCI ;
- `cleaning_engine` : `pandas` ou `spark`.

Le même déclenchement en ligne de commande :

```bash
docker compose exec airflow-scheduler airflow dags trigger customer_intelligence_pipeline --conf '{"source": "sample", "cleaning_engine": "spark"}'
```

Vérifier le chargement :

```bash
docker compose exec postgres psql -U warehouse -d warehouse -c "select * from raw.load_audit order by load_id desc;"
```

L'entrepôt est accessible depuis votre machine (DBeaver, psql, Power BI) sur `localhost:5433`, base `warehouse`, utilisateur `warehouse`, mot de passe `warehouse`. Les tables du schéma en étoile se trouvent dans le schéma `marts`.

Arrêter les services en conservant les données :

```bash
docker compose down
```

Tout supprimer, y compris les bases :

```bash
docker compose down -v
```

### Option B : pipeline en local, sans Airflow

Démarrer uniquement Postgres :

```bash
docker compose up -d postgres
```

Installer le paquet avec PySpark, dbt et les outils de test (Java 17 ou plus est nécessaire pour PySpark) :

```bash
pip install -e ".[dev,spark,dbt]"
```

Le pipeline et dbt se connectent par défaut au port `5432`. Si l'entrepôt est publié sur un autre port (`5433` ici), définir la variable `WAREHOUSE_PORT` avant de lancer les commandes. Sous Linux/macOS :

```bash
export WAREHOUSE_PORT=5433
```

Sous Windows (PowerShell) :

```powershell
$env:WAREHOUSE_PORT = "5433"
```

Exécuter l'ingestion, le nettoyage et le chargement :

```bash
python -m customer_intelligence all --source sample --engine spark
```

Construire et tester les modèles dbt :

```bash
cd dbt && dbt build --profiles-dir .
```

Lancer les tests Python :

```bash
pytest
```

Le [`Makefile`](Makefile) regroupe ces commandes (`make help`, sous Linux/macOS).

### Option C : notebooks d'analyse

#### 1. Créer l'environnement

```bash
python -m venv .venv
```

Activation sous Windows (PowerShell) :

```powershell
.\.venv\Scripts\Activate.ps1
```

Activation sous Linux/macOS :

```bash
source .venv/bin/activate
```

Installer les dépendances :

```bash
pip install -r requirements.txt
```

#### 2. Préparer les données

Télécharger [Online Retail II sur UCI](https://archive.ics.uci.edu/dataset/502/online+retail+ii) et placer le fichier Excel sous le nom **`data/raw/online_retail_II.xlsx`**. Le notebook de nettoyage lit les feuilles `Year 2009-2010` et `Year 2010-2011`.

#### 3. Exécuter les analyses

Depuis le dossier du projet, lancer Jupyter :

```bash
jupyter notebook
```

Ouvrir le dossier `notebooks/` et exécuter les notebooks **01 à 05 dans cet ordre**, avec le répertoire de travail attendu par leurs chemins relatifs (`../data/...`).

#### 4. Base SQL et Power BI

Les scripts SQL historiques sont documentés dans [`sql/`](sql/) : création des tables, chargement des données et requêtes KPI. Le schéma en étoile dbt (option A ou B) les remplace pour la partie transactionnelle et peut servir de source PostgreSQL au tableau de bord. Pour les scripts historiques, configurer la base MySQL et les chemins locaux d'importation en fonction de votre installation. Pour le tableau de bord, lancer d'abord le pipeline (option A ou B), puis ouvrir `powerbi/Customer Intelligence Warehouse Dashboard.pbix` dans Power BI Desktop et cliquer sur **Actualiser** (source PostgreSQL `localhost:5433`, base `warehouse`, utilisateur et mot de passe `warehouse`).

## Limites et pistes d'amélioration

- **Historique :** les données datent de 2009–2011 ; les comportements actuels peuvent différer.
- **Churn :** valider le seuil sur un ensemble distinct du test et reproduire l'évaluation sur plusieurs périodes.
- **CLV :** comparer les achats prédits et observés sur des horizons identiques et mesurer les erreurs de valeur monétaire.
- **Simulation marketing :** harmoniser le taux de remise et le calcul du ROI ; seule une expérimentation réelle permettrait de mesurer un effet causal en conditions opérationnelles.
- **Industrialisation :** la préparation des données est orchestrée (Airflow), testée (pytest, dbt) et conteneurisée, mais elle tourne en local : pas de déploiement cloud, pas d'authentification sur l'interface Airflow et pas d'actualisation en temps réel. Les modèles de churn et de CLV restent dans les notebooks ; une prochaine étape consiste à intégrer le score de churn au DAG.
- **RFM en SQL :** `int_customer_rfm` utilise `ntile(4)` au lieu de `pandas.qcut`. Les deux découpent en quartiles, mais la gestion des ex aequo diffère ; les effectifs par segment s'écartent donc légèrement de ceux du notebook 02 (moins de 1 %).

## Sources

- [Online Retail II — UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/502/online+retail+ii)
- [Documentation scikit-learn](https://scikit-learn.org/stable/)
- [Documentation MySQL](https://dev.mysql.com/doc/)
- [Documentation Power BI](https://learn.microsoft.com/fr-fr/power-bi/)
- [Documentation Lifetimes](https://lifetimes.readthedocs.io/)
- [Documentation Apache Airflow](https://airflow.apache.org/docs/)
- [Documentation dbt](https://docs.getdbt.com/)
- [Documentation PySpark](https://spark.apache.org/docs/latest/api/python/)

## Auteure

**Awa Mbaye** — Ingénieure en Cognitique, Data Analytics et Intelligence Artificielle  
[Profil GitHub](https://github.com/BrokerRecord) · [Dépôt du projet](https://github.com/BrokerRecord/Enhance-Customer-Intelligence)

## Licence

Consulter le fichier [`LICENSE`](LICENSE) si celui-ci est présent dans le dépôt.
