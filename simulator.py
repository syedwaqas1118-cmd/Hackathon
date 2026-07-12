import csv
import math
import os
import random
import time
from datetime import datetime, timezone

# -------------------------------
# Sensor Configuration
# -------------------------------

SENSORS = [
    {"sensor_id": "PKS_KHI_IND_01", "city": "Karachi", "zone": "Industrial"},
    {"sensor_id": "PKS_KHI_TRF_02", "city": "Karachi", "zone": "Traffic"},
    {"sensor_id": "PKS_LHR_RES_01", "city": "Lahore", "zone": "Residential"},
    {"sensor_id": "PKS_LHR_IND_02", "city": "Lahore", "zone": "Industrial"},
    {"sensor_id": "PKS_ISB_PRK_01", "city": "Islamabad", "zone": "Park"},
    {"sensor_id": "PKS_ISB_TRF_02", "city": "Islamabad", "zone": "Traffic"},
    {"sensor_id": "PKS_PEW_IND_01", "city": "Peshawar", "zone": "Industrial"},
    {"sensor_id": "PKS_PEW_RES_02", "city": "Peshawar", "zone": "Residential"},
    {"sensor_id": "PKS_MUL_TRF_01", "city": "Multan", "zone": "Traffic"},
    {"sensor_id": "PKS_MUL_PRK_02", "city": "Multan", "zone": "Park"},
]

# -------------------------------
# Base Ranges
# -------------------------------

ZONE_DATA = {
    "Industrial": {
        "pm25": (80, 120),
        "co2": (600, 900),
        "temp": (30, 42),
    },
    "Traffic": {
        "pm25": (55, 80),
        "co2": (500, 700),
        "temp": (28, 40),
    },
    "Residential": {
        "pm25": (25, 50),
        "co2": (420, 500),
        "temp": (25, 38),
    },
    "Park": {
        "pm25": (8, 20),
        "co2": (400, 430),
        "temp": (22, 35),
    },
}

# -------------------------------
# AQI Breakpoints
# -------------------------------

AQI_BREAKPOINTS = [
    (0.0, 12.0, 0, 50, "GOOD"),
    (12.1, 35.4, 51, 100, "MODERATE"),
    (35.5, 55.4, 101, 150, "UNHEALTHY FOR SENSITIVE"),
    (55.5, 150.4, 151, 200, "UNHEALTHY"),
    (150.5, 250.4, 201, 300, "VERY UNHEALTHY"),
    (250.5, 500.4, 301, 500, "HAZARDOUS"),
]


# -------------------------------
# AQI Function
# -------------------------------

def calculate_aqi(pm25):
    for c_low, c_high, i_low, i_high, label in AQI_BREAKPOINTS:

        if c_low <= pm25 <= c_high:

            aqi = ((i_high - i_low) / (c_high - c_low)) * (pm25 - c_low) + i_low

            return round(aqi, 2), label

    return 500, "HAZARDOUS"


# -------------------------------
# CSV Setup
# -------------------------------

csv_file = "data/sensor_readings.csv"

os.makedirs("data", exist_ok=True)

if not os.path.exists(csv_file):

    with open(csv_file, "w", newline="") as f:

        writer = csv.writer(f)

        writer.writerow([
            "sensor_id",
            "city",
            "zone_type",
            "pm25",
            "pm10",
            "co2_ppm",
            "temperature_c",
            "humidity_pct",
            "wind_speed_kmh",
            "aqi_value",
            "severity",
            "recorded_at"
        ])


# -------------------------------
# Main Loop
# -------------------------------

print("Simulator Started...\n")

while True:

    hour = datetime.now().hour

    factor = 1 + (0.3 * math.sin((hour - 8) * math.pi / 12))

    for sensor in SENSORS:

        zone = sensor["zone"]

        base = ZONE_DATA[zone]

        pm25 = random.uniform(*base["pm25"]) * factor

        pm25 *= random.uniform(0.85, 1.15)

        if random.random() < 0.15:
            pm25 *= random.uniform(2.5, 4.0)

        pm25 = min(pm25, 500)

        pm10 = random.uniform(pm25, pm25 + 100)

        co2 = random.uniform(*base["co2"])

        co2 *= random.uniform(0.85, 1.15)

        temp = random.uniform(*base["temp"])

        humidity = random.uniform(10, 90)

        wind = random.uniform(0, 60)

        aqi, severity = calculate_aqi(pm25)

        timestamp = datetime.now(timezone.utc).isoformat()

        row = [
            sensor["sensor_id"],
            sensor["city"],
            zone,
            round(pm25, 2),
            round(pm10, 2),
            round(co2, 2),
            round(temp, 2),
            round(humidity, 2),
            round(wind, 2),
            aqi,
            severity,
            timestamp
        ]

        print(row)

        if severity in ["UNHEALTHY", "VERY UNHEALTHY", "HAZARDOUS"]:
            print("⚠ ALERT:", sensor["city"], severity)

        with open(csv_file, "a", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(row)

    print("-" * 100)

    time.sleep(10)