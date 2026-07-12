import pandas as pd

print("Loading CSV...")

df = pd.read_csv("data/sensor_readings.csv")

print("Rows Before Cleaning :", len(df))

# ---------------------------------
# Remove Duplicate Rows
# ---------------------------------

df = df.drop_duplicates()

print("Rows After Removing Duplicates :", len(df))

# ---------------------------------
# Remove Invalid PM2.5 Values
# ---------------------------------

df = df[(df["pm25"] >= 0) & (df["pm25"] <= 500)]

# ---------------------------------
# Remove Invalid Temperature
# ---------------------------------

df = df[(df["temperature_c"] >= -20) & (df["temperature_c"] <= 60)]

# ---------------------------------
# Convert Date
# ---------------------------------

df["recorded_at"] = pd.to_datetime(df["recorded_at"])

# ---------------------------------
# Save Clean Data
# ---------------------------------

df.to_csv("data/clean_sensor_readings.csv", index=False)

print("\nCleaning Completed Successfully!")

print("\nFinal Rows :", len(df))

print("\nSaved File : data/clean_sensor_readings.csv")