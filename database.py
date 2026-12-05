import os
import psycopg2
from psycopg2.extras import RealDictCursor


# ==========================================================
# DATABASE CONFIGURATION
#
# FUNCTIONALITY: POSTGRESQL DATABASE CONFIGURATION
# Defines the connection settings used by OrgSim AI to access organizational data.
# ==========================================================

from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

DB_CONFIG = {
    "host": os.getenv("ORGSIM_DB_HOST", "localhost"),
    "port": int(os.getenv("ORGSIM_DB_PORT", "5432")),
    "database": os.getenv("ORGSIM_DB_NAME", "orgsim"),
    "user": os.getenv("ORGSIM_DB_USER", "postgres"),
    "password": os.getenv("ORGSIM_DB_PASSWORD")
}


# ==========================================================
# CREATE DATABASE CONNECTION
#
# FUNCTIONALITY: DATABASE CONNECTION MANAGEMENT
# Creates a reusable PostgreSQL connection for organizational data retrieval.
# ==========================================================

def get_connection():
    """Create a read-only PostgreSQL connection."""

    config = dict(DB_CONFIG)
    config["password"] = os.getenv("ORGSIM_DB_PASSWORD")

    if not config["password"]:
        raise RuntimeError(
            "Set ORGSIM_DB_PASSWORD in the .env file."
        )

    connection = psycopg2.connect(**config)

    try:
        connection.set_session(
            readonly=True,
            autocommit=True
        )
    except Exception:
        connection.close()
        raise

    return connection


# ==========================================================
# EXECUTE SELECT QUERY
#
# FUNCTIONALITY: MULTI-ROW ORGANIZATIONAL DATA RETRIEVAL
# Executes parameterized SELECT queries and returns database records as Python dictionaries.
# ==========================================================

def fetch_all(query, params=None):
    """
    Runs a SELECT query and returns all rows
    as dictionaries.
    """

    connection = None
    cursor = None

    try:

        connection = get_connection()

        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        cursor.execute(
            query,
            params
        )

        rows = cursor.fetchall()

        # Convert PostgreSQL rows into
        # normal Python dictionaries.
        return [
            dict(row)
            for row in rows
        ]


    except Exception as error:

        print("\n[DATABASE ERROR]")
        print(error)

        return {
            "status": "error",
            "message": str(error)
        }


    finally:

        if cursor is not None:
            cursor.close()

        if connection is not None:
            connection.close()


# ==========================================================
# EXECUTE SINGLE-ROW SELECT QUERY
#
# FUNCTIONALITY: SINGLE-ROW ORGANIZATIONAL DATA RETRIEVAL
# Retrieves one database record when an agent/tool needs a single result.
# ==========================================================

def fetch_one(query, params=None):
    """
    Runs a SELECT query and returns one row
    as a dictionary.
    """

    connection = None
    cursor = None

    try:

        connection = get_connection()

        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        cursor.execute(
            query,
            params
        )

        row = cursor.fetchone()

        if row is None:
            return None

        return dict(row)


    except Exception as error:

        print("\n[DATABASE ERROR]")
        print(error)

        return {
            "status": "error",
            "message": str(error)
        }


    finally:

        if cursor is not None:
            cursor.close()

        if connection is not None:
            connection.close()


# ==========================================================
# CONNECTION TEST
#
# FUNCTIONALITY: DATABASE CONNECTIVITY TEST
# Verifies that OrgSim AI can successfully connect to the configured PostgreSQL database.
# ==========================================================

if __name__ == "__main__":

    result = fetch_one(
        """
        SELECT
            current_database() AS database,
            current_user AS user;
        """
    )

    print("\n" + "=" * 50)
    print("ORGSIM DATABASE TEST")
    print("=" * 50)

    print(result)

