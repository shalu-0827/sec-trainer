@echo off
setlocal
rem 切到项目根目录（脚本所在目录的上一级），不要写死绝对路径
cd /d "%~dp0.."

rem 从 .env 读取 OpenCode 的认证信息，保证与前端拿到的凭据一致
for /f "usebackq tokens=1,* delims==" %%a in (".env") do (
  if /i "%%a"=="OPENCODE_SERVER_USERNAME" set "OPENCODE_SERVER_USERNAME=%%b"
  if /i "%%a"=="OPENCODE_SERVER_PASSWORD" set "OPENCODE_SERVER_PASSWORD=%%b"
)

if not exist logs mkdir logs
npx -y opencode-ai serve --port 54321 --cors http://localhost:8000 --print-logs >> logs\opencode.log 2>&1
