@echo off
setlocal
cd /d "%~dp0"
set PYTHONPATH=backend
echo VolunteerRoute: http://127.0.0.1:8000
echo Open this address after the server starts.
py -3 -m app.http
if errorlevel 1 pause
