@echo off
rem Lance le menu de la table cocktail (serveur + navigateur en plein ecran).
cd /d "%~dp0"

rem Mise a jour automatique depuis GitHub (ignoree si git ou internet absents).
where git >nul 2>nul && if exist .git git pull --ff-only --quiet

set PY=python
where py >nul 2>nul && set PY=py -3
%PY% launcher.py %*
if errorlevel 1 pause
