
import pyodbc
import os

connection_string = os.getenv("DATABASE_URL")

def get_connection():
    return pyodbc.connect(connection_string)
