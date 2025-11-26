@echo off
echo Starting Garage Management System with uv...
echo.

REM Sync dependencies with uv (creates venv automatically)
echo Syncing dependencies...
uv sync
echo.

REM Run the application with uv
echo Starting Flask application...
echo.
echo Application will be available at: http://localhost:5000
echo Press Ctrl+C to stop the server
echo.
uv run python app.py

pause
