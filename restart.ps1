# Restart Flask Application Script
Write-Host "Stopping Flask application..." -ForegroundColor Yellow

# Fixed: Moved ErrorAction to Get-Process so it doesn't crash when Python is already stopped
Get-Process python -ErrorAction SilentlyContinue | Stop-Process -Force

Start-Sleep -Seconds 2

Write-Host "Starting Flask application..." -ForegroundColor Green
& ".\.venv\Scripts\python.exe" main.py
