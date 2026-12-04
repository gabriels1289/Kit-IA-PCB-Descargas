[CmdletBinding()]
param(
    [string]$ProjectRoot = (Get-Location).Path,
    [string]$Providers = "all",
    [switch]$DryRun,
    [switch]$InstallSystem,
    [switch]$Git,
    [switch]$SkipInstall,
    [switch]$NoAgent,
    [switch]$OfferEditor
)
$ErrorActionPreference = "Stop"
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"
$taskRoot = (Resolve-Path -LiteralPath $ProjectRoot).Path
if ($OfferEditor -and -not $DryRun -and -not $SkipInstall -and -not $NoAgent) {
    & "$PSScriptRoot\scripts\setup-workspace.ps1" -Interactive -IncludeGit:$Git
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    if ($Git -and -not (Get-Command git -CommandType Application -ErrorAction SilentlyContinue)) {
        Write-Host 'Git no esta disponible: se prepara el producto sin historial. Podes instalar Git despues desde la guia.'
        $Git = $false
    }
}
function Find-Uv {
    $found = Get-Command uv -ErrorAction SilentlyContinue
    if ($found) { return $found.Source }
    foreach ($candidate in @("$env:LOCALAPPDATA\Microsoft\WinGet\Links\uv.exe", "$env:USERPROFILE\.local\bin\uv.exe")) {
        if (Test-Path -LiteralPath $candidate) { return $candidate }
    }
    return $null
}
$taskUv = Find-Uv
if (-not $taskUv -and $InstallSystem -and -not $DryRun) {
    $taskWinget = Get-Command winget -ErrorAction SilentlyContinue
    if (-not $taskWinget) { throw "Falta el instalador de aplicaciones de Windows. Abri README.html y consulta la ayuda de instalacion para instalar App Installer de Microsoft; despues volve a INICIAR.cmd." }
    Write-Host "Preparando la herramienta que descarga los programas necesarios. Espera a que termine."
    & $taskWinget.Source install --id astral-sh.uv --exact --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) { throw "No se pudo instalar la herramienta de descarga (uv). Conserva el error anterior y consulta la ayuda de instalacion en README.html antes de repetir INICIAR.cmd." }
    $taskUv = Find-Uv
}
if ($taskUv) {
    $env:PATH = (Split-Path -Parent $taskUv) + [IO.Path]::PathSeparator + $env:PATH
}
if ($InstallSystem -and -not $DryRun) {
    $taskKicad = Get-Command kicad-cli -ErrorAction SilentlyContinue
    $taskKicadFiles = @(Get-ChildItem -LiteralPath "$env:ProgramFiles\KiCad" -Directory -ErrorAction SilentlyContinue |
        ForEach-Object { Join-Path $_.FullName "bin\kicad-cli.exe" } | Where-Object { Test-Path -LiteralPath $_ })
    if (-not $taskKicad -and $taskKicadFiles.Count -eq 0) {
        Write-Host "Instalando KiCad, el programa para dibujar y revisar tu placa. Puede tardar varios minutos."
        & winget install --id KiCad.KiCad --exact --accept-package-agreements --accept-source-agreements
        if ($LASTEXITCODE -ne 0) { throw "No se pudo instalar KiCad. Los archivos existentes se conservaron. Conserva el error anterior y consulta la ayuda de instalacion en README.html." }
    }
}
$taskArgs = @("$PSScriptRoot\scripts\bootstrap.py", "init", "--root", $taskRoot, "--providers", $Providers)
if ($DryRun) { $taskArgs += "--dry-run" }
if ($Git) { $taskArgs += "--git" }
if (-not $SkipInstall -and -not $DryRun) { $taskArgs += "--install" }
if ($DryRun -or $SkipInstall) {
    $taskPython = Get-Command python -ErrorAction SilentlyContinue
    if ($taskPython) {
        & $taskPython.Source @taskArgs
        exit $LASTEXITCODE
    }
}
if (-not $taskUv) { throw "Falta la herramienta de descarga (uv). Hace doble clic en INICIAR.cmd desde la carpeta del kit; si vuelve a fallar, consulta la ayuda de instalacion en README.html. Desde consola, usa -InstallSystem." }
Write-Host "Preparando los archivos y herramientas del producto. La primera vez puede tardar varios minutos."
& $taskUv run --no-project --python 3.11 python @taskArgs
$taskSetupExit = $LASTEXITCODE
if ($taskSetupExit -ne 0) { exit $taskSetupExit }
if (-not $NoAgent -and -not $DryRun -and -not $SkipInstall -and
    -not [Console]::IsInputRedirected -and -not $env:CI) {
    & "$PSScriptRoot\scripts\select-agent.ps1" -ProjectRoot $taskRoot
    exit $LASTEXITCODE
}
exit 0
