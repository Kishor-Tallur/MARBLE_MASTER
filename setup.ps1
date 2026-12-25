$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

function Fail([string]$Message) {
    Write-Error $Message
    exit 1
}

$PythonCommand = $null
$PythonArgs = @()
if (Get-Command py -ErrorAction SilentlyContinue) {
    foreach ($candidate in @("-3.15", "-3.14", "-3.13", "-3.12")) {
        & py $candidate -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)" *> $null
        if ($LASTEXITCODE -eq 0) {
            $PythonCommand = "py"
            $PythonArgs = @($candidate)
            break
        }
    }
}
if (-not $PythonCommand) {
    if (Get-Command python -ErrorAction SilentlyContinue) {
        & python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)" *> $null
        if ($LASTEXITCODE -eq 0) {
            $PythonCommand = "python"
        }
    }
}
if (-not $PythonCommand) {
    Fail "Python 3.12 or newer is required, but a suitable interpreter was not found."
}

$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Host "Creating .venv..."
    & $PythonCommand @PythonArgs -m venv .venv
    if ($LASTEXITCODE -ne 0) { Fail "Failed to create .venv." }
}

& $VenvPython --version
& $VenvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { Fail "Failed to upgrade pip." }

& $VenvPython -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { Fail "Dependency installation failed." }

& $VenvPython -c "import pygame; print('Pygame-ce', pygame.version.ver)"
if ($LASTEXITCODE -ne 0) { Fail "Pygame-ce verification failed." }

& $VenvPython diagnostics.py
if ($LASTEXITCODE -ne 0) { Fail "Diagnostics reported errors." }

Write-Host "Setup completed successfully."
