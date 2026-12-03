"""
Session-nonce-bound CSRF token service using itsdangerous.URLSafeTimedSerializer.

Signing alone does not bind a token to a user session. This module binds each
signed token to a cryptographically random per-session nonce stored in Flask's
signed session cookie, and validates signature, expiration, and nonce match.
"""

import secrets
from flask import current_app, session
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

CSRF_SALT = "csrf-token-salt"
SESSION_NONCE_KEY = "_csrf_nonce"


def _get_serializer() -> URLSafeTimedSerializer:
    secret_key = current_app.config["SECRET_KEY"]
    return URLSafeTimedSerializer(secret_key, salt=CSRF_SALT)


def get_or_create_session_nonce() -> str:
    """Return the current session's CSRF nonce, creating one if absent."""
    nonce = session.get(SESSION_NONCE_KEY)
    if not isinstance(nonce, str) or not nonce:
        nonce = secrets.token_urlsafe(32)
        session[SESSION_NONCE_KEY] = nonce
    return nonce


def generate_csrf_token() -> str:
    """Generate a time-limited, signed CSRF token bound to the session nonce."""
    nonce = get_or_create_session_nonce()
    return _get_serializer().dumps({"nonce": nonce})


def validate_csrf_token(token: str | None, max_age: int | None = None) -> bool:
    """
    Validate a submitted CSRF token against signature, expiration, and
    the current session's stored nonce.
    """
    if not token or not isinstance(token, str):
        return False

    session_nonce = session.get(SESSION_NONCE_KEY)
    if not session_nonce or not isinstance(session_nonce, str):
        return False

    effective_max_age = (
        current_app.config.get("CSRF_TOKEN_MAX_AGE", 3600)
        if max_age is None
        else max_age
    )

    try:
        payload = _get_serializer().loads(token, max_age=effective_max_age)
    except (SignatureExpired, BadSignature):
        return False

    if not isinstance(payload, dict):
        return False

    token_nonce = payload.get("nonce")
    if not token_nonce or not isinstance(token_nonce, str):
        return False

    return secrets.compare_digest(token_nonce, session_nonce)
