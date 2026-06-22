@echo off
title Digital Image Processing RAG Study Buddy Launcher
echo ===================================================
echo   Launching Digital Image Processing RAG Agent...
echo ===================================================
python run.py
if %ERRORLEVEL% neq 0 (
    echo.
    echo Launch failed. Make sure Python is in your PATH.
    echo Current PATH settings:
    echo %PATH%
    pause
)
