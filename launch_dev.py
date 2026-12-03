"""
launch_dev.py
=============================================================================
Phase 8E — Step 2: Trusted Development Launcher for Flask (.venv) and
Isolated TensorFlow Inference Service (.venv_tf).

Generates one cryptographically secure token per launch, passes that same
`BRFSS_INFERENCE_TOKEN` to both processes via environment variables without
printing or logging it, monitors startup health, and shuts down both
processes cleanly on exit.
=============================================================================
"""

from __future__ import annotations

import os
import secrets
import signal
import subprocess
import sys
import time
from pathlib import Path


def resolve_python_executables(root: Path) -> tuple[Path, Path]:
    """Locate `.venv` and `.venv_tf` Python executables."""
    if os.name == "nt":
        flask_py = root / ".venv" / "Scripts" / "python.exe"
        tf_py = root / ".venv_tf" / "Scripts" / "python.exe"
    else:
        flask_py = root / ".venv" / "bin" / "python"
        tf_py = root / ".venv_tf" / "bin" / "python"
    return flask_py, tf_py


def terminate_process(proc: subprocess.Popen[bytes] | None) -> None:
    """Gracefully terminate a child process, force-killing only if needed."""
    if proc is None or proc.poll() is not None:
        return
    try:
        proc.terminate()
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5)


def _load_dotenv_into_env(env_path: Path, target_env: dict[str, str]) -> None:
    """Load key=value pairs from .env into target_env without overwriting or logging secrets."""
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
            val = val[1:-1]
        if key:
            target_env.setdefault(key, val)


def main() -> int:
    root = Path(__file__).resolve().parent
    flask_py, tf_py = resolve_python_executables(root)

    if not flask_py.exists():
        print(f"ERROR: Flask Python executable not found: {flask_py}", file=sys.stderr)
        return 1
    if not tf_py.exists():
        print(f"ERROR: TensorFlow Python executable not found: {tf_py}", file=sys.stderr)
        return 1

    # Generate one shared secret per launch; never print or log it.
    shared_token = secrets.token_urlsafe(32)
    child_env = os.environ.copy()
    _load_dotenv_into_env(root / ".env", child_env)
    child_env["BRFSS_INFERENCE_TOKEN"] = shared_token
    child_env["BRFSS_INFERENCE_URL"] = "http://127.0.0.1:5051/internal/predict"
    child_env["FLASK_ENV"] = "development"
    child_env["PYTHONUNBUFFERED"] = "1"

    tf_proc: subprocess.Popen[bytes] | None = None
    flask_proc: subprocess.Popen[bytes] | None = None

    def _handle_signal(_signum: int, _frame: object) -> None:
        raise KeyboardInterrupt

    signal.signal(signal.SIGINT, _handle_signal)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _handle_signal)
    if hasattr(signal, "SIGBREAK"):
        signal.signal(signal.SIGBREAK, _handle_signal)

    try:
        print("Starting isolated BRFSS TensorFlow inference service (.venv_tf) on 127.0.0.1:5051...")
        tf_proc = subprocess.Popen(
            [str(tf_py), "-m", "services.brfss_inference_service"],
            cwd=str(root),
            env=child_env,
        )

        # Brief startup check to catch immediate failure (e.g., missing model/token)
        time.sleep(1.5)
        if tf_proc.poll() is not None:
            print(f"ERROR: Inference service exited prematurely with code {tf_proc.returncode}.", file=sys.stderr)
            return 1

        print("Starting Flask application (.venv) on http://127.0.0.1:5000/ (reloader disabled)...")
        flask_proc = subprocess.Popen(
            [
                str(flask_py),
                "-m",
                "flask",
                "--app",
                "app",
                "run",
                "--host",
                "127.0.0.1",
                "--port",
                "5000",
                "--no-reload",
            ],
            cwd=str(root),
            env=child_env,
        )

        while True:
            if tf_proc.poll() is not None:
                print(f"ERROR: Inference service stopped unexpectedly (code {tf_proc.returncode}).", file=sys.stderr)
                return 1
            if flask_proc.poll() is not None:
                print(f"ERROR: Flask application stopped unexpectedly (code {flask_proc.returncode}).", file=sys.stderr)
                return 1
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nShutting down Flask and BRFSS inference service...")
        return 0
    finally:
        terminate_process(flask_proc)
        terminate_process(tf_proc)


if __name__ == "__main__":
    raise SystemExit(main())
