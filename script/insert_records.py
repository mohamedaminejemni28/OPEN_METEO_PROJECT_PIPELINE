import os
from getpass import getpass
from urllib.parse import urlencode

import snowflake.connector
from api_request import fetch_data

WEATHER_DESCRIPTIONS = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Light freezing drizzle",
    57: "Dense freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snowfall",
    73: "Moderate snowfall",
    75: "Heavy snowfall",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}

LOCATIONS = (
    ("Tunis", 36.8065, 10.1815),
    ("Sfax", 34.7406, 10.7603),
    ("Sousse", 35.8254, 10.6360),
    ("Kairouan", 35.6781, 10.0963),
    ("Bizerte", 37.2744, 9.8739),
    ("fredericton", 45.9643, -66.6432),
    ("montreal", 45.5088, -73.5878),
    ("tokyo", 35.6895, 139.6917),
    ("new york", 40.7128, -74.0060),
    ("rio de janeiro", -22.9068, -43.1729),
    ("london", 51.5074, -0.1278),
    ("paris", 48.8566, 2.3522),
    ("rome", 41.9028, 12.4964),
    ("madrid", 40.4168, -3.7038),
    ("berlin", 52.5200, 13.4050),
)

# Function to connect to the Snowflake


def connect_to_db():
    token = os.environ.get("SNOWFLAKE_TOKEN", "").strip()

    if not token:
        token = getpass("Paste your Snowflake access token: ").strip()

    if not token:
        raise ValueError("A Snowflake access token is required.")

    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=token,
        authenticator="snowflake",
        warehouse=os.environ.get("SNOWFLAKE_WAREHOUSE", "WEATHER_WH"),
        database=os.environ.get("SNOWFLAKE_DATABASE", "WEATHER_DB"),
        schema=os.environ.get("SNOWFLAKE_SCHEMA", "RAW"),
    )


# Function to create the table if it doesn't exist
def create_table(conn):
    print("Creating table if it doesn't exist...")
    try:
        # Use a cursor to execute the SQL command to create the schema and table if they don't exist
        with conn.cursor() as cur:
            cur.execute("""
                CREATE SCHEMA IF NOT EXISTS WEATHER_DB.raw""")
            cur.execute("""        
                    
                CREATE TABLE IF NOT EXISTS WEATHER_DB.raw.RAW_WEATHER_DATA (
                    id NUMBER AUTOINCREMENT,
                    city TEXT,
                    temperature FLOAT,
                    weather_description TEXT,
                    wind_speed FLOAT,
                    time TIMESTAMP_NTZ,
                    inserted_at TIMESTAMP_LTZ DEFAULT CURRENT_TIMESTAMP(),
                    utc_offset TEXT
                );
            """)
            # Commit the transaction to save changes to the database
            conn.commit()
            # Print a success message if the table is created successfully
            print("Table created successfully")
    except Exception as e:
        print(f"Error creating table: {e}")
        raise


# Function to insert a record into the database


def insert_record(conn, data, city):
    print(f"Inserting weather data for {city}...")

    try:
        weather = data["current"]
        weather_code = weather["weather_code"]
        utc_offset_hours = data.get("utc_offset_seconds", 0) / 3600

        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO WEATHER_DB.raw.RAW_WEATHER_DATA
                    (city, temperature, weather_description,
                     wind_speed, time, inserted_at, utc_offset)
                SELECT
                    %s, %s, %s, %s,
                    TO_TIMESTAMP_NTZ(%s),
                    CURRENT_TIMESTAMP(),
                    %s
                WHERE NOT EXISTS (
                    SELECT 1
                    FROM WEATHER_DB.raw.RAW_WEATHER_DATA
                    WHERE city = %s
                      AND time = TO_TIMESTAMP_NTZ(%s)
                )
            """,
                (
                    city,
                    weather["temperature_2m"],
                    WEATHER_DESCRIPTIONS.get(weather_code, f"WMO code {weather_code}"),
                    weather["wind_speed_10m"],
                    weather["time"],
                    str(utc_offset_hours),
                    city,
                    weather["time"],
                ),
            )

        conn.commit()
        print(f"Weather data synchronized for {city}")

    except snowflake.connector.errors.Error as e:
        conn.rollback()
        print(f"Error inserting data into Snowflake: {e}")
        raise


# Main function to orchestrate the database connection, table creation, data fetching and record insertion
def main():
    try:
        conn = connect_to_db()  # Connect to the database
        create_table(conn)  # Create the table if it doesn't exist
        for city, latitude, longitude in LOCATIONS:
            query = urlencode(
                {
                    "latitude": latitude,
                    "longitude": longitude,
                    "current": "temperature_2m,weather_code,wind_speed_10m",
                    "timezone": "auto",
                }
            )
            api_url = f"https://api.open-meteo.com/v1/forecast?{query}"
            data = fetch_data(api_url)
            insert_record(conn, data, city)
    except Exception as e:
        print(f"An error occurred during execution: {e}")
        raise
    finally:
        # Ensure that the database connection is closed after all operations are completed, even if an error occurs
        if "conn" in locals():
            conn.close()
            print("Database connection closed.")


if __name__ == "__main__":
    main()
