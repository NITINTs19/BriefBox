"""Saves projects. PostgreSQL when DATABASE_URL is set, a local SQLite file otherwise."""
import json
import os
import sqlite3
import tempfile
from contextlib import contextmanager

SCHEMA = """CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY, freelancer_key TEXT UNIQUE NOT NULL, client_key TEXT UNIQUE NOT NULL,
    revision INTEGER NOT NULL, data TEXT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"""


def database_url() -> str:
    return os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL") or ""


def is_permanent() -> bool:
    return bool(database_url()) or not os.environ.get("VERCEL")


@contextmanager
def _cursor():
    if database_url():
        import psycopg
        with psycopg.connect(database_url(), connect_timeout=8, prepare_threshold=None) as connection:
            with connection.cursor() as cursor:
                yield cursor, "%s"
    else:
        path = os.environ.get("BRIEFBOX_DB") or os.path.join(tempfile.gettempdir(), "briefbox.db")
        connection = sqlite3.connect(path, timeout=8)
        try:
            yield connection.cursor(), "?"
            connection.commit()
        finally:
            connection.close()


_ready = False


def _prepare():
    global _ready
    if not _ready:
        with _cursor() as (cursor, _):
            cursor.execute(SCHEMA)
        _ready = True


def add(project: dict):
    _prepare()
    with _cursor() as (cursor, q):
        cursor.execute(f"INSERT INTO projects (id, freelancer_key, client_key, revision, data) VALUES ({q},{q},{q},{q},{q})",
                       (project["id"], project["keys"]["freelancer"], project["keys"]["client"], 1, json.dumps(project)))


def find(key: str):
    """Returns (project, role, revision), or None if no project has this key."""
    _prepare()
    with _cursor() as (cursor, q):
        cursor.execute(f"SELECT data, freelancer_key, revision FROM projects WHERE freelancer_key = {q} OR client_key = {q}", (key, key))
        row = cursor.fetchone()
    if not row:
        return None
    return json.loads(row[0]), "freelancer" if row[1] == key else "client", row[2]


def save(project: dict, revision: int) -> bool:
    """Saves only if nobody else saved in between, so two people never overwrite each other."""
    with _cursor() as (cursor, q):
        cursor.execute(f"UPDATE projects SET data = {q}, client_key = {q}, revision = revision + 1 WHERE id = {q} AND revision = {q}",
                       (json.dumps(project), project["keys"]["client"], project["id"], revision))
        return cursor.rowcount == 1


def remove(project_id: str):
    with _cursor() as (cursor, q):
        cursor.execute(f"DELETE FROM projects WHERE id = {q}", (project_id,))
