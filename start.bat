@echo off
rem Startet das Pruefwerkzeug per Doppelklick (Windows)
cd /d %~dp0
call .venv\Scripts\activate.bat
python -m src.app
pause
