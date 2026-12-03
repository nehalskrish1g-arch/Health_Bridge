"""
Flask application entry point and public page routes.
Phase 8D — Step 1: Backend Foundation and Public Page Routes.
"""

from functools import wraps
import logging
import os
import secrets
from flask import Flask, abort, jsonify, redirect, render_template, request, send_from_directory, session, url_for
from werkzeug.exceptions import BadRequest

from config import CONFIG_MAP
from services.auth_service import (
    APPEARANCE_DEFAULTS,
    LOGIN_MAX_FAILURES,
    REGISTER_MAX_ATTEMPTS,
    authenticate_user,
    clear_auth_attempts,
    get_user_by_id,
    init_auth_db,
    is_rate_limited,
    record_auth_attempt,
    register_user,
    update_user_appearance_preferences,
    validate_appearance_preferences,
)
from services.brfss_research_explorer_service import (
    BrfssServiceUnavailableError,
    run_brfss_research_explorer,
    validate_brfss_explorer_payload,
)
from services.careai_history_service import (
    delete_all_user_conversations,
    delete_user_conversation,
    get_user_conversation,
    get_user_history_settings,
    list_user_conversations,
    save_chat_exchange,
    set_user_history_setting,
)
from services.careai_service import (
    CareAIProviderError,
    build_pharmacy_discovery_response,
    is_careai_rate_limited,
    process_careai_message,
    record_careai_attempt,
    validate_careai_chat_payload,
    validate_pharmacy_discovery_payload,
)
from services.csrf_service import (
    SESSION_NONCE_KEY,
    generate_csrf_token,
    validate_csrf_token,
)
from services.screening_guidance_service import (
    process_screening_guidance,
    validate_screening_payload,
)

STATE_CHANGING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


class _SanitizedFlask(Flask):
    """Flask subclass that redacts password-reset tokens from exception logs."""

    def log_exception(self, exc_info) -> None:
        safe_path = (
            "/reset-password/<token>"
            if request.path.startswith("/reset-password/")
            else request.path
        )
        self.logger.error(
            "Exception on %s [%s]",
            safe_path,
            request.method,
            exc_info=exc_info,
        )


