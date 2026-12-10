@echo off
chcp 65001 >nul
set PYTHONPATH=%~dp0mcp_server\libs
set PYTHONUTF8=1
"C:\Program Files\QGIS 3.44.15\apps\Python312\python.exe" -X utf8 -m uvicorn app:app --app-dir "%~dp0ui" --port 8000
pause
