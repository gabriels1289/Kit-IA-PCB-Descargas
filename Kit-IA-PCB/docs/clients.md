# Compatibilidad por cliente — versión 1.1

El iniciador configura -Providers all o una lista. github, github-copilot y vscode
seleccionan copilot. El bootstrap no instala aplicaciones de IA ni modifica sus perfiles globales.
La opción Windows `-OfferEditor` de INICIAR usa `scripts/setup-workspace.ps1` para
ofrecer VS Code, Codex/Claude Code y Git faltantes, con lista y aceptación explícita.
No instala las CLI de IA ni configura cuentas. Sin entrada interactiva, con CI,
`-NoAgent`, `-SkipInstall` o `-DryRun` omite la oferta. El helper también tiene
`-Editor codex|claude|both|none`, `-IncludeGit`, `-DryRun` y `-AcceptInstall`.
Consulta [el recorrido inicial](../README.md) para extensiones, consola, escritorio
y web de OpenAI/Anthropic, con el estado real de validación de cada interfaz.

| Selector | Ámbito y preflight | Modelo |
| --- | --- | --- |
| codex | MCP y hooks UserPromptSubmit/SubagentStart | Modelo/esfuerzo TOML |
| claude | MCP y hooks UserPromptSubmit/SubagentStart | Aliases y effort admitido |
| gemini | MCP y BeforeAgent | thinkingLevel por agente |
| copilot | VS Code y CLI; hooks GitHub compatibles | Modelo heredado o elegido en .agent.md |
| cursor | MCP/rules/hooks beforeSubmitPrompt/subagentStart | Agentes readonly, modelo/opciones |
| opencode | Config y plugin de API compatible | Modelo del cliente o provider/model |
| windsurf | Cascade: reglas y pre_user_prompt | MCP de usuario y guías de rol |

## Copilot y GitHub

.github/copilot-instructions.md y AGENTS.md fijan el flujo. Se generan .github/skills,
.github/agents, .github/mcp.json para CLI y .vscode/mcp.json para VS Code.
.github/hooks/pcb-kit.json usa formato Copilot 1: comandos bash/powershell, lower camel
case y timeoutSec. VS Code Local traduce ese formato conservando su propio payload;
el runner normaliza sesión/evento y espera el refresco.
Copilot CLI puede descartar la salida del hook del prompt: por eso se persiste el
resultado y las instrucciones obligan a leerlo, sin reescribir el texto del usuario.
Si también carga hooks Claude puede repetir la comprobación: los índices vigentes
se reutilizan y las actualizaciones concurrentes se coordinan.

Copilot cloud en GitHub utiliza un sandbox Linux efímero, firewall e interacción distinta.
No hereda KiCad, Python ni entornos de la PC. Preparar runner/MCP según la configuración
del repositorio. El bash del hook utiliza rutas relativas; los ejecutables locales
requieren reinstalación/regeneración allí. La entrevista debe estar respondida antes.
El instalador no modifica configuración remota de GitHub.

## Cursor

Configura regla alwaysApply, MCP, skills, agentes readonly y hooks. beforeSubmitPrompt
no ofrece la misma inyección de contexto que otros clientes: consultar
.pcb-local/preflight.json. stop puede solicitar un followup para guardar el handoff.

## OpenCode

Se genera opencode.json y un plugin local. En la API 1.x usa chat.message; si el contexto
ofrece session.hook, registra prompt. Verificar su carga real en la versión instalada.
OpenCode 2 puede requerir su propio empaquetado/configuración: la presencia de un .js
no demuestra activación del plugin en todas las variantes. Si no se carga, AGENTS.md
exige ejecutar el preflight antes de cada pedido; portable-mcp.json sirve para importar
al formato nativo. No se afirma haber probado una sesión autenticada en OpenCode.

## Windsurf, Cascade y Devin Local

El adaptador windsurf cubre Cascade, con reglas, skills y pre_user_prompt.
En versiones recientes .devin/hooks.json tiene precedencia sobre .windsurf/hooks.json:
si existe, integrar el handler conservando los propios. Devin Local usa otra configuración.

Cascade configura MCP a nivel de usuario. Fusionar las entradas de
.pcb-kit/adapters/windsurf-mcp.json desde su panel, sin borrar servidores existentes.
Se desactivan 29 herramientas opcionales de KiCad: quedan 80 + 7 CRG + 10 Graphify = 97
para su límite de 100. Un archivo en el workspace no demuestra conexión de ese cliente.

## Otros clientes

.pcb-kit/adapters/portable-mcp.json prepara definiciones stdio para Cline, Roo Code
y otros clientes con importación MCP. Ajustar su formato y conservar AGENTS.md como
contrato. Sin hook nativo, el agente ejecuta preflight.py como primera acción; no
inventar un evento ni una automatización que esa interfaz no ofrezca.

## Verificación

doctor comprueba dependencias y adaptadores preparados; smoke comprueba el protocolo
y discovery de los tres servidores. Verificar también panel MCP, confianza, hooks y
modelos en la aplicación elegida. Configurar archivos no equivale a conectar una cuenta.
