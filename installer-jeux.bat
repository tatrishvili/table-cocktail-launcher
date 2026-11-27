@echo off
rem Telecharge les jeux qui ne sont pas encore installes (champ "download" de info.json).
rem   installer-jeux.bat           jeux manquants
rem   installer-jeux.bat --update  re-telecharge tous les jeux (nouvelle version)
cd /d "%~dp0"
set PY=python
where py >nul 2>nul && set PY=py -3
%PY% launcher.py --install %*
pause
