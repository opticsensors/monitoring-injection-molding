@echo off
rem Herramienta TEMPORAL de pruebas de presion Engel -> DAQ.
rem Cerrad antes la aplicacion de monitorizacion (el DAQ solo admite un programa).
py -3.11 "%~dp0pruebas_presion.py" %*
if errorlevel 1 pause
