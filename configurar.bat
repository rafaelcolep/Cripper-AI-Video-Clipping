@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1 || goto missingpython
py -3.12 --version || goto missingpython
where ffmpeg >nul 2>&1 || goto missingffmpeg
if not exist .venv\Scripts\python.exe (
  py -3.12 -m venv .venv || goto failed
)
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto failed
echo Configuracao concluida.
pause
exit /b 0
:missingpython
echo Instale Python 3.12 com: winget install --id Python.Python.3.12 -e
goto failed
:missingffmpeg
echo Instale FFmpeg com: winget install --id Gyan.FFmpeg -e
goto failed
:failed
echo Configuracao nao concluida. Confira as mensagens acima.
pause
exit /b 1
