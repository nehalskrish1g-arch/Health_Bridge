"""
services/auth_service.py
=============================================================================
Phase 10B + 10D Step 3: SQLite Authentication, Role-Based Access Control,
Single-Use Password Reset Tokens, Appearance Preferences & Rate Limiting.

Uses Python's built-in `sqlite3` with parameterized queries and Werkzeug's
default `scrypt` password hashing (`generate_password_hash` / `check_password_hash`).
Stores only minimal account metadata, hashed reset tokens, and UI appearance
preferences—never health histories, screening inputs, BRFSS scores, locations,
or CareAI conversations.
=============================================================================
"""

from __future__ import annotations

import argparse
from collections import defaultdict, deque
from contextlib import closing
from datetime import datetime, timezone
import getpass
from pathlib import Path
import re
import sqlite3
import threading
import time
from typing import Any

from werkzeug.security import check_password_hash, generate_password_hash

ALLOWED_LANGUAGES = frozenset({"en", "ta", "te", "hi"})
ALLOWED_ROLES = frozenset({"user", "admin"})
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_DISPLAY_NAME_LEN = 2
MAX_DISPLAY_NAME_LEN = 60
MAX_EMAIL_LEN = 120
MIN_PASSWORD_LEN = 8
MAX_PASSWORD_LEN = 128

AUTH_RATE_WINDOW_SECONDS = 300
LOGIN_MAX_FAILURES = 10
REGISTER_MAX_ATTEMPTS = 10
MAX_RATE_LIMIT_BUCKETS = 4096

APPEARANCE_DEFAULTS: dict[str, str] = {
    "theme": "light",
    "text_size": "medium",
    "font_style": "default",
    "line_spacing": "normal",
    "text_spacing": "normal",
}

APPEARANCE_ALLOWLISTS: dict[str, frozenset[str]] = {
    "theme": frozenset({"light", "dark", "system"}),
    "text_size": frozenset({"small", "medium", "large"}),
    "font_style": frozenset({"default", "readable"}),
    "line_spacing": frozenset({"compact", "normal", "relaxed"}),
    "text_spacing": frozenset({"normal", "increased"}),
}

_RATE_LOCK = threading.Lock()
_ATTEMPT_BUCKETS: dict[tuple[str, str], deque[float]] = defaultdict(deque)


def _prune_bucket(bucket: deque[float], now: float, window: int) -> None:
    cutoff = now - window
    while bucket and bucket[0] <= cutoff:
        bucket.popleft()


def _cleanup_stale_buckets(now: float, window_seconds: int) -> None:
    """Remove expired keys and enforce MAX_RATE_LIMIT_BUCKETS upper bound."""
    stale_keys = []
    for key, bucket in _ATTEMPT_BUCKETS.items():
        _prune_bucket(bucket, now, window_seconds)
        if not bucket:
            stale_keys.append(key)
    for key in stale_keys:
        del _ATTEMPT_BUCKETS[key]

    while len(_ATTEMPT_BUCKETS) >= MAX_RATE_LIMIT_BUCKETS:
        oldest_key = min(
            _ATTEMPT_BUCKETS,
            key=lambda k: _ATTEMPT_BUCKETS[k][-1] if _ATTEMPT_BUCKETS[k] else 0.0,
        )
        del _ATTEMPT_BUCKETS[oldest_key]


def is_rate_limited(
    client_key: str,
    action: str,
    max_attempts: int,
    window_seconds: int = AUTH_RATE_WINDOW_SECONDS,
) -> bool:
    """Check whether (client_key, action) has reached the sliding-window attempt limit."""
    now = time.monotonic()
    with _RATE_LOCK:
        key = (client_key, action)
        bucket = _ATTEMPT_BUCKETS.get(key)
        if bucket is None:
            return False
        _prune_bucket(bucket, now, window_seconds)
        if not bucket:
            del _ATTEMPT_BUCKETS[key]
            return False
        return len(bucket) >= max_attempts


