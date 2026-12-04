# Fuentes y versiones

Revisión: 2026-10-23 para KiCad MCP; otras fuentes, 2026-10-07. Verificar de nuevo al actualizar herramientas/clientes.
Se reutilizó el patrón de entradas, grafos locales, persistencia y evidencia de arraigo_dev
y backend-agro, sin modificar esos repositorios.

| Uso | Fuente primaria | Configuración elegida |
| --- | --- | --- |
| KiCad MCP | [ProductOfAmerica](https://github.com/ProductOfAmerica/mcp-server-kicad) | mcp-server-kicad 0.20.1 |
| CRG | [tirth8205](https://github.com/tirth8205/code-review-graph) | code-review-graph 2.3.6 |
| Graphify local | [Graphify-Labs](https://github.com/Graphify-Labs/graphify) | graphifyy 0.8.47 |
| Codex MCP | [MCP](https://learn.chatgpt.com/docs/extend/mcp?surface=cli) | Config local por proyecto |
| Codex hooks | [Hooks](https://learn.chatgpt.com/docs/hooks) | hooks.json y confianza por definición |
| Codex config | [Config reference](https://learn.chatgpt.com/docs/config-file/config-reference) | Roles TOML y esfuerzo |
| Claude | [Subagents](https://code.claude.com/docs/en/sub-agents), [hooks](https://code.claude.com/docs/en/hooks), [skills](https://code.claude.com/docs/en/skills) | Aliases y frontmatter |
| Gemini | [Subagents](https://geminicli.com/docs/core/subagents/), [hooks](https://geminicli.com/docs/hooks/reference/), [skills](https://geminicli.com/docs/cli/using-agent-skills/) | Schemas propios |
| Gemini esfuerzo | [Model configs](https://geminicli.com/docs/cli/generation-settings/), [Thinking](https://ai.google.dev/gemini-api/docs/generate-content/thinking) | Overrides por agente con thinkingLevel |
| Copilot | [Hooks](https://docs.github.com/en/copilot/reference/hooks-reference), [agentes](https://docs.github.com/en/copilot/reference/custom-agents-configuration) | Formato 1 y ámbitos CLI/cloud |
| VS Code | [Hooks](https://code.visualstudio.com/docs/agent-customization/hooks), [MCP](https://code.visualstudio.com/docs/agent-customization/mcp-servers) | Hooks compatibles y MCP del workspace |
| Cursor | [Hooks](https://cursor.com/docs/hooks), [agentes](https://cursor.com/docs/subagents), [MCP](https://cursor.com/docs/mcp) | Hooks y agentes readonly |
| OpenCode | [Plugins compatibles](https://dev.opencode.ai/docs/plugins/), [API 2](https://opencode.ai/v2/docs/build/plugins/), [MCP](https://dev.opencode.ai/docs/mcp-servers/) | Compatibilidad explícita y respaldo de instrucciones |
| Cascade | [Hooks](https://docs.devin.ai/desktop/cascade/hooks), [MCP](https://docs.devin.ai/desktop/cascade/mcp) | Precedencia Devin y MCP de usuario |
| KiCad CLI | [Documentación](https://docs.kicad.org/10.0/en/cli/cli.html) | Opciones comprobadas con --help local |
| IPC | [Estado de revisiones](https://www.electronics.org/ipc-document-revision-table) | Aplicabilidad/revisión por producto |
| Corriente | [IPC-2152: alcance](https://www.ipc.org/TOC/IPC-2152.pdf) | Condiciones de sección/corriente/temperatura |

El PDF local Trabajo Práctico 1_ Normas IPC para el Diseño de Circuitos Impresos.pdf
se leyó completo como guía educativa de 8 páginas; no reemplaza textos normativos/tablas.
Entorno inicial: Windows, KiCad 10.0.6, Codex CLI 0.142.0, Claude Code 2.1.186;
Gemini CLI no estaba instalado. Resultados ejecutados: docs/development.

El servidor KiCad fijado declara [modo de mantenimiento y licencia GPL-3.0](https://github.com/ProductOfAmerica/mcp-server-kicad).
La comparación con alternativas y el plan de evaluación están en
[investigación MCP 2026-10-23](development/2026-10-23-mcp-comparison.md). No cambiar
el servidor por cantidad de herramientas sin una prueba de tareas y revisión de licencia.
