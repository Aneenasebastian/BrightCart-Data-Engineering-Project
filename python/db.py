
import os
import psycopg2
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables from the project folder
project_folder = Path(__file__).resolve().parent.parent
load_dotenv(project_folder / ".env")


# Function to connect to PostgreSQL
def get_connection():

    connection = psycopg2.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        database=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD")
    )

    return connection


# Test database connection
if __name__ == "__main__":

    try:
        connection = get_connection()

        cursor = connection.cursor()

        cursor.execute("""
            SELECT current_database(), current_user;
        """)

        result = cursor.fetchone()

        print("Database connected successfully!")
        print("Database:", result[0])
        print("User:", result[1])

        cursor.close()
        connection.close()

    except Exception as error:
        print("Database connection failed!")
        print("Error:", error)
