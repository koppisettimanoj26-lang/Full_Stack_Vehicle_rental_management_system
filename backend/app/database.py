import mysql.connector
from pathlib import Path
from typing import Annotated
from dotenv import load_dotenv
import os
from fastapi import FastAPI, HTTPException,Depends
from mysql.connector import Error,MySQLConnection

env_path = Path(__file__).resolve().parent.parent/'.env'
load_dotenv(env_path)
print(env_path)


def get_db():
    try:
        connection = mysql.connector.connect(
            host = os.getenv("DB_HOST"),
            port = os.getenv("DB_PORT"),
            user = os.getenv("DB_USER"),
            password = os.getenv("DB_PASSWORD"),
            database = os.getenv("DB_NAME")
        )
    except(Error,KeyError,ValueError) as exec:
        raise HTTPException(
            status_code=503,
            detail = "Could not connect to mysql"
        )from exec
    try:
        yield connection
    finally:
        connection.close()
Database = Annotated[MySQLConnection,Depends(get_db)]
print(Database)
