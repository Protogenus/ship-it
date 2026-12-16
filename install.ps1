# SHIP IT installer for Windows. Requires Python 3.10+ (python.org or Microsoft Store).
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
python --version
python -m pip install --user -e .
Write-Host "Installed. Run: shipit doctor"
shipit doctor
