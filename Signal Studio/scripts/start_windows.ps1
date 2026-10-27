# No Python is needed to bootstrap. Runtime and dependencies are isolated locally.
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
Remove-Item Env:PYTHONHOME -ErrorAction SilentlyContinue
Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue
$StudioArgs = @($args)
$StudioRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $StudioRoot
$StudioProbe = 'import sys; assert (3,12)<=sys.version_info[:2]<(3,15) and sys.maxsize>2**32'
$StudioChoices = @(
    @{ File = (Join-Path $StudioRoot '.venv\Scripts\python.exe'); Prefix = @() },
    @{ File = 'py'; Prefix = @('-3.13') },
    @{ File = 'py'; Prefix = @('-3.12') },
    @{ File = 'py'; Prefix = @('-3.14') },
    @{ File = 'python3'; Prefix = @() },
    @{ File = 'python'; Prefix = @() }
)
$StudioPython = $null
$StudioPrefix = @()
try {
    if ($env:SIGNAL_STUDIO_MANAGED_PYTHON -ne '1') {
    foreach ($StudioChoice in $StudioChoices) {
        $StudioCommand = Get-Command $StudioChoice.File -ErrorAction SilentlyContinue
        if (-not $StudioCommand) { continue }
        # Avoid launching the Microsoft Store when Python is only an app alias.
        if ($StudioCommand.Source -like '*\Microsoft\WindowsApps\python*') { continue }
        try {
            $StudioTrial = @($StudioChoice.Prefix)
            & $StudioChoice.File @StudioTrial -c $StudioProbe 2>$null | Out-Null
            if ($LASTEXITCODE -eq 0) {
                $StudioPython = $StudioChoice.File
                $StudioPrefix = $StudioTrial
                break
            }
        } catch { }
    }
    }
    if (-not $StudioPython) {
        Write-Host 'Preparing private Python 3.13 (no administrator rights required)...'
        $StudioBootstrap = Join-Path $StudioRoot 'runtime\bootstrap'
        $env:UV_UNMANAGED_INSTALL = Join-Path $StudioBootstrap 'bin'
        $env:UV_PYTHON_INSTALL_DIR = Join-Path $StudioRoot 'runtime\python'
        $env:UV_PYTHON_INSTALL_BIN = 'false'
        $env:UV_NO_MODIFY_PATH = '1'
        $env:UV_CACHE_DIR = Join-Path $StudioRoot 'runtime\cache\uv'
        New-Item -ItemType Directory -Force -Path $StudioBootstrap | Out-Null
        $StudioUv = Join-Path $env:UV_UNMANAGED_INSTALL 'uv.exe'
        if (-not (Test-Path -LiteralPath $StudioUv)) {
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            $StudioInstall = Join-Path $StudioBootstrap 'install_uv.ps1'
            Invoke-WebRequest -UseBasicParsing -Uri 'https://astral.sh/uv/install.ps1' -OutFile $StudioInstall
            & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $StudioInstall
            if ($LASTEXITCODE -ne 0) { throw "uv bootstrap failed." }
            if (-not (Test-Path -LiteralPath $StudioUv)) { throw 'uv installation did not produce an executable.' }
        }
        & $StudioUv python install 3.13
        if ($LASTEXITCODE -ne 0) { throw 'Private Python installation failed.' }
        $StudioPython = (& $StudioUv python find --managed-python --system 3.13 | Out-String).Trim()
        if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $StudioPython)) { throw 'Cannot locate private Python.' }
    }
    & $StudioPython @StudioPrefix (Join-Path $StudioRoot 'scripts\start.py') @StudioArgs
    exit $LASTEXITCODE
} catch {
    Write-Host ('STARTUP FAILED: ' + $_.Exception.Message)
    Write-Host 'See docs\INSTALL.md. Internet is required for first installation.'
    exit 1
}
