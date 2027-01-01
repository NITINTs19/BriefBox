"""Saves projects. PostgreSQL when DATABASE_URL is set, a local SQLite file otherwise."""
import json
import os
import sqlite3
import tempfile
from contextlib import contextmanager

TABLES = [
    """CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY, freelancer_key TEXT UNIQUE NOT NULL, client_key TEXT UNIQUE NOT NULL,
    revision INTEGER NOT NULL, data TEXT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""",
    "CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, role TEXT NOT NULL, password TEXT NOT NULL, space TEXT NOT NULL, data TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, user_id TEXT NOT NULL, expires BIGINT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS members (project_id TEXT NOT NULL, role TEXT NOT NULL, user_id TEXT NOT NULL, PRIMARY KEY (project_id, role))",
    "CREATE INDEX IF NOT EXISTS members_user ON members (user_id)",
    "CREATE TABLE IF NOT EXISTS listings (project_id TEXT PRIMARY KEY, space TEXT NOT NULL, is_open INTEGER NOT NULL, listed_at BIGINT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS proposals (id TEXT PRIMARY KEY, project_id TEXT NOT NULL, user_id TEXT NOT NULL, status TEXT NOT NULL, data TEXT NOT NULL, UNIQUE (project_id, user_id))",
    "CREATE TABLE IF NOT EXISTS messages (project_id TEXT NOT NULL, seq BIGINT NOT NULL, data TEXT NOT NULL, PRIMARY KEY (project_id, seq))",
]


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
        with _cursor() as (cursor, q):
            if q == "%s":
                cursor.execute(";\n".join(TABLES))  # one trip to the online database
            else:
                cursor.executescript(";\n".join(TABLES))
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
        for table in ("messages", "proposals", "listings", "members"):
            cursor.execute(f"DELETE FROM {table} WHERE project_id = {q}", (project_id,))
        cursor.execute(f"DELETE FROM projects WHERE id = {q}", (project_id,))


# ---- platform: small helpers used by accounts.py and market.py --------------------------------

def rows(sql: str, *values) -> list:
    """Reads. Write ? for each value, whichever database is used."""
    _prepare()
    with _cursor() as (cursor, q):
        cursor.execute(sql.replace("?", q), values)
        return cursor.fetchall()


def run(*steps) -> bool:
    """Writes one or more (sql, values) steps together. If the first step changes nothing, the rest are skipped."""
    _prepare()
    with _cursor() as (cursor, q):
        for number, (sql, values) in enumerate(steps):
            cursor.execute(sql.replace("?", q), values)
            if number == 0 and cursor.rowcount == 0:
                return False
    return True


def find_for_user(project_id: str, user_id: str):
    """Like find(), for a signed-in member of the project."""
    found = rows("SELECT p.data, m.role, p.revision FROM projects p JOIN members m ON m.project_id = p.id WHERE p.id = ? AND m.user_id = ?", project_id, user_id)
    return (json.loads(found[0][0]), found[0][1], found[0][2]) if found else None


def get(project_id: str):
    found = rows("SELECT data, revision FROM projects WHERE id = ?", project_id)
    return (json.loads(found[0][0]), found[0][1]) if found else None
