import os
import requests
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# Read API Key
API_KEY = os.getenv("OPENAQ_API_KEY")

if not API_KEY:
    print("❌ API Key not found!")
    exit()

print("✅ API Key Loaded Successfully")

# API URL
url = "https://api.openaq.org/v3/locations"

# Headers
headers = {
    "X-API-Key": API_KEY
}

# Parameters
params = {
    "country_id": "PK",
    "limit": 10
}

try:
    print("📡 Sending request to OpenAQ...")

    response = requests.get(
        url=url,
        headers=headers,
        params=params,
        timeout=20
    )

    print("✅ Request Completed")
    print("Status Code:", response.status_code)

    if response.status_code == 200:

        data = response.json()

        print("\n===== Pakistan Monitoring Stations =====\n")

        if "results" in data and len(data["results"]) > 0:

            for location in data["results"]:

                print("Location ID :", location.get("id"))
                print("Name        :", location.get("name"))
                print("City        :", location.get("locality"))

                coordinates = location.get("coordinates", {})

                print("Latitude    :", coordinates.get("latitude"))
                print("Longitude   :", coordinates.get("longitude"))

                print("-" * 50)

        else:
            print("⚠ No locations found.")
            print(data)

    else:
        print("❌ API Error")
        print(response.text)

except Exception as e:
    print("❌ Exception Occurred")
    print(e)