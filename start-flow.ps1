$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$env:PYTHONPATH = $PSScriptRoot
$env:LANGFLOW_CONFIG_DIR = Join-Path $PSScriptRoot '.runtime'
$env:LANGFLOW_STORE_ENVIRONMENT_VARIABLES = 'false'
New-Item -ItemType Directory -Force .runtime | Out-Null
$env:LANGFLOW_DO_NOT_TRACK = 'true'
if (!(Test-Path backend/.env)) { Copy-Item backend/.env.example backend/.env }
.\backend\.venv\Scripts\python.exe -c "from dotenv import dotenv_values,set_key; import secrets; f='backend/.env'; cfg=dotenv_values(f); cfg.get('LANGFLOW_SUPERUSER') or set_key(f,'LANGFLOW_SUPERUSER','workbench'); cfg.get('LANGFLOW_SUPERUSER_PASSWORD') or set_key(f,'LANGFLOW_SUPERUSER_PASSWORD',secrets.token_urlsafe(32))"
if ($LASTEXITCODE -ne 0) { throw 'Could not initialize the local Langflow account.' }
.\.venv\Scripts\langflow.exe run --host 127.0.0.1 --port 7860 --env-file backend/.env
