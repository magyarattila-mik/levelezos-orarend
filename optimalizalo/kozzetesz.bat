@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title Levelezős órarend - közzétételi csomag
set PYTHONUTF8=1
set "VENV=%LOCALAPPDATA%\levelezos_orarend\venv"

set "PY="
py -3 -c "" >nul 2>nul && set "PY=py -3"
if not defined PY (python -c "" >nul 2>nul && set "PY=python")
if not defined PY if exist "%VENV%\Scripts\python.exe" set PY="%VENV%\Scripts\python.exe"
if not defined PY (
  echo Nem találok Python-telepítést ezen a gépen.
  echo Indítsd el ebben a mappában a telepit.bat fájlt: az mindent feltesz, ami a futtatáshoz kell. Utána indítsd újra ezt a fájlt.
  pause
  exit /b 1
)

if not exist "%VENV%\Scripts\python.exe" (
  echo Első indítás: a szükséges csomagok telepítése ^(OR-Tools, openpyxl, reportlab^). Ez internetkapcsolatot igényel, és egy-két percig tart.
  %PY% -m venv "%VENV%" || goto hiba
  "%VENV%\Scripts\python.exe" -m pip install --quiet --upgrade pip
  "%VENV%\Scripts\python.exe" -m pip install --quiet ortools openpyxl reportlab || goto hiba
)

rem A PDF-ekhez a reportlab csomag kell; a korábban telepített környezetből még hiányozhat.
"%VENV%\Scripts\python.exe" -c "import reportlab" >nul 2>nul || (
  echo A PDF-készítéshez szükséges csomag telepítése ^(reportlab^)...
  "%VENV%\Scripts\python.exe" -m pip install --quiet reportlab || echo A reportlab telepítése nem sikerült: az Excel-fájlok elkészülnek, a PDF-ek nem.
)

rem Paraméter nélkül a legfrissebb órarendből dolgozik (böngészőből mentett orarend-kozzetetel.json vagy a legutóbbi futás).
rem Egy fájl vagy eredménymappa ráhúzható erre az indítóra; a "minta" szó a kitalált adatokkal készít csomagot.
set "ARG="
if /i "%~1"=="minta" (set "ARG=--minta") else if not "%~1"=="" set ARG=--forras "%~1"
"%VENV%\Scripts\python.exe" program\kozzetesz.py %ARG%
echo.
pause
exit /b 0

:hiba
echo.
echo A telepítés nem sikerült. Ellenőrizd az internetkapcsolatot, majd próbáld újra.
echo Ha a hiba megmarad, töröld ezt a mappát, és indítsd újra: %VENV%
pause
exit /b 1
