#!/bin/bash
# Zoovita prototype: double-click on macOS, or run ./start.command on Linux.
# Sets up Python, loads the demo marketplace once, and opens the browser.
cd "$(dirname "$0")" || exit 1
PY=python3
command -v $PY >/dev/null 2>&1 || { echo "Python 3.10 or newer is needed: https://www.python.org/downloads/"; read -r -p "Press Enter to close"; exit 1; }
if [ ! -d .venv ]; then
  echo "First run: setting up (about a minute)..."
  $PY -m venv .venv || exit 1
fi
source .venv/bin/activate
pip install -q --disable-pip-version-check -r requirements.txt || exit 1
python manage.py migrate -v 0 || exit 1
python manage.py seed_demo
python manage.py run_daily_jobs >/dev/null
URL="http://127.0.0.1:8000/"
echo
echo "Zoovita is running:"
echo "  Buyer website and app:  $URL"
echo "  Seller centre:          ${URL}seller/"
echo "  Admin console:          ${URL}console/"
echo "Demo password for every account: Zoovita2026demo. Close this window to stop."
( sleep 2; (command -v open >/dev/null && open "$URL") || (command -v xdg-open >/dev/null && xdg-open "$URL") ) >/dev/null 2>&1 &
python manage.py runserver 127.0.0.1:8000
