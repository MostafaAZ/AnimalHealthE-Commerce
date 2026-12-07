@echo off
rem Zoovita prototype: double-click to run on Windows.
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
if not exist .venv (
  echo First run: setting up, about a minute...
  %PY% -m venv .venv || goto :fail
)
call .venv\Scripts\activate.bat
pip install -q --disable-pip-version-check -r requirements.txt || goto :fail
python manage.py migrate -v 0 || goto :fail
python manage.py seed_demo
python manage.py run_daily_jobs >nul
echo.
echo Zoovita is running:
echo   Buyer website and app:  http://127.0.0.1:8000/
echo   Seller centre:          http://127.0.0.1:8000/seller/
echo   Admin console:          http://127.0.0.1:8000/console/
echo Demo password for every account: Zoovita2026demo. Close this window to stop.
start "" http://127.0.0.1:8000/
python manage.py runserver 127.0.0.1:8000
goto :eof
:fail
echo Setup failed. Install Python 3.10 or newer from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
pause
