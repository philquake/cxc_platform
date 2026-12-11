@echo off
rem Marks waiting worded answers with the local Ollama. Extra arguments pass through, e.g. --dry-run --limit 3
rem The live database address is the first line of .env.live (git-ignored). Without it this uses the local .env database.
if exist "%~dp0.env.live" set /p DATABASE_URL=<"%~dp0.env.live"
"%~dp0.venv\Scripts\python.exe" "%~dp0manage.py" mark_with_ollama %*
if "%~1"=="" pause
