$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

if (-not (Test-Path '.venv')) { py -m venv .venv }
& .\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if (-not (Test-Path 'node_modules')) { npm install }

Start-Process powershell -ArgumentList @('-NoExit','-Command',"Set-Location '$Root'; & .\.venv\Scripts\python.exe backend\app.py")
Start-Process powershell -ArgumentList @('-NoExit','-Command',"Set-Location '$Root'; npm run dev")
Write-Host 'Backend: http://127.0.0.1:5000/api/health'
Write-Host 'Frontend: http://localhost:5173'
