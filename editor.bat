@echo off
rem サーバーを別ウィンドウで起動し、Windows側でブラウザを開く
rem   editor.bat        エディタ (editor.html) を開く
rem   editor.bat drill  ドリルダウン表示 (storyline_drilldown.html) を開く
set PORT=8001
set PAGE=editor.html
if /i "%~1"=="drill" set PAGE=storyline_drilldown.html
rem サーバーが既に動いていれば起動しない（二重に起動してもポートが使用中で失敗するだけ）
powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 http://127.0.0.1:%PORT%/editor.html | Out-Null; exit 0 } catch { exit 1 }" >nul 2>&1
if errorlevel 1 (
  start "Storyline editor" /min wsl.exe --cd ~/storyflow-d3 python3 scripts/storyline_editor_server.py %PORT% --no-browser
  timeout /t 2 /nobreak >nul
)
start "" http://127.0.0.1:%PORT%/%PAGE%
