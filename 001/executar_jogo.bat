@echo off
cd /d "%~dp0"

set "PYTHON=C:\Users\meckk\AppData\Roaming\uv\python\cpython-3.14.10-windows-x86_64-none\python.exe"

if exist "%PYTHON%" (
    "%PYTHON%" "jogo_memoria.py"
) else (
    py "jogo_memoria.py"
)

pause
