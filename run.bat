@echo off
echo Starting Garage Management System...
echo.

set FLASK_ENV=production 

REM Run the application
echo Starting Flask application...
echo.
echo Application will be available at: http://localhost:5000
echo Press Ctrl+C to stop the server
echo.
uv run python app.py

pause
