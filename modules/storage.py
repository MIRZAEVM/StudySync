"""Storage helpers backed by SQLite per user profile."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from modules.auth import (
    DB_PATH,
    _empty_user_state,
    load_user_state_from_db,
    save_user_state_to_db,
)

PROGRESS_FILE: Path = DB_PATH

DEFAULT_STATE_TEMPLATE: dict[str, Any] = _empty_user_state()


def load_state(username: str | None = None) -> dict[str, Any]:
    """Load progress only for the logged-in username."""
    if not username:
        return _empty_user_state()
    return load_user_state_from_db(username)


def save_state(state: dict[str, Any], username: str | None = None) -> None:
    """Save progress only for the logged-in username."""
    if not username or not isinstance(state, dict):
        return
    save_user_state_to_db(username, state)