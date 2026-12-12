@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel% equ 0 (
  py -3 iniciar.py %*
  goto fin
)
where python >nul 2>nul
if %errorlevel% equ 0 (
  python iniciar.py %*
  goto fin
)
echo Instala Python 3.11 o posterior desde https://www.python.org/downloads/
echo Marca Add Python to PATH durante la instalacion.
:fin
pause
