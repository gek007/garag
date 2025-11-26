@echo off
echo Saving all Copilot changes to Git repository...
echo.

REM Add all changes
git add .

REM Commit with descriptive message
git commit -m "UI improvements and feature updates by GitHub Copilot"

REM Push to remote repository
git push

echo.
echo All Copilot changes have been saved and pushed to GitHub!
pause
