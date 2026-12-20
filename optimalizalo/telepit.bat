@echo off
chcp 65001 >nul
setlocal EnableExtensions
title Levelezős órarend - telepítés
set PYTHONUTF8=1

rem Telepítő üres gépre. Dupla kattintással indítható, rendszergazdai jog nem kell hozzá.
rem   1. letölti a program legújabb kiadását, és kibontja (alapértelmezés: Dokumentumok\levelezos_orarend\helyi_optimalizalo);
rem   2. ha a gépen nincs Python, saját példányt tölt le a felhasználó mappájába (a gép többi részéhez nem nyúl);
rem   3. feltelepíti a szükséges csomagokat, és parancsikont tesz az asztalra.
rem Meglévő telepítést és adatot soha nem ír felül. A program mappájából indítva csak a 2-3. lépést végzi el (javítás).
rem   telepit.bat "D:\valahol"      más helyre telepít
rem Tesztekhez: ORAREND_TELEPITO_ZIP (helyi csomag letöltés helyett), ORAREND_TELEPITO_SAJAT_PYTHON (a gép Pythonját nem használja),
rem             ORAREND_NEM_NYIT (nem kérdez és nem nyit ablakot).

set "REPO=magyarattila-mik/levelezos-orarend"
set "ALAP=%LOCALAPPDATA%\levelezos_orarend"
set "VENV=%ALAP%\venv"
set "CURL=%SystemRoot%\System32\curl.exe"
set "TAR=%SystemRoot%\System32\tar.exe"
set "ITT=%~dp0"
if "%ITT:~-1%"=="\" set "ITT=%ITT:~0,-1%"

echo.
echo   Levelezős órarend - telepítés
echo   =============================
echo.
if not exist "%CURL%" goto hiba_windows
if not exist "%TAR%" goto hiba_windows

rem ---------- 1. a program mappája
if exist "%ITT%\program\run.py" set "CSOMAG=%ITT%"
if defined CSOMAG echo A program már itt van: %CSOMAG%
if defined CSOMAG goto kornyezet

set "CEL=%~1"
if defined CEL goto cel_megvan
for /f "usebackq delims=" %%D in (`powershell -NoProfile -Command "[Environment]::GetFolderPath('MyDocuments')"`) do set "CEL=%%D\levelezos_orarend"
if not defined CEL set "CEL=%USERPROFILE%\Documents\levelezos_orarend"
echo A program ebbe a mappába kerül:
echo     %CEL%\helyi_optimalizalo
echo.
set "MAS="
if not defined ORAREND_NEM_NYIT set /p "MAS=Ha jó így, nyomj Entert. Ha máshová kéred, írd be a mappát, majd Enter: "
if defined MAS set "MAS=%MAS:"=%"
if defined MAS set "CEL=%MAS%"
:cel_megvan
set "CSOMAG=%CEL%\helyi_optimalizalo"
if exist "%CSOMAG%\program\run.py" goto mar_van
if exist "%CSOMAG%\" goto hiba_foglalt
if not exist "%CEL%\" mkdir "%CEL%"
if not exist "%CEL%\" goto hiba_mappa

set "ZIP=%TEMP%\levelezos_orarend_telepito.zip"
if exist "%ZIP%" del /q "%ZIP%"
if defined ORAREND_TELEPITO_ZIP goto helyi_zip
echo [1/4] A program letöltése...
"%CURL%" -L --fail --silent --show-error --retry 2 -o "%ZIP%" "https://github.com/%REPO%/releases/latest/download/helyi_optimalizalo.zip"
if errorlevel 1 goto hiba_letoltes
goto kibont
:helyi_zip
echo [1/4] A program másolása: %ORAREND_TELEPITO_ZIP%
copy /y "%ORAREND_TELEPITO_ZIP%" "%ZIP%" >nul
if errorlevel 1 goto hiba_letoltes
:kibont
"%TAR%" -xf "%ZIP%" -C "%CEL%"
if errorlevel 1 goto hiba_kibontas
del /q "%ZIP%" >nul 2>nul
if not exist "%CSOMAG%\program\run.py" goto hiba_kibontas
echo       Kész: %CSOMAG%
goto kornyezet

:mar_van
echo Ebben a mappában már van telepített program, ezt nem írom felül:
echo     %CSOMAG%
echo Újabb változatra a mappában lévő frissit.bat fájllal lehet frissíteni.
echo Most csak azt ellenőrzöm, hogy minden megvan-e a futtatáshoz.

rem ---------- 2. Python és a csomagok
:kornyezet
echo.
if not exist "%VENV%\Scripts\python.exe" goto python_keres
"%VENV%\Scripts\python.exe" -c "import ortools, openpyxl, reportlab" >nul 2>nul
if not errorlevel 1 echo [2/4] A futtatókörnyezet már megvan.
if not errorlevel 1 echo [3/4] A szükséges csomagok már megvannak.
if not errorlevel 1 goto parancsikon
"%VENV%\Scripts\python.exe" -c "" >nul 2>nul
if not errorlevel 1 echo [2/4] A futtatókörnyezet már megvan.
if not errorlevel 1 goto csomagok
echo A korábbi futtatókörnyezet sérült, újat készítek.
rmdir /s /q "%VENV%"

