@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
echo ================================================================
echo   RADICAL CHIK - ATUALIZAR PRODUTOS E PRECOS DO SITE
echo ================================================================
echo.
echo  1 = SIMULAR (mostra o que vai mudar, nao grava nada)
echo  2 = APLICAR (grava produtos.csv e atualiza o site)
echo.
set /p OPC=Escolha 1 ou 2 e tecle ENTER:
set ARG=--simular
if "%OPC%"=="2" set ARG=
where py >nul 2>nul
if %errorlevel%==0 (py ferramentas\atualizar_catalogo.py %ARG%) else (python ferramentas\atualizar_catalogo.py %ARG%)
echo.
echo Confira produtos\PENDENCIAS.csv antes de enviar ao GitHub.
pause
