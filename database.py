import os
from contextlib import contextmanager

import psycopg2
from psycopg2.extras import RealDictCursor

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", 5432),
    "dbname": os.getenv("DB_NAME", "restaurant_ordering"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres"), # <- password
}

class Database:
    def __init__(self, config=DB_CONFIG):
        self.config = config
        self.connection = None

    def connect(self):
        self.connection = psycopg2.connect(**self.config)

    def close(self):
        if self.connection is not None:
            self.connection.close()
            self.connection = None

    @contextmanager
    def transaction(self):
        cur = self.connection.cursor(cursor_factory=RealDictCursor)
        try:
            yield cur
            self.connection.commit()
        except Exception as e:
            self.connection.rollback()
            raise
        finally:
            cur.close()

    def fetch_all(self, sql, params=None):
        with self.transaction() as cur:
            cur.execute(sql, params)
            return cur.fetchall()

    def fetch_one(self, sql, params=None):
        with self.transaction() as cur:
            cur.execute(sql, params)
            return cur.fetchone()

    def execute(self, sql, params=None):
        with self.transaction() as cur:
            cur.execute(sql, params)
            return cur.rowcount