:python_keres
if not exist "%ALAP%\" mkdir "%ALAP%"
set "PY="
if defined ORAREND_TELEPITO_SAJAT_PYTHON goto sajat_python
py -3 -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>nul && set "PY=py -3"
if not defined PY python -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>nul && set "PY=python"
if not defined PY goto sajat_python
echo [2/4] A gépen van Python, azt használom.
%PY% -m venv "%VENV%"
if not errorlevel 1 goto csomagok
echo       A gép Pythonjával nem sikerült, saját példányt töltök le.
if exist "%VENV%\" rmdir /s /q "%VENV%"

:sajat_python
echo [2/4] A gépen nincs Python: saját példány letöltése a felhasználói mappádba. Ez egy-két percig tart.
if not exist "%ALAP%\uv\" mkdir "%ALAP%\uv"
set "UVZIP=%TEMP%\levelezos_orarend_uv.zip"
"%CURL%" -L --fail --silent --show-error --retry 2 -o "%UVZIP%" "https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-pc-windows-msvc.zip"
if errorlevel 1 goto hiba_python
"%TAR%" -xf "%UVZIP%" -C "%ALAP%\uv"
if errorlevel 1 goto hiba_python
del /q "%UVZIP%" >nul 2>nul
set "UV="
for /r "%ALAP%\uv" %%F in (uv.exe) do if exist "%%F" set "UV=%%F"
if not defined UV goto hiba_python
set "UV_PYTHON_INSTALL_DIR=%ALAP%\python"
"%UV%" venv --quiet --seed --python 3.12 --python-preference only-managed "%VENV%"
if errorlevel 1 goto hiba_python
if not exist "%VENV%\Scripts\python.exe" goto hiba_python

:csomagok
echo [3/4] A szükséges csomagok telepítése. Ez egy-két percig tart.
"%VENV%\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check ortools openpyxl reportlab
if errorlevel 1 goto hiba_csomag
"%VENV%\Scripts\python.exe" -c "import ortools, openpyxl, reportlab"
if errorlevel 1 goto hiba_csomag

rem ---------- 3. parancsikon az asztalra
:parancsikon
echo [4/4] Parancsikon az asztalra.
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([IO.Path]::Combine([Environment]::GetFolderPath('Desktop'),'Levelezos orarend.lnk')); $s.TargetPath=(Join-Path $env:CSOMAG 'orarend.bat'); $s.WorkingDirectory=$env:CSOMAG; $s.IconLocation=(Join-Path $env:CSOMAG 'program\orarend.ico'); $s.Description='Levelezos orarend - megnyitas a bongeszoben'; $s.Save()" >nul 2>nul
if errorlevel 1 echo       A parancsikon nem készült el; a program ettől még használható, a mappája: %CSOMAG%

echo.
echo   A telepítés kész.
echo.
echo   A program mappája:  %CSOMAG%
echo   Az asztalon a "Levelezos orarend" parancsikon az orarend.bat fájlt indítja: megnyitja az órarendet a böngészőben,
echo   és amíg az ablaka nyitva van, a böngészőből indítható a teljes optimalizálás.
echo.
echo   Kipróbálás kitalált adatokkal:   minta_futtat.bat
echo   Saját félév:                     az OLVASSEL.txt "Új félév" része, vagy másold be a meglévő adatokat
echo                                    (adatok mappa, felev_adatok.xlsx, beallitasok mappa)
echo   Frissítés később:                frissit.bat
echo.
if not defined ORAREND_NEM_NYIT start "" explorer "%CSOMAG%"
pause
exit /b 0

:hiba_windows
echo Ez a telepítő Windows 10 vagy újabb rendszeren működik (a rendszer saját curl és tar programját használja).
goto hiba_vege
:hiba_foglalt
echo Ez a mappa már létezik, de nem a program van benne, ezért nem nyúlok hozzá:
echo     %CSOMAG%
echo Nevezd át vagy töröld, vagy indítsd újra a telepítőt, és adj meg másik helyet.
goto hiba_vege
:hiba_mappa
echo Nem tudtam létrehozni a mappát: %CEL%
goto hiba_vege
:hiba_letoltes
echo A program letöltése nem sikerült. Ellenőrizd az internetkapcsolatot, és indítsd újra a telepítőt.
echo Ha a hálózat nem engedi el a github.com oldalt, kérd el a helyi_optimalizalo.zip fájlt, és bontsd ki kézzel.
goto hiba_vege
:hiba_kibontas
echo A letöltött csomag kibontása nem sikerült. Indítsd újra a telepítőt.
goto hiba_vege
:hiba_python
echo A Python letöltése nem sikerült. Ellenőrizd az internetkapcsolatot, és indítsd újra a telepítőt.
echo Ha a hiba megmarad: telepítsd a Pythont a https://www.python.org/downloads/ oldalról
echo (a telepítőben pipáld be: "Add python.exe to PATH"), majd indítsd újra ezt a fájlt.
goto hiba_vege
:hiba_csomag
echo A csomagok telepítése nem sikerült. Ellenőrizd az internetkapcsolatot, és indítsd újra a telepítőt.
echo Ha a hiba megmarad, töröld ezt a mappát, és indítsd újra: %VENV%
goto hiba_vege
:hiba_vege
echo.
echo   A telepítés NEM fejeződött be. Újraindítható, ott folytatja, ahol elakadt.
echo.
pause
exit /b 1
