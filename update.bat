@echo off
REM Updates ArmLawDesk from GitHub without touching your local memos, briefs, or library.
cd /d "%~dp0" || exit /b 1
git pull --ff-only
echo.
echo ArmLawDesk is up to date.
pause
