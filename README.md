# Hermes Desktop UI

A clean, dark-themed desktop dashboard for [Hermes](https://github.com/SSYY14/hermes) — the AI agent CLI.

Launches the Hermes backend, injects a session token, and opens a borderless desktop window via Edge/Chrome app mode — no browser chrome, just the dashboard.

## Features

- **Dark GitHub-style UI** — Single-page dashboard with sidebar navigation
- **Desktop app-mode window** — No URL bar, tabs, or browser distractions
- **Auto-launch** — Starts Hermes backend, fetches the session token, serves the UI
- **Fallback browser mode** — Works in any browser when app-mode isn't available

## Quick Start

```bash
# Install dependencies (stdlib only — no extra packages needed)
pip install -r requirements.txt

# Launch (starts Hermes + opens desktop window)
python launcher.py
```

Or double-click `run.bat` on Windows.

### Options

```
python launcher.py --no-server   # UI only (Hermes already running)
python launcher.py --browser     # Open in default browser
python launcher.py --port 9119   # Custom Hermes port
```

## How It Works

1. `launcher.py` starts `hermes_cli dashboard` on port 9119
2. Fetches the session token from the Hermes web interface
3. Injects the token and port into `index.html`
4. Serves the templated HTML on a local HTTP server
5. Opens Edge/Chrome in `--app` mode (borderless window)

## Files

| File | Purpose |
|------|---------|
| `index.html` | Dashboard UI (vanilla HTML/CSS/JS) |
| `launcher.py` | Python launcher — starts Hermes, serves UI, opens window |
| `run.bat` | Windows double-click launcher |
| `requirements.txt` | Python deps (stdlib only) |

## Requirements

- Python 3.8+
- [Hermes Agent](https://github.com/SSYY14/hermes) installed (`hermes_cli`)
- Windows: Edge or Chrome for app-mode desktop window
