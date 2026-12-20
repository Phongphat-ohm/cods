"""
CODS Auto-Reload Development Runner (Zero Dependencies)
Watches Python and SVG files and automatically restarts the app on save.

Usage:
    python dev.py
"""

import os
import sys
import time
import subprocess
from typing import Dict

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
WATCH_DIRS = ("ui", "services", os.path.join("assets", "icons"))
WATCH_FILES = ("main.py", "constants.py")
WATCH_EXTS = (".py", ".svg")
POLL_INTERVAL = 0.35
DEBOUNCE_SECONDS = 0.25


def scan_mtimes() -> Dict[str, float]:
    """Return {file_path: mtime} for all watched source and icon files."""
    snapshot: Dict[str, float] = {}

    for rel in WATCH_FILES:
        full = os.path.join(ROOT_DIR, rel)
        if os.path.isfile(full):
            try:
                snapshot[full] = os.stat(full).st_mtime
            except OSError:
                pass

    for rel_dir in WATCH_DIRS:
        base = os.path.join(ROOT_DIR, rel_dir)
        if not os.path.isdir(base):
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in dirnames if d != "__pycache__"]
            for fname in filenames:
                if fname.endswith(WATCH_EXTS):
                    full = os.path.join(dirpath, fname)
                    try:
                        snapshot[full] = os.stat(full).st_mtime
                    except OSError:
                        pass
    return snapshot


def start_app() -> subprocess.Popen:
    env = os.environ.copy()
    env["CODS_DEV_MODE"] = "1"
    env["PYTHONUNBUFFERED"] = "1"
    return subprocess.Popen([sys.executable, os.path.join(ROOT_DIR, "main.py")], cwd=ROOT_DIR, env=env)


def stop_app(proc: subprocess.Popen | None):
    if proc is None or proc.poll() is not None:
        return
    try:
        proc.terminate()
        proc.wait(timeout=3.0)
    except subprocess.TimeoutExpired:
        proc.kill()
        try:
            proc.wait(timeout=2.0)
        except Exception:
            pass
    except Exception:
        pass


def main():
    print("[CODS DEV] Starting auto-reload watcher (Ctrl+C to stop)...")
    print("[CODS DEV] Watching: main.py, constants.py, ui/, services/, assets/icons/")

    last_snapshot = scan_mtimes()
    proc = start_app()
    pending_reload_at: float | None = None
    changed_file: str = ""

    try:
        while True:
            time.sleep(POLL_INTERVAL)
            current = scan_mtimes()

            if current != last_snapshot:
                # Identify a changed file for clear console feedback
                for path, mtime in current.items():
                    if last_snapshot.get(path) != mtime:
                        changed_file = os.path.relpath(path, ROOT_DIR)
                        break
                else:
                    for path in last_snapshot:
                        if path not in current:
                            changed_file = os.path.relpath(path, ROOT_DIR)
                            break
                last_snapshot = current
                pending_reload_at = time.monotonic() + DEBOUNCE_SECONDS

            if pending_reload_at is not None and time.monotonic() >= pending_reload_at:
                pending_reload_at = None
                print(f"\n[CODS DEV] Change detected ({changed_file}) -> restarting...")
                stop_app(proc)
                proc = start_app()

            if proc.poll() is not None and pending_reload_at is None:
                code = proc.returncode
                print(f"[CODS DEV] App exited (code={code}). Waiting for file change to restart...")
                while True:
                    time.sleep(POLL_INTERVAL)
                    current = scan_mtimes()
                    if current != last_snapshot:
                        last_snapshot = current
                        print("\n[CODS DEV] Change detected -> restarting...")
                        proc = start_app()
                        break
    except KeyboardInterrupt:
        print("\n[CODS DEV] Stopping...")
        stop_app(proc)
        print("[CODS DEV] Done.")


if __name__ == "__main__":
    main()
