
import os
import mysql.connector


def connect_database():

    try:

        connection = mysql.connector.connect(
            host="localhost",
            user=os.getenv("PARKING_DB_USER", "root"),
            password=os.getenv("PARKING_DB_PASSWORD", "Bhandu_1$"),
            database="parking_management"
        )

        if connection.is_connected():
            print("Database connected successfully!")
            return connection

    except mysql.connector.Error as error:
        print("Database connection failed:", error)

    return None