def record_auth_attempt(
    client_key: str,
    action: str,
    window_seconds: int = AUTH_RATE_WINDOW_SECONDS,
) -> None:
    """Record an authentication attempt timestamp with bounded bucket cleanup."""
    now = time.monotonic()
    with _RATE_LOCK:
        key = (client_key, action)
        if key not in _ATTEMPT_BUCKETS and len(_ATTEMPT_BUCKETS) >= MAX_RATE_LIMIT_BUCKETS:
            _cleanup_stale_buckets(now, window_seconds)
        elif len(_ATTEMPT_BUCKETS) > 0 and len(_ATTEMPT_BUCKETS) % 128 == 0:
            _cleanup_stale_buckets(now, window_seconds)
        bucket = _ATTEMPT_BUCKETS[key]
        _prune_bucket(bucket, now, window_seconds)
        bucket.append(now)


def clear_auth_attempts(client_key: str, action: str) -> None:
    """Clear recorded attempts for (client_key, action) after successful authentication."""
    with _RATE_LOCK:
        _ATTEMPT_BUCKETS.pop((client_key, action), None)


def reset_all_rate_limits() -> None:
    """Reset in-memory rate-limit buckets (intended for automated tests)."""
    with _RATE_LOCK:
        _ATTEMPT_BUCKETS.clear()


def _connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path, timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_auth_db(db_path: str) -> None:
    """
    Initialize and safely migrate the minimal SQLite auth schema.
    Preserves existing user rows and defaults existing users to role='user'.
    """
    path_obj = Path(db_path)
    path_obj.parent.mkdir(parents=True, exist_ok=True)
    with closing(_connect(str(path_obj))) as conn:
        with conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    display_name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    preferred_language TEXT NOT NULL DEFAULT 'en',
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email ON users(email)"
            )

            existing_cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(users)").fetchall()
            }
            migrations = (
                ("role", "TEXT NOT NULL DEFAULT 'user'"),
                ("session_version", "INTEGER NOT NULL DEFAULT 1"),
                ("appearance_theme", "TEXT NOT NULL DEFAULT 'light'"),
                ("appearance_text_size", "TEXT NOT NULL DEFAULT 'medium'"),
                ("appearance_font_style", "TEXT NOT NULL DEFAULT 'default'"),
                ("appearance_line_spacing", "TEXT NOT NULL DEFAULT 'normal'"),
                ("appearance_text_spacing", "TEXT NOT NULL DEFAULT 'normal'"),
                ("careai_save_history", "INTEGER NOT NULL DEFAULT 0"),
            )
            for col_name, col_def in migrations:
                if col_name not in existing_cols:
                    conn.execute(f"ALTER TABLE users ADD COLUMN {col_name} {col_def}")

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS careai_conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    language TEXT NOT NULL DEFAULT 'en',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_careai_conv_user ON careai_conversations(user_id, updated_at DESC)"
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS careai_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    seq INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    language TEXT NOT NULL DEFAULT 'en',
                    response_key TEXT,
                    disclaimer_key TEXT,
                    is_doctor_checklist INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (conversation_id) REFERENCES careai_conversations(id) ON DELETE CASCADE,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_careai_msg_conv ON careai_messages(conversation_id, seq ASC)"
            )

            conn.execute("DROP INDEX IF EXISTS idx_reset_token_hash")
            conn.execute("DROP TABLE IF EXISTS password_reset_tokens")


def normalize_email(email: object) -> str:
    if not isinstance(email, str):
        return ""
    return email.strip().lower()


def validate_appearance_preferences(raw: object) -> dict[str, str]:
    """Validate appearance settings against strict allowlists with safe defaults."""
    if not isinstance(raw, dict):
        return dict(APPEARANCE_DEFAULTS)
    validated: dict[str, str] = {}
    for key, default_val in APPEARANCE_DEFAULTS.items():
        val = raw.get(key)
        if isinstance(val, str):
            clean = val.strip().lower()
            if clean in APPEARANCE_ALLOWLISTS[key]:
                validated[key] = clean
                continue
        validated[key] = default_val
    return validated


