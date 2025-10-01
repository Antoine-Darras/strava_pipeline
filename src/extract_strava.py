import requests
from dotenv import load_dotenv
import os
import pandas as pd
from sqlalchemy import create_engine
import json
import time
from datetime import datetime


load_dotenv()

client_id = os.getenv("STRAVA_CLIENT_ID")
client_secret = os.getenv("STRAVA_CLIENT_SECRET")
redirect_uri = "http://localhost"

# Récupérer le token une fois le code obtenu

print(
    f"https://www.strava.com/oauth/authorize?client_id={client_id}&response_type=code&redirect_uri=http://localhost&approval_prompt=force&scope=activity:read_all"
)

code = input("Entrez le code obtenu après autorisation : ")

response = requests.post(
    "https://www.strava.com/api/v3/oauth/token",
    data={
        "client_id": client_id,
        "client_secret": client_secret,
        "code": code,
        "grant_type": "authorization_code",
    },
)

tokens = response.json()
print("\n✅ Access Token :", tokens["access_token"])
print("🔁 Refresh Token :", tokens["refresh_token"])
print("📅 Expiration :", tokens["expires_at"])

######

STRAVA_REFRESH_TOKEN = tokens["refresh_token"]
access_token = tokens["access_token"]
# --- Connexion à PostgreSQL ---

DB_HOST = os.getenv("DB_HOST")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASS = os.getenv("DB_PASSWORD")
DB_PORT = os.getenv("DB_PORT")

engine = create_engine(
    f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

# --- Récupération des activités Strava ---

print("📄 Récupération des activités Strava")

headers = {"Authorization": f"Bearer {access_token}"}
all_activities = []
page = 1

while True:
    response = requests.get(
        "https://www.strava.com/api/v3/athlete/activities",
        headers=headers,
        params={"per_page": 200, "page": page},
    )
    data = response.json()

    if not data:
        break

    all_activities.extend(data)
    print(f" - Page {page} récupérée avec {len(data)} activités")
    page += 1
    time.sleep(1)  # Pour éviter de dépasser les limites de l'API

df = pd.json_normalize(all_activities)
# print(df.columns.tolist())
print(f"✅ {len(df)} activités récupérées au total")


# --- Sauvegarde dans PostgreSQL ---
from sqlalchemy import text

with engine.begin() as conn:
    conn.execute(
        text(
            """
        CREATE TABLE IF NOT EXISTS raw.activities (
            id BIGINT PRIMARY KEY,
            name VARCHAR,
            sport_type VARCHAR,
            start_date TIMESTAMP WITH TIME ZONE,
            distance DOUBLE PRECISION,
            moving_time INTEGER,
            elapsed_time INTEGER,
            total_elevation_gain DOUBLE PRECISION,
            average_speed DOUBLE PRECISION,
            average_heartrate DOUBLE PRECISION,
            max_heartrate DOUBLE PRECISION,
            start_latlng VARCHAR
        )
    """
        )
    )


headers = {"Authorization": f"Bearer {access_token}"}


with engine.begin() as conn:
    for _, row in df.iterrows():
        conn.execute(
            text(
                """
            INSERT INTO raw.activities (
                id, name, sport_type, start_date, distance, moving_time,
                elapsed_time, total_elevation_gain, average_speed,
                average_heartrate, max_heartrate, start_latlng
            )
            VALUES (
                :id, :name, :sport_type, :start_date, :distance, :moving_time,
                :elapsed_time, :total_elevation_gain, :average_speed,
                :average_heartrate, :max_heartrate, :start_latlng
            )
            ON CONFLICT (id) DO NOTHING
        """
            ),
            row.to_dict(),
        )
    print("✅ Activités sauvegardées dans PostgreSQL")
