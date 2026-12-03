"""
services/careai_history_service.py
=============================================================================
Opt-In Persistent CareAI Conversation History Service (SQLite).

Rules:
  - Disabled by default (`careai_save_history = 0`); requires explicit opt-in.
  - Guests are never persisted to SQLite.
  - Strict user ownership (`WHERE id = ? AND user_id = ?`) on every read, append, and delete.
  - Parameterized SQL queries only.
  - Never stores audio, coordinates, passwords, or the 6 BRFSS questionnaire inputs.
=============================================================================
"""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timezone
import re
from typing import Any

from services.auth_service import ALLOWED_LANGUAGES, _connect

MAX_TITLE_LEN = 60
MAX_STORED_MSG_LEN = 3000
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def make_conversation_title(first_message: str) -> str:
    """Create a concise, safe title from the first user message."""
    clean = _CONTROL_RE.sub(" ", (first_message or "").strip())
    clean = re.sub(r"\s+", " ", clean).strip()
    if not clean:
        return "CareAI Conversation"
    if len(clean) <= MAX_TITLE_LEN:
        return clean
    return clean[: MAX_TITLE_LEN - 1].rsplit(" ", 1)[0].rstrip() + "…"


def get_user_history_settings(db_path: str, user_id: int) -> dict[str, Any]:
    with closing(_connect(db_path)) as conn:
        row = conn.execute(
            "SELECT careai_save_history FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        count_row = conn.execute(
            "SELECT COUNT(*) AS cnt FROM careai_conversations WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    save_enabled = bool(row["careai_save_history"]) if row else False
    saved_count = int(count_row["cnt"]) if count_row else 0
    return {"save_enabled": save_enabled, "saved_count": saved_count}


def set_user_history_setting(db_path: str, user_id: int, save_enabled: bool) -> dict[str, Any]:
    with closing(_connect(db_path)) as conn:
        with conn:
            conn.execute(
                "UPDATE users SET careai_save_history = ? WHERE id = ?",
                (1 if save_enabled else 0, user_id),
            )
    return get_user_history_settings(db_path, user_id)


def list_user_conversations(db_path: str, user_id: int, limit: int = 40) -> list[dict[str, Any]]:
    with closing(_connect(db_path)) as conn:
        rows = conn.execute(
            """
            SELECT c.id, c.title, c.language, c.created_at, c.updated_at,
                   (SELECT COUNT(*) FROM careai_messages m WHERE m.conversation_id = c.id AND m.user_id = c.user_id) AS message_count
            FROM careai_conversations c
            WHERE c.user_id = ?
            ORDER BY c.updated_at DESC, c.id DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
    return [
        {
            "id": int(r["id"]),
            "title": r["title"],
            "language": r["language"],
            "created_at": r["created_at"],
            "updated_at": r["updated_at"],
            "message_count": int(r["message_count"]),
        }
        for r in rows
    ]


def get_user_conversation(db_path: str, user_id: int, conversation_id: int) -> dict[str, Any] | None:
    with closing(_connect(db_path)) as conn:
        conv = conn.execute(
            """
            SELECT id, title, language, created_at, updated_at
            FROM careai_conversations
            WHERE id = ? AND user_id = ?
            """,
            (conversation_id, user_id),
        ).fetchone()
        if conv is None:
            return None
        msgs = conn.execute(
            """
            SELECT seq, role, content, language, response_key, disclaimer_key, is_doctor_checklist, created_at
            FROM careai_messages
            WHERE conversation_id = ? AND user_id = ?
            ORDER BY seq ASC, id ASC
            """,
            (conversation_id, user_id),
        ).fetchall()
    return {
        "conversation": {
            "id": int(conv["id"]),
            "title": conv["title"],
            "language": conv["language"],
            "created_at": conv["created_at"],
            "updated_at": conv["updated_at"],
        },
        "messages": [
            {
                "seq": int(m["seq"]),
                "role": m["role"],
                "text": m["content"],
                "language": m["language"],
                "response_key": m["response_key"],
                "disclaimer_key": m["disclaimer_key"],
                "is_doctor_checklist": bool(m["is_doctor_checklist"]),
                "created_at": m["created_at"],
            }
            for m in msgs
        ],
    }


def save_chat_exchange(
    db_path: str,
    user_id: int,
    conversation_id: int | None,
    user_message: str,
    assistant_text: str,
    language: str,
    response_key: str | None = None,
    disclaimer_key: str | None = None,
    is_doctor_checklist: bool = False,
) -> int:
    """
    Append a user+assistant exchange to an owned conversation or create a new one.
    Never trusts conversation_id without verifying user_id ownership.
    """
    safe_lang = language if language in ALLOWED_LANGUAGES else "en"
    clean_user = _CONTROL_RE.sub(" ", user_message.strip())[:MAX_STORED_MSG_LEN]
    clean_asst = _CONTROL_RE.sub(" ", assistant_text.strip())[:MAX_STORED_MSG_LEN]
    now = _utc_now()

    with closing(_connect(db_path)) as conn:
        with conn:
            target_id: int | None = None
            if conversation_id is not None:
                owned = conn.execute(
                    "SELECT id FROM careai_conversations WHERE id = ? AND user_id = ?",
                    (conversation_id, user_id),
                ).fetchone()
                if owned is not None:
                    target_id = int(owned["id"])

            if target_id is None:
                title = make_conversation_title(clean_user)
                cur = conn.execute(
                    """
                    INSERT INTO careai_conversations (user_id, title, language, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (user_id, title, safe_lang, now, now),
                )
                target_id = int(cur.lastrowid)
                next_seq = 1
            else:
                seq_row = conn.execute(
                    "SELECT COALESCE(MAX(seq), 0) AS max_seq FROM careai_messages WHERE conversation_id = ? AND user_id = ?",
                    (target_id, user_id),
                ).fetchone()
                next_seq = int(seq_row["max_seq"]) + 1
                conn.execute(
                    "UPDATE careai_conversations SET updated_at = ?, language = ? WHERE id = ? AND user_id = ?",
                    (now, safe_lang, target_id, user_id),
                )

            conn.execute(
                """
                INSERT INTO careai_messages
                    (conversation_id, user_id, seq, role, content, language, response_key, disclaimer_key, is_doctor_checklist, created_at)
                VALUES (?, ?, ?, 'user', ?, ?, NULL, NULL, 0, ?)
                """,
                (target_id, user_id, next_seq, clean_user, safe_lang, now),
            )
            conn.execute(
                """
                INSERT INTO careai_messages
                    (conversation_id, user_id, seq, role, content, language, response_key, disclaimer_key, is_doctor_checklist, created_at)
                VALUES (?, ?, ?, 'assistant', ?, ?, ?, ?, ?, ?)
                """,
                (
                    target_id,
                    user_id,
                    next_seq + 1,
                    clean_asst,
                    safe_lang,
                    response_key,
                    disclaimer_key,
                    1 if is_doctor_checklist else 0,
                    now,
                ),
            )
    return target_id


def delete_user_conversation(db_path: str, user_id: int, conversation_id: int) -> bool:
    """Delete a single conversation and its messages strictly owned by user_id."""
    with closing(_connect(db_path)) as conn:
        with conn:
            conn.execute(
                "DELETE FROM careai_messages WHERE conversation_id = ? AND user_id = ?",
                (conversation_id, user_id),
            )
            cur = conn.execute(
                "DELETE FROM careai_conversations WHERE id = ? AND user_id = ?",
                (conversation_id, user_id),
            )
            return cur.rowcount > 0


def delete_all_user_conversations(db_path: str, user_id: int) -> int:
    """Delete all CareAI conversations and messages belonging to user_id."""
    with closing(_connect(db_path)) as conn:
        with conn:
            conn.execute(
                "DELETE FROM careai_messages WHERE user_id = ?",
                (user_id,),
            )
            cur = conn.execute(
                "DELETE FROM careai_conversations WHERE user_id = ?",
                (user_id,),
            )
            return int(cur.rowcount)
