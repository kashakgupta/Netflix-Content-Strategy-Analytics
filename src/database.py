"""Read-only PostgreSQL access. No connection is opened at import time."""
import os
from pathlib import Path

import pandas as pd
from dotenv import dotenv_values
from sqlalchemy import URL, create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.pool import NullPool

ROOT = Path(__file__).resolve().parents[1]
TARGET = "NetflixContentStrategy/localhost:5432/netflix_db/netflix_reader"


def local_password():
    """Only the current Windows account can retrieve its saved credential."""
    if os.name != "nt":
        return None
    import win32cred
    import pywintypes
    try:
        entry = win32cred.CredRead(TARGET, win32cred.CRED_TYPE_GENERIC)
    except pywintypes.error as exc:
        if exc.winerror == 1168:
            return None
        raise RuntimeError("Windows Credential Manager unavailable.") from None
    return entry["CredentialBlob"].decode("utf-16-le")


def get_engine():
    config = {**dotenv_values(ROOT / ".env", interpolate=False), **os.environ}
    host = config.get("DB_HOST", "localhost")
    name = config.get("DB_NAME", "netflix_db")
    user = config.get("DB_USER", "netflix_reader")
    try:
        port = int(config.get("DB_PORT", "5432"))
        if not 1 <= port <= 65535:
            raise ValueError
    except (ValueError, TypeError):
        raise ValueError("Invalid DB_PORT.") from None
    password = config.get("DB_PASSWORD")
    if not host or not name or not user or user == "your_username" or password == "your_password":
        raise ValueError("Check DB_HOST, DB_NAME, DB_USER and DB_PASSWORD. Remove example placeholders.")
    if not password and (host, port, name, user) == ("localhost", 5432, "netflix_db", "netflix_reader"):
        password = local_password()
    if not password:
        raise ValueError("Set DB_PASSWORD privately or configure the local reader credential.")
    options = {"connect_timeout": 5, "options": "-c default_transaction_read_only=on -c statement_timeout=60000"}
    if host not in ("localhost", "127.0.0.1", "::1"):
        options["sslmode"] = "verify-full"
        if config.get("DB_SSLROOTCERT"):
            options["sslrootcert"] = config["DB_SSLROOTCERT"]
    url = URL.create("postgresql+psycopg2", username=user, password=password,
                     host=host, port=port, database=name)
    return create_engine(url, poolclass=NullPool, hide_parameters=True, connect_args=options)


def read_query(engine, sql, params=None):
    """Use trusted SQL with bound parameters for values."""
    try:
        with engine.connect() as connection:
            return pd.read_sql_query(text(sql), connection, params=params or {})
    except SQLAlchemyError:
        raise RuntimeError("PostgreSQL read failed. Check connectivity, login, SQL and view permissions.") from None


def test_connection(engine):
    return read_query(engine, """SELECT current_database() AS database,
        current_user AS login, current_setting('transaction_read_only') AS read_only""").iloc[0].to_dict()


def load_titles(engine):
    return read_query(engine, """SELECT show_id, type, title, director, casts AS "cast",
        country, date_added, release_year, rating, duration, listed_in, description
        FROM netflix_bi.source_titles ORDER BY show_id COLLATE "C" """)
