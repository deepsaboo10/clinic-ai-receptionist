@echo off
cd /d "%~dp0"
echo Running tests before upload...
venv\Scripts\python -m pytest -q
if errorlevel 1 (
  echo Tests failed. Fix them before uploading.
  pause
  exit /b 1
)
if not exist .git (
  git init
  git branch -M main
  set /p REPO=Paste your GitHub repository link and press Enter: 
)
if defined REPO git remote add origin %REPO%
git add .
set /p MSG=Describe this update (for example: Faster replies with Groq): 
if "%MSG%"=="" set MSG=Update project
git commit -m "%MSG%"
git push -u origin main
pause
