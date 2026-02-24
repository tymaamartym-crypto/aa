param(
    [string]$ProjectDir = "",
    [switch]$RunGame
)

$ErrorActionPreference = 'Stop'

function Write-Step($msg) {
    Write-Host "`n=== $msg ===" -ForegroundColor Cyan
}

function Find-Python312 {
    try {
        $null = py -3.12 --version 2>$null
        return "py -3.12"
    } catch {
        return $null
    }
}

function Find-PythonDefault {
    foreach ($cmd in @("python3", "python", "py")) {
        try {
            $v = & $cmd --version 2>$null
            if ($LASTEXITCODE -eq 0) { return $cmd }
        } catch { }
    }
    return $null
}

Write-Step "Checking Python"
$py312 = Find-Python312
$pyDefault = Find-PythonDefault

if (-not $pyDefault -and -not $py312) {
    Write-Host "Python not found. Install Python 3 from https://www.python.org/downloads/" -ForegroundColor Red
    exit 1
}

if ($py312) {
    $PythonCmd = $py312
    Write-Host "Using Python 3.12 for best Windows curses compatibility: $PythonCmd"
} else {
    $PythonCmd = $pyDefault
    Write-Host "Using Python command: $PythonCmd"
}

Write-Step "Checking project files"
if (-not $ProjectDir) {
    $ProjectDir = (Get-Location).Path
}

$tetrisPath = Join-Path $ProjectDir "tetris.py"
if (-not (Test-Path $tetrisPath)) {
    Write-Host "tetris.py not found in: $ProjectDir" -ForegroundColor Yellow
    Write-Host "Tip: pass -ProjectDir 'C:\path\to\project' or cd into project folder first."
    exit 1
}

Write-Host "Found tetris.py: $tetrisPath"

Write-Step "Checking curses support"
$checkScript = @"
import importlib.util
spec = importlib.util.find_spec('curses')
print('curses_ok' if spec is not None else 'curses_missing')
"@

$cursesCheck = & $PythonCmd -c $checkScript
if ($cursesCheck -match "curses_missing") {
    Write-Host "curses not available. Trying to install windows-curses..."
    try {
        & $PythonCmd -m pip install windows-curses
        if ($LASTEXITCODE -ne 0) { throw "pip install failed" }
    } catch {
        Write-Host "Could not install windows-curses for current Python." -ForegroundColor Yellow
        Write-Host "If you use Python 3.14+, install Python 3.12 and rerun this script." -ForegroundColor Yellow
        Write-Host "Download: https://www.python.org/downloads/release/python-3120/"
        exit 1
    }
}

Write-Step "Final environment check"
& $PythonCmd --version
& $PythonCmd -c "import sys, curses; print('python ok:', sys.version.split()[0]); print('curses ok')"

if ($RunGame) {
    Write-Step "Launching game"
    Push-Location $ProjectDir
    try {
        & $PythonCmd tetris.py
    } finally {
        Pop-Location
    }
} else {
    Write-Host "Environment looks ready."
    Write-Host "Run game with:"
    Write-Host "  cd `"$ProjectDir`""
    Write-Host "  $PythonCmd tetris.py"
}
