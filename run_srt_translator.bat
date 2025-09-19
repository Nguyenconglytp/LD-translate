@echo off
title SRT Translator Pro
echo ================================
echo  SRT TRANSLATOR PRO
echo ================================
echo.
echo Checking Python installation...

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python from https://python.org
    pause
    exit /b 1
)

echo Python found!
echo.
echo Installing required packages...
echo.

pip install "openai>=0.28.0" --upgrade >nul 2>&1
if %errorlevel% neq 0 (
    echo Warning: Failed to install/upgrade openai package
    echo Trying without upgrade...
    pip install openai >nul 2>&1
)

echo.
echo Starting SRT Translator...
echo.

if not exist "srt_translator.py" (
    echo ERROR: File srt_translator.py not found!
    echo Please make sure srt_translator.py is in the same folder as this .bat file
    pause
    exit /b 1
)

python srt_translator.py

if %errorlevel% neq 0 (
    echo.
    echo ERROR: Application exited with error code %errorlevel%
    echo.
    echo Trying to run with more verbose output...
    python -v srt_translator.py
    pause
    exit /b 1
)

echo.
echo Application closed normally.
pause