@echo off
chcp 65001 >nul
rem If your QGIS is installed elsewhere, change this line only:
set QPY=C:\Program Files\QGIS 3.44.15\apps\Python312\python.exe
set PYTHONPATH=%~dp0mcp_server\libs
set PYTHONUTF8=1
if not exist "%QPY%" (echo QGIS python not found: %QPY% & echo Edit run_ui.bat & pause & exit /b 1)
echo Open http://127.0.0.1:8000 in your browser
"%QPY%" -X utf8 -m uvicorn app:app --app-dir "%~dp0ui" --port 8000
pause
