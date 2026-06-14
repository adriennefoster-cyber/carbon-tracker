# 🌍 Sustainability Carbon Footprint Tracker
# Carbon Tracker — Local Dev Notes

Local web app URL (development): http://127.0.0.1:5000

Quick start

1. Activate the project's virtual environment:

```bash
source .venv/bin/activate
```

2. Install dependencies (if not already done):

```bash
pip install -r requirements.txt
```

3. Run the web app:

```bash
python web.py
```

Open your browser to http://127.0.0.1:5000

VS Code

- A launch configuration has been added at `.vscode/launch.json` for running `web.py` or the CLI `tracker.py` directly from the editor.

Notes

- The local URL and run instructions are also recorded in the repository memory at `/memories/repo/dev-server.md` for quick reference.

Quick start scripts

- `scripts/start_server.sh`: run this from the project to activate the venv (if present) and start the web server.
- `scripts/start_server.command`: macOS double-clickable script that opens Terminal and runs the server.

Make them executable if needed:

```bash
chmod +x scripts/start_server.sh scripts/start_server.command
```

Then double-click `scripts/start_server.command` (macOS) or run `./scripts/start_server.sh`.

A lightweight Python command-line utility designed to estimate weekly carbon emissions based on transportation, electricity, and waste metrics.

## 🚀 Features
- Input validation to handle typos safely.
- Real-time conversion into kilograms of CO2.
- Tailored feedback based on total environmental impact.

## 🛠️ Setup & Usage
Ensure you have Python installed on your Mac, then run:
```bash
python3 tracker.py