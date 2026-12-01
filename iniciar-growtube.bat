@echo off
setlocal
cd /d "%~dp0"

where node >nul 2>nul
if errorlevel 1 (
  echo [ERRO] Node.js nao foi encontrado. Instale o Node.js e execute este arquivo novamente.
  pause
  exit /b 1
)

where py >nul 2>nul
if errorlevel 1 (
  echo [ERRO] Python nao foi encontrado. Instale o Python e execute este arquivo novamente.
  pause
  exit /b 1
)

where docker >nul 2>nul
if errorlevel 1 (
  echo [ERRO] Docker nao foi encontrado. Instale e inicie o Docker Desktop.
  pause
  exit /b 1
)

echo Iniciando banco MySQL no Docker...
docker compose up -d --wait database
if errorlevel 1 goto :falha

if not exist "node_modules" (
  echo Instalando dependencias da interface...
  call npm install
  if errorlevel 1 goto :falha
)

if not exist ".venv\Scripts\python.exe" (
  echo Criando ambiente Python...
  py -m venv .venv
  if errorlevel 1 goto :falha
)

echo Verificando dependencias da API...
call ".venv\Scripts\python.exe" -m pip install -r "backend\requirements.txt"
if errorlevel 1 goto :falha

if not exist ".env" (
  copy ".env.example" ".env" >nul
  echo.
  echo [ATENCAO] O arquivo .env foi criado. Preencha as chaves antes de realizar buscas.
)

start "GrowTube API" /D "%~dp0" cmd /k ".venv\Scripts\python.exe -m uvicorn backend.app:app --reload --port 8000"
start "GrowTube Web" /D "%~dp0" cmd /k "npm run dev"

echo Iniciando o GrowTube em http://localhost:5173 ...
timeout /t 4 /nobreak >nul
start "" "http://localhost:5173"
exit /b 0

:falha
echo.
echo [ERRO] Nao foi possivel preparar o GrowTube. Revise a mensagem acima.
pause
exit /b 1
