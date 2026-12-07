@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Execute configurar.bat primeiro.
  pause
  exit /b 1
)
.venv\Scripts\python.exe cripper.py --clips 3 --seconds 70 --minimum 61 --reuse-transcript
if errorlevel 1 echo Erro ao gerar clipes. Confira a mensagem acima.
pause
