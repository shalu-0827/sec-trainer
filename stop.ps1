$ErrorActionPreference = "SilentlyContinue"
foreach ($port in 8000, 54321) {
    Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue | ForEach-Object {
        Stop-Process -Id $_.OwningProcess -Force
        Write-Host "已停止端口 $port 上的进程 PID=$($_.OwningProcess)"
    }
}
Write-Host "完成"