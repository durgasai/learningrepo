import hashlib
import hmac
import os
import re
import sqlite3
import secrets
from pathlib import Path


DATABASE_PATH = Path(os.getenv("NEWS_AGENT_DATABASE_PATH", "data/news_agent.db"))
USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_-]{3,32}$")
PBKDF2_ITERATIONS = 200_000


def _connect() -> sqlite3.Connection:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_accounts_database(database_path: str | Path | None = None) -> None:
    global DATABASE_PATH
    if database_path is not None:
        DATABASE_PATH = Path(database_path)

    with _connect() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                email TEXT NOT NULL,
                password_salt TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def _hash_password(password: str, salt: bytes) -> str:
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    ).hex()


def create_account(username: str, email: str, password: str) -> tuple[bool, str]:
    username = (username or "").strip()
    email = (email or "").strip().lower()

    if not USERNAME_PATTERN.fullmatch(username):
        return False, "Username must be 3-32 characters and use only letters, numbers, underscores, or hyphens."
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return False, "Enter a valid email address."
    if len(password) < 8:
        return False, "Password must be at least 8 characters."

    salt = secrets.token_bytes(16)
    password_hash = _hash_password(password, salt)

    try:
        with _connect() as connection:
            existing_email = connection.execute(
                "SELECT id FROM accounts WHERE email = ? COLLATE NOCASE",
                (email,),
            ).fetchone()
            if existing_email is not None:
                return False, "That username or email is already registered."
            connection.execute(
                """
                INSERT INTO accounts (username, email, password_salt, password_hash)
                VALUES (?, ?, ?, ?)
                """,
                (username, email, salt.hex(), password_hash),
            )
        return True, "Account created successfully."
    except sqlite3.IntegrityError:
        return False, "That username or email is already registered."


def authenticate(username: str, password: str) -> sqlite3.Row | None:
    username = (username or "").strip()
    if not username or not password:
        return None

    with _connect() as connection:
        account = connection.execute(
            "SELECT * FROM accounts WHERE username = ? COLLATE NOCASE",
            (username,),
        ).fetchone()

    if account is None:
        return None

    salt = bytes.fromhex(account["password_salt"])
    expected_hash = _hash_password(password, salt)
    if hmac.compare_digest(expected_hash, account["password_hash"]):
        return account
    return None
