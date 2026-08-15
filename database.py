"""User store for Angetic AI.

Uses Postgres when DATABASE_URL is set (production/Render via Neon),
otherwise falls back to local SQLite (angetic_users.db) for development.
"""
import os
import sqlite3
from datetime import datetime

from werkzeug.security import check_password_hash, generate_password_hash

DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
USE_PG = bool(DATABASE_URL)

DB_PATH = os.path.join(os.path.dirname(__file__), "angetic_users.db")

# Admin portal credentials (only the site owner)
ADMIN_EMAIL = "pavank9894@gmail.com"
ADMIN_PASSWORD = "Pavan@9848"

STATUS_PENDING = "pending"
STATUS_APPROVED = "approved"
STATUS_REJECTED = "rejected"

if USE_PG:
    import psycopg2
    import psycopg2.extras
    from psycopg2.errors import UniqueViolation

    def _conn():
        return psycopg2.connect(DATABASE_URL, cursor_factory=psycopg2.extras.RealDictCursor)

    def _sql(q):
        return q  # Postgres uses %s

    def _row_to_dict(row):
        return dict(row) if row else None

    DDL = """CREATE TABLE IF NOT EXISTS users(
        id SERIAL PRIMARY KEY,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        status TEXT DEFAULT 'pending',
        created_at TEXT
    )"""

    def _is_duplicate(e):
        return isinstance(e, UniqueViolation)

else:
    def _conn():
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn

    def _sql(q):
        return q.replace("%s", "?")  # SQLite uses ?

    def _row_to_dict(row):
        return dict(row) if row else None

    DDL = """CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        status TEXT DEFAULT 'pending',
        created_at TEXT
    )"""

    def _is_duplicate(e):
        return isinstance(e, sqlite3.IntegrityError)


def init_db():
    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute(DDL)
        conn.commit()
        cur.close()
    finally:
        conn.close()


def create_user(name, email, password):
    """Create a new user (always 'pending' until admin approves)."""
    email = email.strip().lower()
    if email == ADMIN_EMAIL.lower():
        return False, "This email is reserved for the admin."
    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute(
            _sql(
                "INSERT INTO users(name,email,password_hash,status,created_at) VALUES(%s,%s,%s,%s,%s)"
            ),
            (name.strip(), email, generate_password_hash(password),
             STATUS_PENDING, datetime.now().strftime("%Y-%m-%d %H:%M")),
        )
        conn.commit()
        cur.close()
        return True, None
    except Exception as e:  # noqa: BLE001
        conn.rollback()
        if _is_duplicate(e):
            return False, "This email is already registered."
        return False, "Registration failed, please try again."
    finally:
        conn.close()


def get_user_by_email(email):
    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute(_sql("SELECT * FROM users WHERE email=%s"), (email.strip().lower(),))
        row = _row_to_dict(cur.fetchone())
        cur.close()
        return row
    finally:
        conn.close()


def get_user_by_id(uid):
    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute(_sql("SELECT * FROM users WHERE id=%s"), (uid,))
        row = _row_to_dict(cur.fetchone())
        cur.close()
        return row
    finally:
        conn.close()


def verify_credentials(email, password):
    """Returns (is_admin, user_or_None)."""
    if email.strip().lower() == ADMIN_EMAIL.lower():
        if password == ADMIN_PASSWORD:
            return True, None
        return False, None
    user = get_user_by_email(email)
    if user and check_password_hash(user["password_hash"], password):
        return False, user
    return False, None


def list_users(status=None):
    conn = _conn()
    try:
        cur = conn.cursor()
        if status:
            cur.execute(
                _sql(
                    "SELECT id,name,email,status,created_at FROM users WHERE status=%s ORDER BY id DESC"
                ),
                (status,),
            )
        else:
            cur.execute(
                "SELECT id,name,email,status,created_at FROM users ORDER BY id DESC"
            )
        rows = [dict(r) for r in cur.fetchall()]
        cur.close()
        return rows
    finally:
        conn.close()


def set_status(uid, status):
    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute(_sql("UPDATE users SET status=%s WHERE id=%s"), (status, uid))
        conn.commit()
        cur.close()
    finally:
        conn.close()


def pending_count():
    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute(
            _sql("SELECT COUNT(*) AS n FROM users WHERE status=%s"), (STATUS_PENDING,)
        )
        n = cur.fetchone()["n"]
        cur.close()
        return n
    finally:
        conn.close()
