@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\uvicorn.exe" (
    echo [ERROR] Virtual environment not found at ".venv\Scripts\uvicorn.exe".
    pause
    exit /b 1
)

echo Opening project in VS Code...
where code >nul 2>&1
if %errorlevel%==0 (
    start "" code "%~dp0"
) else (
    echo [WARN] "code" command not found in PATH. Skipping VS Code launch.
)

echo Starting server at http://127.0.0.1:8000 ...
start "" cmd /c "timeout /t 2 /nobreak >nul && start http://127.0.0.1:8000"

".venv\Scripts\uvicorn.exe" main:app --host 127.0.0.1 --port 8000

pause
