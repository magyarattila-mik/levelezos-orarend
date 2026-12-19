@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title Levelezős órarend - frissítés a legújabb kiadásra
set PYTHONUTF8=1

set "PY="
py -3 -c "" >nul 2>nul && set "PY=py -3"
if not defined PY (python -c "" >nul 2>nul && set "PY=python")
if not defined PY (
  echo Nem találok Python-telepítést ezen a gépen.
  echo Telepítsd a https://www.python.org/downloads/ oldalról ^(a telepítőben pipáld be: "Add python.exe to PATH"^), majd indítsd újra ezt a fájlt.
  pause
  exit /b 1
)

rem A program a futás közben ezt a fájlt is lecseréli. A parancsértelmező az alábbi sort egyben olvassa be, ezért a csere után már nem olvas a fájlból.
%PY% program\frissit.py %* & echo. & pause & exit /b
