@echo off
setlocal
cd /d "%~dp0"
start "" "http://127.0.0.1:8000/"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -m http.server 8000 --bind 127.0.0.1 --directory web
) else (
    python -m http.server 8000 --bind 127.0.0.1 --directory web
)
endlocal