def _row_to_safe_user(row: sqlite3.Row) -> dict[str, Any]:
    appearance = validate_appearance_preferences(
        {
            "theme": row["appearance_theme"],
            "text_size": row["appearance_text_size"],
            "font_style": row["appearance_font_style"],
            "line_spacing": row["appearance_line_spacing"],
            "text_spacing": row["appearance_text_spacing"],
        }
    )
    return {
        "id": int(row["id"]),
        "display_name": row["display_name"],
        "email": row["email"],
        "preferred_language": row["preferred_language"],
        "role": row["role"] if row["role"] in ALLOWED_ROLES else "user",
        "session_version": int(row["session_version"]),
        "appearance": appearance,
        "careai_save_history": bool(row["careai_save_history"]),
        "created_at": row["created_at"],
    }


def register_user(
    db_path: str,
    display_name: object,
    email: object,
    password: object,
    confirm_password: object,
    preferred_language: object = "en",
) -> tuple[dict[str, Any] | None, str | None]:
    """
    Validate inputs, hash password using Werkzeug's default scrypt, and insert
    a new user with role='user'. Public registration can never create an admin.
    """
    clean_name = display_name.strip() if isinstance(display_name, str) else ""
    if not (MIN_DISPLAY_NAME_LEN <= len(clean_name) <= MAX_DISPLAY_NAME_LEN):
        return None, "auth.err_display_name"

    clean_email = normalize_email(email)
    if (
        not clean_email
        or len(clean_email) > MAX_EMAIL_LEN
        or not EMAIL_PATTERN.match(clean_email)
    ):
        return None, "auth.err_email_invalid"

    if not isinstance(password, str) or not (
        MIN_PASSWORD_LEN <= len(password) <= MAX_PASSWORD_LEN
    ):
        return None, "auth.err_password_length"

    if not isinstance(confirm_password, str) or password != confirm_password:
        return None, "auth.err_password_mismatch"

    lang = (
        preferred_language.strip().lower()
        if isinstance(preferred_language, str)
        else "en"
    )
    if lang not in ALLOWED_LANGUAGES:
        lang = "en"

    password_hash = generate_password_hash(password)
    created_at = datetime.now(timezone.utc).isoformat()

    try:
        with closing(_connect(db_path)) as conn:
            with conn:
                cursor = conn.execute(
                    """
                    INSERT INTO users (display_name, email, password_hash, preferred_language, role, session_version, created_at)
                    VALUES (?, ?, ?, ?, 'user', 1, ?)
                    """,
                    (clean_name, clean_email, password_hash, lang, created_at),
                )
                user_id = int(cursor.lastrowid)
    except sqlite3.IntegrityError:
        return None, "auth.err_duplicate_email"

    return {
        "id": user_id,
        "display_name": clean_name,
        "email": clean_email,
        "preferred_language": lang,
        "role": "user",
        "session_version": 1,
        "appearance": dict(APPEARANCE_DEFAULTS),
        "created_at": created_at,
    }, None


def authenticate_user(
    db_path: str,
    email: object,
    password: object,
    required_role: str | None = None,
) -> tuple[dict[str, Any] | None, str | None]:
    """
    Verify user credentials without revealing whether an email is registered
    or whether an account lacks the required role.
    """
    clean_email = normalize_email(email)
    if not clean_email or not isinstance(password, str) or not password:
        return None, "auth.err_invalid_credentials"

    with closing(_connect(db_path)) as conn:
        row = conn.execute(
            """
            SELECT id, display_name, email, password_hash, preferred_language, role,
                   session_version, appearance_theme, appearance_text_size,
                   appearance_font_style, appearance_line_spacing, appearance_text_spacing,
                   careai_save_history, created_at
            FROM users
            WHERE email = ?
            """,
            (clean_email,),
        ).fetchone()

    if row is None or not check_password_hash(row["password_hash"], password):
        return None, "auth.err_invalid_credentials"

    user = _row_to_safe_user(row)
    if required_role is not None and user["role"] != required_role:
        return None, "auth.err_invalid_credentials"

    return user, None


