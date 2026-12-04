
import os
import psycopg2
from psycopg2.extras import RealDictCursor

class DatabaseConnection:
    def __init__(self, connection):
        self.connection = connection

    def execute(self, query, params=None):
        cursor = self.connection.cursor()
        cursor.execute(query, params or ())
        return cursor

    def commit(self):
        self.connection.commit()

    def rollback(self):
        self.connection.rollback()

    def close(self):
        self.connection.close()

def get_db_connection():
    database_url = os.environ.get("DATABASE_URL")

    if not database_url:
        raise ValueError("DATABASE_URL is not configured.")

    connection = psycopg2.connect(
        database_url,
        cursor_factory=RealDictCursor,
        sslmode="require"
    )

    return DatabaseConnection(connection)

def create_tables():
    conn = get_db_connection()

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id SERIAL PRIMARY KEY,
                name TEXT NOT NULL,
                capacity INTEGER NOT NULL,
                remaining INTEGER NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id SERIAL PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                event_id INTEGER NOT NULL REFERENCES events(id),
                booking_key TEXT NOT NULL UNIQUE,
                seats INTEGER NOT NULL DEFAULT 1,
                UNIQUE(user_id, event_id)
            )
        """)

        conn.execute("""
            INSERT INTO events
            (id, name, capacity, remaining)
            VALUES
            (1, 'Python Workshop', 30, 30),
            (2, 'AI & ML Workshop', 25, 25),
            (3, 'Web Development', 40, 40)
            ON CONFLICT (id) DO NOTHING
        """)

        conn.commit()
        print("PostgreSQL database connected successfully!")

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()