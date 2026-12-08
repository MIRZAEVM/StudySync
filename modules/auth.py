"""Simple SQLite username/password login and per-user state storage for StudySync."""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import sqlite3
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "studysync.db"


def _empty_user_state() -> dict[str, Any]:
    """Return a clean zero-progress state dictionary."""
    return {
        "materials": {},
        "flashcards": [],
        "mastered_concepts": [],
        "quiz_history": [],
        "planner_tasks": [],
    }


def _get_connection() -> sqlite3.Connection:
    """Open SQLite connection and create users and user_states tables if needed."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            salt TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS user_states (
            username TEXT PRIMARY KEY,
            state_json TEXT NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (username) REFERENCES users(username) ON DELETE CASCADE
        )
        """
    )
    conn.commit()
    return conn


def normalize_username(raw_username: str) -> str:
    """Normalize username to lowercase letters, numbers, _, -, or dot."""
    cleaned = re.sub(r"[^a-zA-Z0-9_.-]", "", (raw_username or "").strip().lower())
    return cleaned[:32]


def _hash_password(password: str, salt_hex: str | None = None) -> tuple[str, str]:
    """Hash password with PBKDF2-HMAC-SHA256 and a random per-user salt."""
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return salt.hex(), digest.hex()


def register_user(username: str, password: str) -> tuple[bool, str]:
    """Register a new profile in SQLite with empty zero-progress state."""
    norm_user = normalize_username(username)
    if len(norm_user) < 3:
        return False, "Username must be at least 3 characters (letters, numbers, _, -, .)."
    if len(password or "") < 4:
        return False, "Password must be at least 4 characters."

    salt_hex, hash_hex = _hash_password(password)
    initial_json = json.dumps(_empty_user_state(), ensure_ascii=False)

    try:
        with _get_connection() as conn:
            conn.execute(
                "INSERT INTO users (username, salt, password_hash) VALUES (?, ?, ?)",
                (norm_user, salt_hex, hash_hex),
            )
            conn.execute(
                "INSERT INTO user_states (username, state_json) VALUES (?, ?)",
                (norm_user, initial_json),
            )
            conn.commit()
    except sqlite3.IntegrityError:
        return False, f"Username '{norm_user}' already exists. Please log in."

    return True, f"Profile '{norm_user}' created. You can now log in."


def authenticate_user(username: str, password: str) -> tuple[bool, str]:
    """Authenticate username and password against SQLite users table."""
    norm_user = normalize_username(username)
    if not norm_user or not password:
        return False, "Enter both username and password."

    with _get_connection() as conn:
        row = conn.execute(
            "SELECT username, salt, password_hash FROM users WHERE username = ?",
            (norm_user,),
        ).fetchone()

    if row is None:
        return False, "Invalid username or password."

    _, actual_hash = _hash_password(password, salt_hex=str(row["salt"]))
    if not secrets.compare_digest(actual_hash, str(row["password_hash"])):
        return False, "Invalid username or password."

    return True, str(row["username"])


def load_user_state_from_db(username: str) -> dict[str, Any]:
    """Load saved state only for this specific username."""
    norm_user = normalize_username(username)
    fresh = _empty_user_state()
    if not norm_user:
        return fresh

    with _get_connection() as conn:
        row = conn.execute(
            "SELECT state_json FROM user_states WHERE username = ?",
            (norm_user,),
        ).fetchone()

    if row is None:
        return fresh

    try:
        parsed = json.loads(str(row["state_json"]))
        if isinstance(parsed, dict):
            for key, default_val in fresh.items():
                if isinstance(parsed.get(key), type(default_val)):
                    fresh[key] = parsed[key]
    except Exception:
        pass
    return fresh


def save_user_state_to_db(username: str, state: dict[str, Any]) -> None:
    """Save state into SQLite strictly under this username."""
    norm_user = normalize_username(username)
    if not norm_user or not isinstance(state, dict):
        return

    payload = json.dumps(state, ensure_ascii=False)
    with _get_connection() as conn:
        conn.execute(
            """
            INSERT INTO user_states (username, state_json, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(username) DO UPDATE SET
                state_json = excluded.state_json,
                updated_at = CURRENT_TIMESTAMP
            """,
            (norm_user, payload),
        )
        conn.commit()