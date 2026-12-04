[CmdletBinding()]
param([Parameter(Mandatory = $true)][string]$ProjectRoot)
$ErrorActionPreference = "Stop"
function Offer-InstallationGuide {
    param([string]$KitRoot)
    Write-Host "Si usas VS Code, abri la carpeta del producto y el panel de tu extension."
    Write-Host "Si queres usar una aplicacion de consola, instala una siguiendo la guia."
    Write-Host "Despues de instalar e iniciar sesion, cerra esta ventana y hace doble clic en INICIAR.cmd otra vez."
    $taskGuide = Join-Path $KitRoot "README.html"
    if (-not (Test-Path -LiteralPath $taskGuide -PathType Leaf)) {
        Write-Host "No se encontro README.html. Consulta README.md, seccion 'Instalar tu agente'."
        return
    }
    while ($true) {
        $taskHelp = Read-Host "Abrir la guia de instalacion? (1 = abrir, 0 o Enter = seguir por tu cuenta)"
        if ([string]::IsNullOrWhiteSpace($taskHelp) -or $taskHelp -eq "0") { return }
        if ($taskHelp -eq "1") { break }
        Write-Host "Escribi 1 para abrir la guia, o 0 para continuar."
    }
    $taskGuideUri = ([Uri](Resolve-Path -LiteralPath $taskGuide).Path).AbsoluteUri + "#instalar-tu-agente"
    try {
        Start-Process -FilePath $taskGuideUri -ErrorAction Stop
        Write-Host "Guia abierta. Segui solo los pasos de la aplicacion que elijas."
    } catch {
        Write-Host "No se pudo abrir la guia. Hace doble clic en README.html y busca 'Instalar tu agente'."
        Write-Verbose $_.Exception.Message
    }
}
$taskRoot = (Resolve-Path -LiteralPath $ProjectRoot).Path
$taskConfig = Get-Content -LiteralPath (Join-Path $taskRoot ".pcb-kit/project.json") -Raw -Encoding UTF8 | ConvertFrom-Json
$taskKit = (Resolve-Path -LiteralPath (Join-Path $taskRoot $taskConfig.kitPath)).Path
if ($taskKit -ne (Split-Path -Parent $PSScriptRoot)) {
    throw "La configuracion pertenece a otro kit. Repite INICIAR en el producto correcto."
}
$taskChoices = @()
Write-Host ""
Write-Host "Proyecto preparado. En que aplicacion queres conversar?"
$taskLabels = @{ codex = "Codex (OpenAI)"; claude = "Claude Code (Anthropic)"; gemini = "Gemini CLI (Google)" }
foreach ($taskProvider in @("codex", "claude", "gemini")) {
    # Application selects executable/npm .cmd launchers, not aliases or PowerShell functions.
    $taskCommand = Get-Command $taskProvider -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($taskCommand -and $taskProvider -in $taskConfig.providers) {
        $taskChoices += @{ Provider = $taskProvider; Path = $taskCommand.Source }
        Write-Host "$($taskChoices.Count). $($taskLabels[$taskProvider])"
        Write-Verbose "$taskProvider : $($taskCommand.Source)"
    } elseif ($taskCommand) {
        Write-Host "$($taskLabels[$taskProvider]) esta instalado pero no configurado para este producto. Consulta README.html, 'Inicio avanzado y otras plataformas'."
    }
}
Write-Host "0. Usar el panel de VS Code o abrir mi aplicacion por mi cuenta"
Write-Host "Este menu muestra aplicaciones de consola; las extensiones de VS Code se abren desde su panel."
if ($taskChoices.Count -eq 0) {
    Write-Host "No se encontro una aplicacion de consola lista para este producto."
    if (-not [Console]::IsInputRedirected -and -not $env:CI) {
        Offer-InstallationGuide -KitRoot $taskKit
    } else {
        Write-Host "Consulta README.html, 'Instalar tu agente'. Despues, volve a INICIAR.cmd o abri el panel de VS Code."
    }
    exit 0
}
while ($true) {
    $taskAnswer = Read-Host "Elegi un numero (Enter = continuar manualmente)"
    if ([string]::IsNullOrWhiteSpace($taskAnswer) -or $taskAnswer -eq "0") {
        Write-Host "Abri la carpeta del producto en tu aplicacion y escribi 'Inicia el proyecto' o 'Retoma el proyecto'."
        Write-Host "En VS Code, usa el panel de tu extension. Consulta README.html para los pasos."
        exit 0
    }
    $taskNumber = 0
    if ([int]::TryParse($taskAnswer, [ref]$taskNumber) -and $taskNumber -ge 1 -and $taskNumber -le $taskChoices.Count) { break }
    Write-Host "Ingresa uno de los numeros del menu."
}
$taskSelected = $taskChoices[$taskNumber - 1]
$taskPrompt = "Lee las instrucciones del proyecto. Si es nuevo, inicia el proyecto con la bienvenida de las instrucciones y preguntame que quiero construir; si ya tiene avances, retoma el proyecto desde su estado registrado, resume el estado y el siguiente paso sin repetir la bienvenida."
$taskAgentArgs = @($taskPrompt)
if ($taskSelected.Provider -eq "gemini") { $taskAgentArgs = @("-i", $taskPrompt) }
Write-Host "Abriendo $($taskLabels[$taskSelected.Provider]) para tu producto. Completa el inicio de sesion y los avisos de confianza en la carpeta que solicite."
Write-Verbose "Carpeta del producto: $taskRoot"
Push-Location -LiteralPath $taskRoot
try {
    & $taskSelected.Path @taskAgentArgs
    $taskAgentExit = $LASTEXITCODE
} finally {
    Pop-Location
}
if ($taskAgentExit -ne 0) {
    Write-Host "La aplicacion termino con un error (codigo $taskAgentExit). El proyecto quedo preparado. Consulta README.html, 'Despues de INICIAR', para volver a abrirla."
}
exit $taskAgentExit
