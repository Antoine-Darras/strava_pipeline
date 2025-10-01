import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text
from datetime import datetime
from dotenv import load_dotenv
import os

# --- Connexion à PostgreSQL ---
load_dotenv()
DB_HOST = os.getenv("DB_HOST")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASS = os.getenv("DB_PASSWORD")
DB_PORT = os.getenv("DB_PORT")

engine = create_engine(
    f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

# --- Test de la connexion ---
df = pd.read_sql(
    ("SELECT * FROM raw.activities order by start_date DESC LIMIT 5"), engine
)
print(f"Date de la dernière activité : {df['start_date'][0]}")
print("✅ Connexion à la base de données réussie")

# --- Transformation des données ---
print("🔄 Transformation des données")

df_raw = pd.read_sql(("SELECT * FROM raw.activities order by start_date DESC"), engine)

df_clean = df_raw.drop_duplicates(subset=["id"])


def activite_type(row):
    if "Run" in row["sport_type"]:
        return "Run"
    elif "Ride" in row["sport_type"]:
        return "Ride"
    elif "Swim" in row["sport_type"]:
        return "Swim"
    elif row["sport_type"] == "WeightTraining":
        return "PPG"
    else:
        return "Other"


# Data cleaning sur le temps
df_clean["basic_type"] = df_clean.apply(activite_type, axis=1)
df_clean["start_date"] = pd.to_datetime(df_clean["start_date"], utc=True)
df_clean["start_date"] = df_clean["start_date"].dt.tz_convert("Europe/Paris")
df_clean["year"] = df_clean["start_date"].dt.year
df_clean["month"] = df_clean["start_date"].dt.month
df_clean["quarter"] = df_clean["start_date"].dt.quarter
df_clean["weekday"] = df_clean["start_date"].dt.day_name()
df_clean["start_hour"] = df_clean["start_date"].dt.hour


# Transformation des colonnes de distance
df_clean["distance_km"] = round(df_clean["distance"] / 1000, 2)

# Transformation des colonnes de temps
df_clean["moving_time_min"] = round(df_clean["moving_time"] / 60, 2)
df_clean["moving_time_hm"] = pd.to_timedelta(df_clean["moving_time"], unit="s")
df_clean["moving_time_hms"] = pd.to_timedelta(df_clean["moving_time"], unit="s").apply(
    lambda x: f"{x.components.hours}:{x.components.minutes:02d}:{x.components.seconds:02d}"
)


def compute_pace(row):
    if row["distance"] > 0 and row["moving_time"] > 0:
        total_sec = row["moving_time"] / row["distance"] * 1000
        minutes = int(total_sec // 60)
        seconds = int(round(total_sec % 60))
        return f"{minutes}:{seconds:02d}"
    else:
        return None


df_clean["pace_mmss"] = df_clean.apply(compute_pace, axis=1)


# Colonnes lat/lng pour mapping
def parse_latlng(s):
    if s is None or s == "{}" or s == "":
        return [None, None]
    try:
        # enlever les {}
        s_clean = s.strip("{}")
        # séparer sur la virgule et convertir en float
        lat_str, lng_str = s_clean.split(",")
        lat, lng = float(lat_str), float(lng_str)
        return [lat, lng]
    except:
        return [None, None]


df_clean[["start_lat", "start_lng"]] = (
    df_clean["start_latlng"].apply(parse_latlng).apply(pd.Series)
)

colonnes_numeriques = [
    "average_heartrate", 
    "moving_time", 
    "distance", 
    "total_elevation_gain"
]

for col in colonnes_numeriques:
    df_clean[col] = pd.to_numeric(df_clean[col], errors="coerce")

df_clean.drop(columns=["moving_time_hm", "elapsed_time", "start_latlng"], inplace=True)

# print(df_clean.columns.tolist())

# --- CREATION DE staging.activities ---

# with engine.connect() as conn:
# conn.execute(text("DROP TABLE IF EXISTS staging.activities"))

with engine.begin() as conn:
    conn.execute(
        text(
            """
                      CREATE TABLE IF NOT EXISTS staging.activities (
            id BIGINT PRIMARY KEY,
            name VARCHAR,
            sport_type VARCHAR,
            start_date TIMESTAMP WITH TIME ZONE,
            distance DOUBLE PRECISION,
            moving_time INTEGER,
            total_elevation_gain DOUBLE PRECISION,
            average_speed DOUBLE PRECISION,
            average_heartrate DOUBLE PRECISION,
            max_heartrate DOUBLE PRECISION,
            basic_type VARCHAR,
            year INTEGER,
            month INTEGER,
            quarter INTEGER,
            weekday VARCHAR,
            start_hour INTEGER,
            distance_km DOUBLE PRECISION,
            moving_time_min DOUBLE PRECISION,
            moving_time_hms VARCHAR,
            pace_mmss VARCHAR,
            start_lat DOUBLE PRECISION,
            start_lng DOUBLE PRECISION
        )
        """
        )
    )

# --- Sauvegarde via df.to_sql ---
with engine.begin() as conn:
    for _, row in df_clean.iterrows():
        conn.execute(
            text(
                """
                INSERT INTO staging.activities (
                    id, name, sport_type, start_date, distance, moving_time,
                    total_elevation_gain, average_speed,
                    average_heartrate, max_heartrate, basic_type, year, month, quarter,
                     weekday, start_hour, distance_km, moving_time_min, moving_time_hms,
                    pace_mmss, start_lat, start_lng
                )
                VALUES (
                    :id, :name, :sport_type, :start_date, :distance, :moving_time,
                    :total_elevation_gain, :average_speed,
                    :average_heartrate, :max_heartrate, :basic_type, :year, :month, :quarter, :weekday, :start_hour,
                     :distance_km, :moving_time_min, :moving_time_hms,
                    :pace_mmss, :start_lat, :start_lng
                )
                ON CONFLICT (id) DO NOTHING
                """
            ),
            row.to_dict(),
        )
print("✅ Activités sauvegardées dans staging.activities")
