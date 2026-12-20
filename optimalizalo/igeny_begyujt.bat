@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title Levelezős órarend - oktatói igények begyűjtése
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
  echo Első indítás: a szükséges csomagok telepítése ^(OR-Tools, openpyxl^). Ez internetkapcsolatot igényel, és egy-két percig tart.
  %PY% -m venv "%VENV%" || goto hiba
  "%VENV%\Scripts\python.exe" -m pip install --quiet --upgrade pip
  "%VENV%\Scripts\python.exe" -m pip install --quiet ortools openpyxl || goto hiba
)

if not exist "felev_adatok.xlsx" (
  echo Nem találom a felev_adatok.xlsx munkafüzetet ebben a mappában.
  echo Kiindulásnak másold ide a minta\felev_adatok_minta.xlsx fájlt felev_adatok.xlsx néven, és írd át a saját féléved adataira.
  pause
  exit /b 1
)
if not exist "igenyek\valaszok" mkdir "igenyek\valaszok"
"%VENV%\Scripts\python.exe" program\igeny.py begyujt igenyek\valaszok felev_adatok.xlsx
set "KOD=%errorlevel%"
echo.
if "%KOD%"=="0" echo Ha minden oktató válaszolt, a betolt.bat elkészíti az új adatkészletet és az első órarendet.
pause
exit /b %KOD%

:hiba
echo.
echo A telepítés nem sikerült. Ellenőrizd az internetkapcsolatot, majd próbáld újra.
echo Ha a hiba megmarad, töröld ezt a mappát, és indítsd újra: %VENV%
pause
exit /b 1
