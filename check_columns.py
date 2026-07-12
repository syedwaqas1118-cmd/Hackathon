import pandas as pd

# Read the cleaned CSV file
df = pd.read_csv("data/clean_sensor_readings.csv")

# Print all column names
print("\nCSV Column Names:\n")
for column in df.columns:
    print(column)