"""
Hermes Desktop UI Launcher

Starts Hermes dashboard backend and opens a clean desktop window.
Uses Edge/Chrome app-mode (no URL bar) on Windows, falls back to browser.

Usage:
    python launcher.py              # Start Hermes + UI
    python launcher.py --no-server  # UI only (Hermes already running)
    python launcher.py --browser    # Open in default browser
    python launcher.py --browser --no-server  # Browser with existing Hermes
"""

import http.server
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

UI_DIR = Path(__file__).parent.resolve()
TEMPLATE_PATH = UI_DIR / "index.html"
HERMES_PORT = 9119


def find_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def is_hermes_running(port=HERMES_PORT):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1):
            return True
    except (socket.timeout, ConnectionRefusedError, OSError):
        return False


def fetch_hermes_token(port):
    try:
        req = urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5)
        html = req.read().decode("utf-8", errors="replace")
        m = re.search(r'__HERMES_SESSION_TOKEN__\s*=\s*"([^"]+)"', html)
        return m.group(1) if m else None
    except Exception:
        return None


def start_hermes(port):
    print(f"[launcher] Starting Hermes on port {port}...")
    kwargs = {}
    if sys.platform == "win32":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    proc = subprocess.Popen(
        [sys.executable, "-m", "hermes_cli.main", "dashboard",
         "--tui", "--no-open", "--port", str(port)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        **kwargs,
    )
    for _ in range(60):
        if is_hermes_running(port):
            print(f"[launcher] Hermes ready (port {port})")
            return proc
        time.sleep(0.5)
    print("[launcher] WARNING: Hermes startup timeout")
    return proc


def build_html(port, token):
    """Build the served HTML from template with port + token injected."""
    html = TEMPLATE_PATH.read_text(encoding="utf-8")
    html = html.replace(
        "const BASE = 'http://127.0.0.1:9119';",
        f"const BASE = 'http://127.0.0.1:{port}';"
    )
    if token:
        # Replace any existing token value (first run or subsequent runs)
        html = re.sub(r"let TOKEN = '[^']*';", f"let TOKEN = '{token}';", html)
    return html


def start_ui_server(port, html_bytes):
    """Start HTTP server that serves the injected HTML."""

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(UI_DIR), **kwargs)

        def do_GET(self):
            if self.path == "/" or self.path == "/index.html":
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", len(html_bytes))
                self.end_headers()
                self.wfile.write(html_bytes)
            else:
                super().do_GET()

        def log_message(self, format, *args):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def find_app_browser():
    paths = [
        r"\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
        r"\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe",
        r"\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
        r"\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
    ]
    # Fix drive letter
    drive = os.environ.get("SystemDrive", "C:")
    paths = [drive + p for p in paths]
    for name in ["msedge", "chrome", "chromium"]:
        found = shutil.which(name)
        if found:
            paths.insert(0, found)
    for p in paths:
        if p and os.path.isfile(p):
            return p
    return None


def open_desktop_window(url):
    browser = find_app_browser()
    if browser:
        print(f"[launcher] Desktop window via: {os.path.basename(browser)}")
        subprocess.Popen(
            [browser, f"--app={url}", "--window-size=1100,750"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        return True
    return False


def main():
    import argparse
    p = argparse.ArgumentParser(description="Hermes Desktop UI")
    p.add_argument("--no-server", action="store_true")
    p.add_argument("--port", type=int, default=HERMES_PORT)
    p.add_argument("--browser", action="store_true")
    args = p.parse_args()
    port = args.port

    # === Start Hermes ===
    server_proc = None
    if not args.no_server:
        if is_hermes_running(port):
            print(f"[launcher] Hermes already running on port {port}")
        else:
            server_proc = start_hermes(port)

    # === Fetch token ===
    token = None
    for _ in range(30):
        token = fetch_hermes_token(port)
        if token:
            break
        time.sleep(0.5)
    print(f"[launcher] Token: {'OK' if token else 'FAIL'}")
    if not token and not args.no_server:
        print("[launcher] Retrying with env var...")
        os.environ["HERMES_DASHBOARD_TUI"] = "1"
        for _ in range(15):
            token = fetch_hermes_token(port)
            if token:
                break
            time.sleep(1)
        print(f"[launcher] Token: {'OK' if token else 'FAIL'}")

    # === Build served HTML (template stays untouched) ===
    html_bytes = build_html(port, token).encode("utf-8")

    # === Start UI server ===
    ui_port = find_free_port()
    ui_server = start_ui_server(ui_port, html_bytes)
    url = f"http://127.0.0.1:{ui_port}"
    print(f"[launcher] UI ready: {url}")

    # === Open ===
    if args.browser:
        import webbrowser
        webbrowser.open(url)
        print("[launcher] Running in browser. Close this window or Ctrl+C to quit.")
    elif open_desktop_window(url):
        print("[launcher] Desktop window opened. Close the window or Ctrl+C to quit.")
    else:
        import webbrowser
        webbrowser.open(url)
        print("[launcher] Browser fallback. Ctrl+C to quit.")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass

    # === Cleanup ===
    ui_server.shutdown()
    if server_proc:
        print("[launcher] Stopping Hermes...")
        server_proc.terminate()
        try:
            server_proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server_proc.kill()
    print("[launcher] Done.")


if __name__ == "__main__":
    main()
