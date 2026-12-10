@echo off
rem Makes a full backup of the olive_gis database (needs the postgres admin password; it is asked for, never stored).
set PGBIN=C:\Program Files\PostgreSQL\14\bin
if not exist "%~dp0..\backup" mkdir "%~dp0..\backup"
"%PGBIN%\pg_dump.exe" -h localhost -p 5432 -U postgres -d olive_gis -Fc --no-owner -f "%~dp0..\backup\olive_gis.dump"
if errorlevel 1 (echo FAILED) else (echo Done: backup\olive_gis.dump)
pause
