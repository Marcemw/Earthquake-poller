import sqlite3
from typing import List, Dict, Any

DB_NAME = "earthquakes.db"


def get_connection() -> sqlite3.Connection:
    """Creates and returns a connection to the SQLite database."""
    conn = sqlite3.connect(DB_NAME)
    # Return rows as dictionary-like objects for easier access by column name
    conn.row_factory = sqlite3.Row
    return conn

def init_db() -> None:
    """Initializes the database schema if it doesn't already exist."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS earthquakes (
                id TEXT PRIMARY KEY,
                place TEXT,
                magnitude REAL,
                time INTEGER,
                url TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()


def save_earthquakes(earthquakes: List[Dict[str, Any]]) -> int:
    """
    Saves a list of parsed earthquake events into SQLite idempotently.
    Returns the count of processed records.
    """
    if not earthquakes:
        return 0

    query = """
        INSERT INTO earthquakes (id, place, magnitude, time, url)
        VALUES (:id, :place, :magnitude, :time, :url)
        ON CONFLICT(id) DO UPDATE SET
            place = excluded.place,
            magnitude = excluded.magnitude,
            time = excluded.time,
            url = excluded.url,
            updated_at = CURRENT_TIMESTAMP
    """

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.executemany(query, earthquakes)
        conn.commit()
        return cursor.rowcount


def get_top_earthquakes(limit: int = 10) -> List[Dict[str, Any]]:
    """Retrieves the largest earthquakes ordered by magnitude."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, place, magnitude, time, url, updated_at
            FROM earthquakes
            WHERE magnitude IS NOT NULL
            ORDER BY magnitude DESC
            LIMIT ?
        """, (limit,))
        rows = cursor.fetchall()
        return [dict(row) for row in rows]