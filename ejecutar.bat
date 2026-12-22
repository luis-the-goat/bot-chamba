@echo off
REM Ejecuta el bot de chamba (para el Programador de tareas de Windows)
cd /d "%~dp0"
if not exist data mkdir data
".venv\Scripts\python.exe" main.py >> data\ultimo_log.txt 2>&1