def create_app(config_name: str | None = None) -> Flask:
    """Create and configure the Flask application instance."""
    app = _SanitizedFlask(__name__)

    env_name = (
        config_name
        or os.environ.get("FLASK_ENV", "development")
    ).strip().lower()

    if env_name not in CONFIG_MAP:
        raise ValueError(f"Unsupported configuration environment: {env_name}")

    config_obj = CONFIG_MAP[env_name]()
    app.config.from_object(config_obj)
    if os.environ.get("AUTH_DB_PATH"):
        app.config["AUTH_DB_PATH"] = os.environ["AUTH_DB_PATH"]
    init_auth_db(app.config["AUTH_DB_PATH"])

    # Sanitized operational logging: excludes health inputs, tokens, cookies, and secrets
    if not app.logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
        )
        app.logger.addHandler(handler)
    app.logger.setLevel(logging.INFO)

    def _get_authenticated_user():
        uid = session.get("user_id")
        if not isinstance(uid, int):
            return None
        user = get_user_by_id(app.config["AUTH_DB_PATH"], uid)
        if user is None or session.get("session_version") != user["session_version"]:
            for k in ("user_id", "user_display_name", "user_role", "session_version"):
                session.pop(k, None)
            return None
        return user

    def admin_required(view_fn):
        @wraps(view_fn)
        def wrapped(*args, **kwargs):
            user = _get_authenticated_user()
            if user is None:
                abort(401)
            if user.get("role") != "admin":
                abort(403)
            return view_fn(*args, **kwargs)

        return wrapped

    @app.context_processor
    def inject_template_globals():
        current_user = _get_authenticated_user()
        return {
            "csrf_token": generate_csrf_token,
            "current_user": current_user,
            "user_appearance": current_user["appearance"] if current_user else None,
            "appearance_defaults": APPEARANCE_DEFAULTS,
        }

    @app.before_request
    def enforce_csrf_on_state_change():
        if request.method in STATE_CHANGING_METHODS:
            token = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
            if not validate_csrf_token(token):
                abort(403)

    def _safe_log_path() -> str:
        return request.path

    @app.after_request
    def log_operational_status(response):
        safe_path = _safe_log_path()
        sensitive_prefixes = (
            "/api/",
            "/login",
            "/register",
            "/logout",
            "/admin",
            "/profile",
            "/appearance",
            "/care-ai",
            "/privacy",
            "/disclaimer",
        )
        is_sensitive_path = any(
            request.path == p or request.path.startswith(p) for p in sensitive_prefixes
        )
        if is_sensitive_path or session.get("user_id") is not None:
            response.headers["Cache-Control"] = "no-store, private"
        app.logger.info(
            "method=%s path=%s status=%s",
            request.method,
            safe_path,
            response.status_code,
        )
        return response

    # -------------------------------------------------------------------------
    # PWA Manifest, Service Worker & Offline Fallback
    # -------------------------------------------------------------------------
    @app.route("/manifest.webmanifest", methods=["GET"])
    def pwa_manifest():
        resp = send_from_directory(
            os.path.join(app.root_path, "static"),
            "manifest.webmanifest",
            mimetype="application/manifest+json",
        )
        resp.headers["Cache-Control"] = "no-cache"
        return resp

    @app.route("/sw.js", methods=["GET"])
    def pwa_service_worker():
        resp = send_from_directory(
            os.path.join(app.root_path, "static"),
            "sw.js",
            mimetype="application/javascript",
        )
        resp.headers["Cache-Control"] = "no-cache"
        resp.headers["Service-Worker-Allowed"] = "/"
        return resp

    @app.route("/offline", methods=["GET"])
    def pwa_offline():
        return render_template("offline.html")

    # -------------------------------------------------------------------------
    # Public Read-Only Routes
    # -------------------------------------------------------------------------
    @app.route("/", methods=["GET"])
    def home():
        return render_template("index.html")

    @app.route("/health-awareness", methods=["GET"])
    def health_awareness():
        return render_template("health_awareness.html")

    @app.route("/care-ai", methods=["GET"])
    def care_ai():
        return render_template("care_ai.html")

    @app.route("/nhis-research", methods=["GET"])
    def nhis_research():
        return render_template("nhis_research.html")

    @app.route("/brfss-research", methods=["GET"])
    def brfss_research():
        return render_template("brfss_research.html")

    @app.route("/screening-guidance", methods=["GET"])
    def screening_guidance():
        return render_template("screening_guidance.html")

    @app.route("/privacy", methods=["GET"])
    def privacy():
        return render_template("privacy.html")

    @app.route("/disclaimer", methods=["GET"])
    def disclaimer():
        return render_template("disclaimer.html")

    # -------------------------------------------------------------------------
    # Guest-First Authentication Routes (SQLite + Werkzeug scrypt)
    # -------------------------------------------------------------------------
    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "GET":
            return render_template("login.html", error_key=None, email_value="")

        client_key = request.remote_addr or "unknown"
        email = request.form.get("email", "")
        clean_email = email.strip() if isinstance(email, str) else ""
        if is_rate_limited(client_key, "login", LOGIN_MAX_FAILURES):
            return (
                render_template(
                    "login.html",
                    error_key="auth.err_rate_limited",
                    email_value=clean_email,
                ),
                429,
            )

        password = request.form.get("password", "")
        user, error_key = authenticate_user(app.config["AUTH_DB_PATH"], email, password)
        if error_key or user is None:
            record_auth_attempt(client_key, "login")
            return (
                render_template(
                    "login.html",
                    error_key=error_key or "auth.err_invalid_credentials",
                    email_value=clean_email,
                ),
                401,
            )

        clear_auth_attempts(client_key, "login")
        session.clear()
        session[SESSION_NONCE_KEY] = secrets.token_urlsafe(32)
        session["user_id"] = user["id"]
        session["user_display_name"] = user["display_name"]
        session["user_role"] = user["role"]
        session["session_version"] = user["session_version"]
        session.permanent = True
        return redirect(url_for("home"))

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "GET":
            return render_template(
                "register.html",
                error_key=None,
                display_name_value="",
                email_value="",
            )

        client_key = request.remote_addr or "unknown"
        display_name = request.form.get("display_name", "")
        email = request.form.get("email", "")
        if is_rate_limited(client_key, "register", REGISTER_MAX_ATTEMPTS):
            return (
                render_template(
                    "register.html",
                    error_key="auth.err_rate_limited",
                    display_name_value=display_name.strip()
                    if isinstance(display_name, str)
                    else "",
                    email_value=email.strip() if isinstance(email, str) else "",
                ),
                429,
            )

        record_auth_attempt(client_key, "register")
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        preferred_language = request.form.get("preferred_language", "en")

        user, error_key = register_user(
            app.config["AUTH_DB_PATH"],
            display_name=display_name,
            email=email,
            password=password,
            confirm_password=confirm_password,
            preferred_language=preferred_language,
        )
        if error_key or user is None:
            status_code = 409 if error_key == "auth.err_duplicate_email" else 400
            return (
                render_template(
                    "register.html",
                    error_key=error_key or "auth.err_registration_failed",
                    display_name_value=display_name.strip()
                    if isinstance(display_name, str)
                    else "",
                    email_value=email.strip() if isinstance(email, str) else "",
                ),
                status_code,
            )

        session.clear()
        session[SESSION_NONCE_KEY] = secrets.token_urlsafe(32)
        session["user_id"] = user["id"]
        session["user_display_name"] = user["display_name"]
        session["user_role"] = user["role"]
        session["session_version"] = user["session_version"]
        session.permanent = True
        return redirect(url_for("home"))

    @app.route("/logout", methods=["POST"])
    def logout():
        session.clear()
        session[SESSION_NONCE_KEY] = secrets.token_urlsafe(32)
        return redirect(url_for("home"))

    # -------------------------------------------------------------------------
    # Separate Administrator Login & Role-Protected Route
    # -------------------------------------------------------------------------
    @app.route("/admin/login", methods=["GET", "POST"])
    def admin_login():
        if request.method == "GET":
            return render_template("admin_login.html", error_key=None, email_value="")

        client_key = request.remote_addr or "unknown"
        email = request.form.get("email", "")
        clean_email = email.strip() if isinstance(email, str) else ""
        if is_rate_limited(client_key, "admin_login", LOGIN_MAX_FAILURES):
            return (
                render_template(
                    "admin_login.html",
                    error_key="auth.err_rate_limited",
                    email_value=clean_email,
                ),
                429,
            )

        password = request.form.get("password", "")
        user, error_key = authenticate_user(
            app.config["AUTH_DB_PATH"],
            email,
            password,
            required_role="admin",
        )
        if error_key or user is None:
            record_auth_attempt(client_key, "admin_login")
            return (
                render_template(
                    "admin_login.html",
                    error_key="auth.err_admin_invalid",
                    email_value=clean_email,
                ),
                401,
            )

        clear_auth_attempts(client_key, "admin_login")
        session.clear()
        session[SESSION_NONCE_KEY] = secrets.token_urlsafe(32)
        session["user_id"] = user["id"]
        session["user_display_name"] = user["display_name"]
        session["user_role"] = "admin"
        session["session_version"] = user["session_version"]
        session.permanent = True
        return redirect(url_for("admin_panel"))

    @app.route("/admin", methods=["GET"])
    @admin_required
    def admin_panel():
        return render_template("admin_panel.html")

    @app.route("/profile", methods=["GET"])
    def profile_page():
        user = _get_authenticated_user()
        if user is None:
            return redirect(url_for("login"))
        return render_template("profile.html")

    # -------------------------------------------------------------------------
    # Appearance Settings & Preference Persistence
    # -------------------------------------------------------------------------
    @app.route("/appearance", methods=["GET"])
    def appearance_settings():
        return render_template("appearance.html")

    @app.route("/api/appearance", methods=["POST"])
    def api_appearance():
        if not request.is_json:
            return jsonify({"status": "error", "error_key": "appearance.err_invalid"}), 415
        try:
            payload = request.get_json(silent=False)
        except BadRequest:
            return jsonify({"status": "error", "error_key": "appearance.err_invalid"}), 400

        clean_prefs = validate_appearance_preferences(payload)
        user = _get_authenticated_user()
        persisted_server = False
        if user is not None:
            update_user_appearance_preferences(app.config["AUTH_DB_PATH"], user["id"], clean_prefs)
            persisted_server = True

        return jsonify(
            {
                "status": "ok",
                "preferences": clean_prefs,
                "persisted_server": persisted_server,
            }
        ), 200

    # -------------------------------------------------------------------------
    # Screening-Guidance Processing Foundation Endpoint (POST Only)
    # -------------------------------------------------------------------------
    @app.route("/api/screening-guidance", methods=["POST"])
    def api_screening_guidance():
        if not request.is_json:
            return (
                jsonify(
                    {
                        "status": "error",
                        "error_key": "guidance.err_unsupported_media",
                    }
                ),
                415,
            )

        try:
            payload = request.get_json(silent=False)
        except BadRequest:
            return (
                jsonify(
                    {
                        "status": "error",
                        "error_key": "guidance.err_malformed_json",
                    }
                ),
                400,
            )

        normalized, errors = validate_screening_payload(payload)
        if errors:
            return (
                jsonify(
                    {
                        "status": "error",
                        "error_key": "guidance.err_validation",
                        "errors": errors,
                    }
                ),
                400,
            )

        result = process_screening_guidance(normalized)
        return jsonify(result), 200

    # -------------------------------------------------------------------------
    # BRFSS Research Explorer Endpoint (POST Only — Research Demonstration)
    # -------------------------------------------------------------------------
    @app.route("/api/brfss-research-explorer", methods=["POST"])
    def api_brfss_research_explorer():
        if not request.is_json:
            return (
                jsonify(
                    {
                        "status": "error",
                        "error_key": "brfss_explorer.err_validation",
                    }
                ),
                415,
            )

        try:
            payload = request.get_json(silent=False)
        except BadRequest:
            return (
                jsonify(
                    {
                        "status": "error",
                        "error_key": "brfss_explorer.err_validation",
                    }
                ),
                400,
            )

        normalized, errors = validate_brfss_explorer_payload(payload)
        if errors or normalized is None:
            return (
                jsonify(
                    {
                        "status": "error",
                        "error_key": "brfss_explorer.err_validation",
                        "errors": errors,
                    }
                ),
                400,
            )

        try:
            result = run_brfss_research_explorer(normalized)
            return jsonify(result), 200
        except BrfssServiceUnavailableError:
            return (
                jsonify(
                    {
                        "status": "error",
                        "error_key": "brfss_explorer.err_service_unavailable",
                    }
                ),
                503,
            )

    # -------------------------------------------------------------------------
    # CareAI Health-Information & Pharmacy-Discovery Endpoints (POST Only)
    # -------------------------------------------------------------------------
    @app.route("/api/careai/chat", methods=["POST"])
    def api_careai_chat():
        if not request.is_json:
            return (
                jsonify({"status": "error", "error_key": "careai.err_invalid_request"}),
                415,
            )
        try:
            payload = request.get_json(silent=False)
        except BadRequest:
            return (
                jsonify({"status": "error", "error_key": "careai.err_invalid_request"}),
                400,
            )

        validated, error_key = validate_careai_chat_payload(payload)
        if error_key or validated is None:
            return (
                jsonify(
                    {
                        "status": "error",
                        "error_key": error_key or "careai.err_invalid_request",
                    }
                ),
                400,
            )

        client_key = request.remote_addr or "unknown"
        if is_careai_rate_limited(client_key):
            return (
                jsonify({"status": "error", "error_key": "careai.err_rate_limited"}),
                429,
            )
        record_careai_attempt(client_key)

        try:
            res = process_careai_message(validated)
        except CareAIProviderError as exc:
            return (
                jsonify(
                    {
                        "status": "error",
                        "error_key": exc.error_key,
                        "error_category": exc.category,
                    }
                ),
                exc.status_code,
            )

        if res.get("status") == "ok" and validated.get("mode", "chat") == "chat":
            user = _get_authenticated_user()
            if user is not None and user.get("careai_save_history"):
                assistant_content = res.get("response_text") or res.get("response_key") or ""
                is_checklist = bool(
                    res.get("response_key") == "careai.resp_topic_doctor"
                    or "doctor" in validated["message"].lower() and "discuss" in validated["message"].lower()
                )
                conv_id = save_chat_exchange(
                    app.config["AUTH_DB_PATH"],
                    user_id=user["id"],
                    conversation_id=validated.get("conversation_id"),
                    user_message=validated["message"],
                    assistant_text=assistant_content,
                    language=res.get("language", validated["language"]),
                    response_key=None if res.get("response_text") else res.get("response_key"),
                    disclaimer_key=res.get("disclaimer_key"),
                    is_doctor_checklist=is_checklist,
                )
                res["conversation_id"] = conv_id
                res["persisted"] = True
        return jsonify(res), 200

    @app.route("/api/careai/pharmacy-discovery", methods=["POST"])
    def api_careai_pharmacy_discovery():
        if not request.is_json:
            return (
                jsonify({"status": "error", "error_key": "careai.err_pharmacy_invalid"}),
                415,
            )
        try:
            payload = request.get_json(silent=False)
        except BadRequest:
            return (
                jsonify({"status": "error", "error_key": "careai.err_pharmacy_invalid"}),
                400,
            )

        validated, error_key = validate_pharmacy_discovery_payload(payload)
        if error_key or validated is None:
            return (
                jsonify(
                    {
                        "status": "error",
                        "error_key": error_key or "careai.err_pharmacy_invalid",
                    }
                ),
                400,
            )

        return jsonify(build_pharmacy_discovery_response(validated)), 200

    # -------------------------------------------------------------------------
    # CareAI Opt-In Persistent Conversation History (Authenticated Only)
    # -------------------------------------------------------------------------
    @app.route("/api/careai/history/settings", methods=["GET", "POST"])
    def api_careai_history_settings():
        user = _get_authenticated_user()
        if request.method == "GET":
            if user is None:
                return jsonify({"status": "ok", "authenticated": False, "save_enabled": False, "saved_count": 0}), 200
            st = get_user_history_settings(app.config["AUTH_DB_PATH"], user["id"])
            return jsonify({"status": "ok", "authenticated": True, **st}), 200

        if user is None:
            return jsonify({"status": "error", "error_key": "careai.err_auth_required"}), 401
        if not request.is_json:
            return jsonify({"status": "error", "error_key": "careai.err_invalid_request"}), 415
        try:
            payload = request.get_json(silent=False)
        except BadRequest:
            return jsonify({"status": "error", "error_key": "careai.err_invalid_request"}), 400
        if not isinstance(payload, dict) or not isinstance(payload.get("save_enabled"), bool):
            return jsonify({"status": "error", "error_key": "careai.err_invalid_request"}), 400
        save_enabled = payload["save_enabled"]
        if save_enabled and payload.get("consent_acknowledged") is not True:
            return jsonify({"status": "error", "error_key": "careai.err_history_consent_required"}), 400
        st = set_user_history_setting(app.config["AUTH_DB_PATH"], user["id"], save_enabled)
        return jsonify({"status": "ok", "authenticated": True, **st}), 200

    @app.route("/api/careai/history/conversations", methods=["GET", "DELETE"])
    def api_careai_history_conversations():
        user = _get_authenticated_user()
        if user is None:
            return jsonify({"status": "error", "error_key": "careai.err_auth_required"}), 401
        if request.method == "GET":
            convs = list_user_conversations(app.config["AUTH_DB_PATH"], user["id"])
            return jsonify({"status": "ok", "conversations": convs}), 200
        deleted_count = delete_all_user_conversations(app.config["AUTH_DB_PATH"], user["id"])
        return jsonify({"status": "ok", "deleted_count": deleted_count}), 200

    @app.route("/api/careai/history/conversations/<int:conv_id>", methods=["GET", "DELETE"])
    def api_careai_history_conversation_item(conv_id: int):
        user = _get_authenticated_user()
        if user is None:
            return jsonify({"status": "error", "error_key": "careai.err_auth_required"}), 401
        if conv_id <= 0:
            return jsonify({"status": "error", "error_key": "careai.err_invalid_request"}), 400
        if request.method == "GET":
            data = get_user_conversation(app.config["AUTH_DB_PATH"], user["id"], conv_id)
            if data is None:
                return jsonify({"status": "error", "error_key": "careai.err_history_not_found"}), 404
            return jsonify({"status": "ok", **data}), 200
        deleted = delete_user_conversation(app.config["AUTH_DB_PATH"], user["id"], conv_id)
        if not deleted:
            return jsonify({"status": "error", "error_key": "careai.err_history_not_found"}), 404
        return jsonify({"status": "ok", "deleted_id": conv_id}), 200

    # -------------------------------------------------------------------------
    # Sanitized Error Handlers
    # -------------------------------------------------------------------------
    @app.errorhandler(400)
    def bad_request(_error):
        return (
            render_template(
                "error.html",
                error_code=400,
                error_title="Bad Request",
                error_message="The request could not be processed.",
            ),
            400,
        )

    @app.errorhandler(403)
    def forbidden(_error):
        if request.path == "/api/brfss-research-explorer":
            return (
                jsonify(
                    {
                        "status": "error",
                        "error_key": "brfss_explorer.err_csrf",
                    }
                ),
                403,
            )
        if request.path.startswith("/api/"):
            return (
                jsonify(
                    {
                        "status": "error",
                        "error_key": "guidance.err_csrf",
                    }
                ),
                403,
            )
        return (
            render_template(
                "error.html",
                error_code=403,
                error_title="Access Forbidden",
                error_message="The security verification for this request was invalid or expired.",
            ),
            403,
        )

    @app.errorhandler(404)
    def page_not_found(_error):
        return (
            render_template(
                "error.html",
                error_code=404,
                error_title="Page Not Found",
                error_message="The requested page could not be found.",
            ),
            404,
        )

    @app.errorhandler(413)
    def payload_too_large(_error):
        if request.path.startswith("/api/"):
            return (
                jsonify(
                    {
                        "status": "error",
                        "error_key": "guidance.err_request_failed",
                    }
                ),
                413,
            )
        return (
            render_template(
                "error.html",
                error_code=413,
                error_title="Payload Too Large",
                error_message="The submitted request exceeds the maximum allowed size.",
            ),
            413,
        )

    @app.errorhandler(500)
    def internal_server_error(_error):
        app.logger.exception(
            "Unhandled 500 error endpoint=%s path=%s",
            request.endpoint or "unknown",
            _safe_log_path(),
        )
        if request.path.startswith("/api/"):
            return (
                jsonify(
                    {
                        "status": "error",
                        "error_key": "guidance.err_request_failed",
                    }
                ),
                500,
            )
        return (
            render_template(
                "error.html",
                error_code=500,
                error_title="Internal Server Error",
                error_message="An unexpected error occurred. Please try again later.",
            ),
            500,
        )

    @app.route("/healthz", methods=["GET"])
    def healthz():
        return jsonify({"status": "ok"}), 200

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
