import os
import pandas as pd
import snowflake.connector
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Read cleaned CSV
df = pd.read_csv("data/clean_sensor_readings.csv")

try:
    # Connect to Snowflake
    conn = snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        password=os.getenv("SNOWFLAKE_PASSWORD"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
        database=os.getenv("SNOWFLAKE_DATABASE"),
        schema=os.getenv("SNOWFLAKE_SCHEMA"),
        role=os.getenv("SNOWFLAKE_ROLE")
    )

    cursor = conn.cursor()

    # SQL Insert Query
    insert_query = """
    INSERT INTO SENSOR_READINGS
    (
        SENSOR_ID,
        CITY,
        ZONE_TYPE,
        PM25,
        PM10,
        CO2_PPM,
        TEMPERATURE_C,
        HUMIDITY_PCT,
        WIND_SPEED_KMH,
        AQI_VALUE,
        SEVERITY,
        RECORDED_AT
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """

    # Prepare all rows
    data = [
        (
            row.sensor_id,
            row.city,
            row.zone_type,
            row.pm25,
            row.pm10,
            row.co2_ppm,
            row.temperature_c,
            row.humidity_pct,
            row.wind_speed_kmh,
            row.aqi_value,
            row.severity,
            row.recorded_at
        )
        for row in df.itertuples(index=False)
    ]

    print(f"Loading {len(data)} rows into Snowflake...")

    # Insert all rows in one batch
    cursor.executemany(insert_query, data)

    conn.commit()

    print("=" * 50)
    print(f"✅ {len(data)} rows inserted successfully!")
    print("=" * 50)

except Exception as e:
    print("=" * 50)
    print("❌ Error")
    print("=" * 50)
    print(e)

finally:
    try:
        cursor.close()
        conn.close()
    except:
        pass