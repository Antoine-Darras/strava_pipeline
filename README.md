🏃‍➡️ Strava-Pipeline

Pipeline ELT pour l’analyse des activités Strava et stockage PostgreSQL

🎯 Objectif du projet

Ce projet vise à :

- Extraire automatiquement les activités Strava d’un utilisateur via l’API.
- Transformer et nettoyer les données pour les rendre prêtes à l’analyse.
- Charger les données dans une base PostgreSQL (raw + staging) pour un usage ultérieur dans Power BI, dashboards ou analyses Python.
- Fournir une base solide pour des projets Data Engineering et Data Analytics sur le sport.

📂 Structure du projet
```
strava_pipeline/
├─ .venv/                # Environnement virtuel (gitignored)
├─ notebooks/            # Explorations et analyses (gitignored)
├─ pbi/                  # Fichier Power BI (.pbix)
├─ src/
│  ├─ extract_strava.py  # Extraction depuis l’API Strava et stockage raw
│  └─ transform_staging.py # Transformation et nettoyage vers staging.activities
├─ .env                  # Contient les credentials (Strava et PostgreSQL) - gitignored
├─ README.md
```

⚙️ Prérequis

- Python 3.10+
- PostgreSQL installé et accessible
- Bibliothèques Python (installées via UV ou pip) :
    - pandas
    - numpy
    - sqlalchemy
    - requests
    - python-dotenv
- Credentials Strava et PostgreSQL dans un fichier .env (gitignored)

Exemple de .env :
```
STRAVA_CLIENT_ID=xxx
STRAVA_CLIENT_SECRET=xxx
STRAVA_REFRESH_TOKEN=xxx

DB_HOST=localhost
DB_NAME=strava
DB_USER=postgres
DB_PASSWORD=xxx
DB_PORT=5432
```

🔄 Pipeline ELT
    1️⃣ Extraction (extract_strava.py)
        - Connexion à l’API Strava via OAuth.
        - Récupération des activités (pagination 200 activités / page).
        - Sauvegarde dans raw.activities PostgreSQL.
        - Gestion des duplications : ON CONFLICT (id) DO NOTHING.

    2️⃣ Transformation (transform_staging.py)

        - Lecture depuis raw.activities.
        - Nettoyage et enrichissement des données :
        - Déduplication
        - Colonnes dérivées : basic_type, year, month, quarter, weekday, start_hour, distance_km, moving_time_min, moving_time_hms, pace_mmss, start_lat, start_lng
        - Conversion en types numériques
        - Sauvegarde dans staging.activities prête pour l’analyse.


🟠 Page 1 – Analyse Strava : Vue Globale Multi-Sports
Cette première page offre une vision d’ensemble des activités sportives enregistrées sur Strava entre 2023 et 2025. Elle présente la répartition des activités par type de sport (course, vélo, PPG, etc.), leur évolution mensuelle, ainsi que des indicateurs globaux tels que le temps total d’activité, la distance parcourue, la fréquence cardiaque moyenne et le dénivelé positif. Des graphiques complémentaires permettent d’explorer les habitudes d’entraînement selon les jours de la semaine et les distances moyennes associées.

![Page 1 – Vue globale](docs/Page_1.jpg)

🟠 Page 2 – Analyse Strava : Focus Course à Pied
Cette page se concentre exclusivement sur les activités de course à pied enregistrées sur Strava. Elle met en lumière les données clés telles que le nombre total de sessions, la distance parcourue, le temps d’effort, l’allure moyenne, la fréquence cardiaque et le dénivelé cumulé. À travers plusieurs visualisations, elle permet de suivre l’évolution mensuelle des kilomètres, d’observer les tendances cardiaques dans les zones d’allure rapide, et d’explorer la répartition des courses selon les distances et les vitesses. L’objectif est de fournir une vue synthétique et structurée de la pratique de la course à pied sur la période analysée.

![Page 2 - Focus Course à pied](docs/Page_2.jpg)