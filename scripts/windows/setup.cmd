@echo off
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\setup.ps1"
if not "%~1"=="/auto" pause
