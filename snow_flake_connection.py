# Import required libraries
import os
from dotenv import load_dotenv
import snowflake.connector

# Load variables from .env file
load_dotenv()

try:
    # Create connection
    conn = snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        password=os.getenv("SNOWFLAKE_PASSWORD"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
        database=os.getenv("SNOWFLAKE_DATABASE"),
        schema=os.getenv("SNOWFLAKE_SCHEMA"),
        role=os.getenv("SNOWFLAKE_ROLE")
    )

    print("\n====================================")
    print("✅ Connected to Snowflake Successfully!")
    print("====================================\n")

    # Close connection
    conn.close()

except Exception as e:
    print("\n====================================")
    print("❌ Failed to Connect to Snowflake")
    print("====================================\n")
    print(e)