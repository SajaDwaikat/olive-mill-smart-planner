@echo off
rem Restores backup\olive_gis.dump into a new local database olive_gis, then creates the two roles.
rem You will be asked for the postgres admin password several times, and to choose passwords for the 2 new roles.
set PGBIN=C:\Program Files\PostgreSQL\14\bin
if not exist "%~dp0..\backup\olive_gis.dump" (echo Put olive_gis.dump inside the backup folder first & pause & exit /b 1)
"%PGBIN%\createdb.exe" -h localhost -U postgres olive_gis
"%PGBIN%\psql.exe" -h localhost -U postgres -d olive_gis -c "CREATE EXTENSION IF NOT EXISTS postgis;"
"%PGBIN%\pg_restore.exe" -h localhost -U postgres -d olive_gis --no-owner "%~dp0..\backup\olive_gis.dump"
set /p RO_PW=Choose a password for the read-only role olive_ro: 
set /p RW_PW=Choose a password for the RAG writer role olive_rag_w: 
"%PGBIN%\psql.exe" -h localhost -U postgres -d olive_gis -v ro_pw=%RO_PW% -v rw_pw=%RW_PW% -f "%~dp0create_roles.sql"
echo.
echo Now copy mcp_server\.env.example to mcp_server\.env (olive_ro + its password) and to mcp_server\.env.rag (olive_rag_w + its password).
pause