def get_user_by_id(db_path: str, user_id: object) -> dict[str, Any] | None:
    """Return safe account fields (never password_hash) for an active session user."""
    if not isinstance(user_id, int):
        return None
    with closing(_connect(db_path)) as conn:
        row = conn.execute(
            """
            SELECT id, display_name, email, preferred_language, role,
                   session_version, appearance_theme, appearance_text_size,
                   appearance_font_style, appearance_line_spacing, appearance_text_spacing,
                   careai_save_history, created_at
            FROM users
            WHERE id = ?
            """,
            (user_id,),
        ).fetchone()
    if row is None:
        return None
    return _row_to_safe_user(row)


def update_user_appearance_preferences(
    db_path: str, user_id: int, raw_prefs: object
) -> dict[str, str] | None:
    """Validate and persist UI appearance preferences for an authenticated user."""
    if not isinstance(user_id, int):
        return None
    clean = validate_appearance_preferences(raw_prefs)
    with closing(_connect(db_path)) as conn:
        with conn:
            conn.execute(
                """
                UPDATE users
                SET appearance_theme = ?,
                    appearance_text_size = ?,
                    appearance_font_style = ?,
                    appearance_line_spacing = ?,
                    appearance_text_spacing = ?
                WHERE id = ?
                """,
                (
                    clean["theme"],
                    clean["text_size"],
                    clean["font_style"],
                    clean["line_spacing"],
                    clean["text_spacing"],
                    user_id,
                ),
            )
    return clean


def promote_user_to_admin(db_path: str, email: object) -> bool:
    """Controlled helper to promote an existing user to role='admin'."""
    clean_email = normalize_email(email)
    if not clean_email:
        return False
    init_auth_db(db_path)
    with closing(_connect(db_path)) as conn:
        with conn:
            cur = conn.execute(
                "UPDATE users SET role = 'admin', session_version = session_version + 1 WHERE email = ?",
                (clean_email,),
            )
            return cur.rowcount == 1


def create_admin_user(
    db_path: str,
    display_name: str,
    email: str,
    password: str,
    preferred_language: str = "en",
) -> tuple[dict[str, Any] | None, str | None]:
    """Controlled helper to provision an administrator account (CLI-only)."""
    init_auth_db(db_path)
    user, err = register_user(
        db_path,
        display_name=display_name,
        email=email,
        password=password,
        confirm_password=password,
        preferred_language=preferred_language,
    )
    if err or user is None:
        return None, err
    promote_user_to_admin(db_path, user["email"])
    return get_user_by_id(db_path, user["id"]), None


def _cli_main() -> int:
    parser = argparse.ArgumentParser(description="HealthBridge Controlled Admin Provisioning CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_prom = sub.add_parser("promote-admin", help="Promote an existing user to administrator")
    p_prom.add_argument("--email", required=True)
    p_prom.add_argument("--db-path", default=str(Path(__file__).resolve().parent.parent / "instance" / "healthbridge_auth.db"))
    p_prom.add_argument("--confirm", action="store_true", help="Explicitly confirm admin promotion")

    p_create = sub.add_parser("create-admin", help="Create a new administrator account")
    p_create.add_argument("--name", required=True)
    p_create.add_argument("--email", required=True)
    p_create.add_argument("--db-path", default=str(Path(__file__).resolve().parent.parent / "instance" / "healthbridge_auth.db"))
    p_create.add_argument("--confirm", action="store_true", help="Explicitly confirm admin creation")

    args = parser.parse_args()
    if not args.confirm:
        print("Aborted: --confirm flag is required for controlled administrator provisioning.")
        return 1

    if args.command == "promote-admin":
        ok = promote_user_to_admin(args.db_path, args.email)
        print("Promoted user to admin." if ok else "User not found.")
        return 0 if ok else 1

    pw1 = getpass.getpass("Admin password (min 8 chars): ")
    pw2 = getpass.getpass("Confirm admin password: ")
    if pw1 != pw2:
        print("Passwords do not match.")
        return 1
    user, err = create_admin_user(args.db_path, args.name, args.email, pw1)
    if err or user is None:
        print(f"Failed: {err}")
        return 1
    print(f"Created admin account id={user['id']}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli_main())
