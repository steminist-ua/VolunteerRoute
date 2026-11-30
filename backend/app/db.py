"""Small SQL repository with SQLite development and PostgreSQL deployment."""
from contextlib import contextmanager
import os
import sqlite3

DDL = (
    """CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
    password TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'user',
    status TEXT NOT NULL DEFAULT 'active', profile TEXT NOT NULL DEFAULT 'volunteer')""",
    """CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY, owner TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires BIGINT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS resets (
    token TEXT PRIMARY KEY, owner TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires BIGINT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS items (
    id TEXT PRIMARY KEY, owner TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind TEXT NOT NULL, title TEXT NOT NULL, profile TEXT NOT NULL,
    created TEXT NOT NULL, payload TEXT NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS items_owner_kind_date ON items(owner, kind, created)",
    """CREATE TABLE IF NOT EXISTS audit_logs (
    id TEXT PRIMARY KEY, created TEXT NOT NULL, event TEXT NOT NULL)""",
)

class DB:
    def __init__(self, url=None):
        self.url = url or os.getenv("DATABASE_URL") or "volunteer-route.sqlite3"
        self.postgres = self.url.startswith(("postgresql://","postgres://"))

    @contextmanager
    def connect(self):
        if self.postgres:
            import psycopg
            from psycopg.rows import dict_row
            conn = psycopg.connect(self.url,row_factory=dict_row,connect_timeout=8)
        else:
            conn = sqlite3.connect(self.url, timeout=8)
            conn.row_factory = sqlite3.Row
            conn.create_function("lower",1,lambda value:value.lower() if value is not None else None,deterministic=True)
            conn.execute("PRAGMA foreign_keys=ON")
        try:
            with conn:
                yield lambda sql, params=():conn.execute(sql.replace("?", "%s") if self.postgres else sql,params)
        finally:
            conn.close()

    def migrate(self):
        with self.connect() as query:
            if self.postgres:
                query("SELECT pg_advisory_xact_lock(1044861)")
                query("CREATE EXTENSION IF NOT EXISTS postgis")
            for statement in DDL:
                query(statement)
            if self.postgres:
                query("ALTER TABLE items ADD COLUMN IF NOT EXISTS route_geometry geometry(MultiLineString,4326)")
                query("CREATE INDEX IF NOT EXISTS items_route_geometry ON items USING GIST(route_geometry)")
