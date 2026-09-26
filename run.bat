@echo off
echo ========================================================
echo   Starting Emotion Recommendation System...
echo ========================================================
cd /d "%~dp0"
echo Starting Django Development Server on http://127.0.0.1:8000
echo Open your browser and navigate to: http://127.0.0.1:8000
echo ========================================================
"%~dp0venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8000
pause
