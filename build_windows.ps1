param(
    [switch]$SkipInstaller,
    [switch]$SkipCreatorManager
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Push-Location $ProjectRoot
try {
    $Python = Join-Path $ProjectRoot 'venv\Scripts\python.exe'
    if (-not (Test-Path $Python)) {
        $Python = (Get-Command python -ErrorAction Stop).Source
    }

    & $Python -m pip install -r (Join-Path $ProjectRoot 'requirements.txt')
    if ($LASTEXITCODE -ne 0) { throw 'Installing application requirements failed.' }

    & $Python -m pip install -r (Join-Path $ProjectRoot 'requirements-build.txt')
    if ($LASTEXITCODE -ne 0) { throw 'Installing build requirements failed.' }

    $DataSeparator = [IO.Path]::PathSeparator
    $PyInstallerArgs = @(
        '-m', 'PyInstaller', '--noconfirm', '--clean', '--onedir', '--noconsole',
        '--name', 'Khata Desk',
        '--icon', (Join-Path $ProjectRoot 'Icons\favicon.ico'),
        '--collect-all', 'flask',
        '--collect-all', 'flask_sqlalchemy',
        '--collect-all', 'sqlalchemy',
        '--collect-all', 'webview',
        '--collect-submodules', 'app',
        ('--add-data=' + (Join-Path $ProjectRoot 'app\templates') + $DataSeparator + 'app\templates'),
        ('--add-data=' + (Join-Path $ProjectRoot 'app\static') + $DataSeparator + 'app\static'),
        ('--add-data=' + (Join-Path $ProjectRoot 'assets') + $DataSeparator + 'assets'),
        ('--add-data=' + (Join-Path $ProjectRoot 'Icons') + $DataSeparator + 'Icons'),
        (Join-Path $ProjectRoot 'run.py')
    )
    & $Python @PyInstallerArgs
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed.' }

    if (-not $SkipCreatorManager) {
        $ManagerArgs = @(
            '-m', 'PyInstaller', '--noconfirm', '--clean', '--onefile', '--noconsole',
            '--name', 'Khata Desk License Manager',
            '--icon', (Join-Path $ProjectRoot 'Icons\favicon.ico'),
            (Join-Path $ProjectRoot 'license_manager.py')
        )
        & $Python @ManagerArgs
        if ($LASTEXITCODE -ne 0) { throw 'Building the license manager failed.' }
        Write-Host 'Creator app created at dist\Khata Desk License Manager.exe.'
    } else {
        Write-Host 'Skipping the creator app because -SkipCreatorManager was specified.'
    }

    if ($SkipInstaller) {
        Write-Host 'Executable folder created at dist\Khata Desk.'
        return
    }

    $Compiler = Get-Command 'ISCC.exe' -ErrorAction SilentlyContinue
    if (-not $Compiler) {
        $Candidates = @(
            (Join-Path $env:ProgramFiles 'Inno Setup 6\ISCC.exe'),
            (Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'),
            (Join-Path $env:LOCALAPPDATA 'Programs\Inno Setup 6\ISCC.exe')
        )
        $CompilerPath = $Candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
    } else {
        $CompilerPath = $Compiler.Source
    }
    if (-not $CompilerPath) {
        throw 'Install Inno Setup 6, then rerun this script. The PyInstaller files are already in dist\Khata Desk.'
    }

    $InstallerOutput = Join-Path $env:TEMP ('KhataDeskInstaller-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $InstallerOutput | Out-Null
    try {
        & $CompilerPath (Join-Path $ProjectRoot 'installer\VyaparBook.iss') "/O$InstallerOutput" /FKhataDeskSetup
        if ($LASTEXITCODE -ne 0) { throw 'Inno Setup compilation failed.' }
        Copy-Item -LiteralPath (Join-Path $InstallerOutput 'KhataDeskSetup.exe') -Destination (Join-Path $ProjectRoot 'dist\KhataDeskSetup.exe') -Force
    }
    finally {
        Remove-Item -LiteralPath $InstallerOutput -Recurse -Force -ErrorAction SilentlyContinue
    }
    Write-Host 'Windows installer created at dist\KhataDeskSetup.exe.'
}
finally {
    Pop-Location
}