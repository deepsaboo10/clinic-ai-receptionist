@echo off
cd /d "%~dp0"
if not exist venv\Scripts\python.exe (
  echo Creating virtual environment...
  python -m venv venv
)
echo Installing libraries (first time takes a minute)...
venv\Scripts\python -m pip install -q -r requirements.txt
if not exist .env copy .env.example .env >nul
start "" cmd /c "timeout /t 5 >nul & start http://127.0.0.1:8000"
echo.
echo Server starting. Your browser will open http://127.0.0.1:8000
echo Keep this window open. Close it to stop the server.
echo.
venv\Scripts\python -m uvicorn main:app --reload
pause
