@echo off
setlocal
set "PGBIN=%USERPROFILE%\pgsql\bin"
set "PGDATA=%USERPROFILE%\pgdata-tomchi"

"%PGBIN%\pg_ctl.exe" -D "%PGDATA%" stop -m fast
