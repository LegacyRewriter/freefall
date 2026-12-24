@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo  Ekram_AI_Brain - Systems-Echo-Structure (Local-First Edition)
echo ============================================================

where py >nul 2>nul
if %errorlevel%==0 (
    py -3 cli.py serve --host 127.0.0.1 --port 8787 --open-browser
    goto :done
)

where python >nul 2>nul
if %errorlevel%==0 (
    python cli.py serve --host 127.0.0.1 --port 8787 --open-browser
    goto :done
)

echo [ERROR] Python 3.11+ পাওয়া যায়নি। অনুগ্রহ করে https://www.python.org/downloads/ থেকে Python ইনস্টল করুন ("Add python.exe to PATH" টিক দিন)।
pause
exit /b 1

:done
endlocal
