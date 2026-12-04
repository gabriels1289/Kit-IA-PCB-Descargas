[CmdletBinding()]
param(
    [ValidateSet('none', 'codex', 'claude', 'both')][string]$Editor = 'none',
    [switch]$IncludeGit,
    [switch]$AcceptInstall,
    [switch]$DryRun,
    [switch]$Interactive
)
$ErrorActionPreference = 'Stop'

function Find-WorkspaceApplication {
    param([string]$Name)
    $command = Get-Command $Name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($command) { return $command.Source }
    $candidates = @()
    if ($Name -eq 'code') {
        $candidates = @("$env:LOCALAPPDATA\Programs\Microsoft VS Code\bin\code.cmd",
                        "$env:ProgramFiles\Microsoft VS Code\bin\code.cmd")
    } elseif ($Name -eq 'git') {
        $candidates = @("$env:ProgramFiles\Git\cmd\git.exe", "$env:LOCALAPPDATA\Programs\Git\cmd\git.exe")
    }
    foreach ($candidate in $candidates) {
        if (Test-Path -LiteralPath $candidate -PathType Leaf) { return $candidate }
    }
    return $null
}

function Invoke-WorkspaceCommand {
    param([string]$FilePath, [string[]]$Arguments)
    & $FilePath @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Fallo una herramienta (codigo $LASTEXITCODE). Conserva el mensaje anterior; podes repetir la preparacion." }
}

function Get-WorkspacePlan {
    param([string]$Editor, [switch]$IncludeGit)
    $actions = @()
    if ($IncludeGit -and -not (Find-WorkspaceApplication 'git')) {
        $actions += @{ Kind = 'package'; Id = 'Git.Git'; Label = 'Git (historial local)'; Application = 'git' }
    }
    if ($Editor -ne 'none') {
        $code = Find-WorkspaceApplication 'code'
        $installed = @()
        if ($code) { $installed = @(Invoke-WorkspaceCommand -FilePath $code -Arguments @('--list-extensions')) }
        else { $actions += @{ Kind = 'package'; Id = 'Microsoft.VisualStudioCode'; Label = 'Visual Studio Code'; Application = 'code' } }
        if ($Editor -in @('codex', 'both') -and 'openai.chatgpt' -notin $installed) {
            $actions += @{ Kind = 'extension'; Id = 'openai.chatgpt'; Label = 'Codex de OpenAI' }
        }
        if ($Editor -in @('claude', 'both') -and 'anthropic.claude-code' -notin $installed) {
            $actions += @{ Kind = 'extension'; Id = 'anthropic.claude-code'; Label = 'Claude Code de Anthropic' }
        }
    }
    return $actions
}

function Invoke-WorkspaceSetup {
    param([string]$Editor = 'none', [switch]$IncludeGit, [switch]$AcceptInstall,
          [switch]$DryRun, [switch]$Interactive)
    if ($Interactive) {
        if ([Console]::IsInputRedirected -or $env:CI) {
            Write-Host 'Sin entrada interactiva: no se instalan VS Code, extensiones ni Git.'
            return
        }
        Write-Host 'Donde queres conversar? No necesitas VS Code para usar una consola o una app de escritorio.'
        Write-Host '1. VS Code con Codex (OpenAI)'
        Write-Host '2. VS Code con Claude Code (Anthropic)'
        Write-Host '3. VS Code con ambas extensiones'
        Write-Host '0. Seguir con mi consola, app de escritorio o navegador (Enter)'
        do { $answer = Read-Host 'Elegi 0, 1, 2 o 3' } until ($answer -in @('', '0', '1', '2', '3'))
        $Editor = switch ($answer) { '1' { 'codex' } '2' { 'claude' } '3' { 'both' } default { 'none' } }
    }
    # Make installations found in standard folders usable by this launcher too.
    # This only changes the current process, never the user's saved PATH.
    foreach ($name in @('git', 'code')) {
        $application = Find-WorkspaceApplication $name
        if ($application -and [IO.Path]::IsPathRooted($application)) {
            $env:PATH = (Split-Path -Parent $application) + [IO.Path]::PathSeparator + $env:PATH
        }
    }
    $actions = @(Get-WorkspacePlan -Editor $Editor -IncludeGit:$IncludeGit)
    if (-not $actions.Count) { Write-Host 'No hay aplicaciones o extensiones faltantes para esta eleccion.'; return }
    Write-Host 'Falta instalar:'
    foreach ($action in $actions) { Write-Host "- $($action.Label) [$($action.Id)]" }
    Write-Host 'Se instalan aplicaciones en Windows y extensiones en VS Code. No se crean cuentas ni se publica el producto.'
    if ($DryRun) { Write-Host 'Dry-run: no se instala nada.'; return }
    if ($Interactive -and -not $AcceptInstall) {
        $accept = Read-Host 'Aceptas instalar SOLO lo listado? (s = si; Enter = no)'
        $AcceptInstall = $accept -in @('s', 'si', 'S', 'SI')
        if (-not $AcceptInstall) { Write-Host 'Instalacion opcional omitida. Podes continuar con tu aplicacion.'; return }
    }
    if (-not $AcceptInstall) { throw 'Falta aceptacion: revisa -DryRun y usa -AcceptInstall solo si aceptas el plan.' }
    $winget = $null
    if (@($actions | Where-Object { $_.Kind -eq 'package' }).Count) {
        $winget = Find-WorkspaceApplication 'winget'
        if (-not $winget) { throw 'Falta winget. Instala desde los enlaces oficiales de README.html y repeti el paso.' }
    }
    foreach ($action in $actions) {
        Write-Host "Instalando $($action.Label)..."
        if ($action.Kind -eq 'package') {
            $arguments = @('install', '--id', $action.Id, '--exact', '--accept-package-agreements', '--accept-source-agreements')
            if ($action.Application -eq 'code') { $arguments += @('--scope', 'user') }
            Invoke-WorkspaceCommand -FilePath $winget -Arguments $arguments | Out-Host
            $application = Find-WorkspaceApplication $action.Application
            if (-not $application) { throw 'La aplicacion no se encontro despues de instalar. Abri una consola nueva y repeti.' }
            $env:PATH = (Split-Path -Parent $application) + [IO.Path]::PathSeparator + $env:PATH
        } else {
            $code = Find-WorkspaceApplication 'code'
            if (-not $code) { throw 'No se encontro VS Code. Revisa la instalacion y repeti.' }
            Invoke-WorkspaceCommand -FilePath $code -Arguments @('--install-extension', $action.Id) | Out-Host
            $installed = @(Invoke-WorkspaceCommand -FilePath $code -Arguments @('--list-extensions'))
            if ($action.Id -notin $installed) { throw "No se pudo verificar la extension $($action.Id). Revisa VS Code y repeti." }
        }
    }
    Write-Host 'Aplicaciones verificadas. Reinicia VS Code y completa el inicio de sesion en tu IA.'
}

try {
    Invoke-WorkspaceSetup -Editor $Editor -IncludeGit:$IncludeGit -AcceptInstall:$AcceptInstall -DryRun:$DryRun -Interactive:$Interactive
    exit 0
} catch {
    Write-Error $_ -ErrorAction Continue
    exit 2
}
