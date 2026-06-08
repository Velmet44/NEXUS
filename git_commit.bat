@echo off
setlocal

cd /d "%~dp0"

where git >nul 2>nul
if errorlevel 1 (
    echo Git was not found on PATH.
    exit /b 1
)

set "MESSAGE=%~1"
if "%MESSAGE%"=="" set "MESSAGE=Add NEXUS prototype"

git rev-parse --is-inside-work-tree >nul 2>nul
if errorlevel 1 (
    echo This folder is not a git repository.
    exit /b 1
)

git remote get-url origin >nul 2>nul
if errorlevel 1 (
    echo No origin remote is configured.
    echo Add one with: git remote add origin https://github.com/USER/REPO.git
    exit /b 1
)

for /f "delims=" %%B in ('git branch --show-current') do set "BRANCH=%%B"
if "%BRANCH%"=="" (
    echo Could not determine current branch.
    exit /b 1
)

echo Staging NEXUS source, docs, config examples, and helper scripts...
git add ^
    .gitignore ^
    .env.example ^
    README.md ^
    SPEC.md ^
    build_exe.bat ^
    git_commit.bat ^
    config.example.json ^
    main.py ^
    requirements.txt ^
    nexus

if errorlevel 1 exit /b 1

git diff --cached --quiet
if not errorlevel 1 (
    echo Nothing staged to commit.
    exit /b 0
)

echo Creating commit: %MESSAGE%
git commit -m "%MESSAGE%"
if errorlevel 1 exit /b 1

echo Pushing %BRANCH% to origin...
git push -u origin %BRANCH%
if errorlevel 1 exit /b 1

echo Done.
