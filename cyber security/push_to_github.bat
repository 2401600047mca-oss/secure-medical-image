@echo off
echo Preparing to push project to GitHub...
echo Repository: https://github.com/2401600047mca-oss/secure-medical-image.git
echo.

:: Check if git is installed
where git >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Git is not installed or not in your PATH.
    echo Please install Git from https://git-scm.com/ and try again.
    pause
    exit /b
)

:: Initialize Git if not already
if not exist .git (
    echo Initializing Git repository...
    git init
)

:: Add remote if not already
git remote get-url origin >nul 2>nul
if %errorlevel% neq 0 (
    echo Adding remote origin...
    git remote add origin https://github.com/2401600047mca-oss/secure-medical-image.git
)

:: Add files
echo Adding files...
git add .

:: Commit
echo Committing changes...
git commit -m "Finalize project: Secure Medical Image Storage System"

:: Push
echo.
echo Pushing to GitHub (you may be prompted for credentials)...
git branch -M main
git push -u origin main

echo.
echo Operation Complete!
pause
