# Validación local de adaptadores Codex y Claude — 2026-10-23

## Prueba realizada

En Windows se detectaron `codex-cli 0.142.0` y Claude Code `2.1.296`.
No aparecieron CLI de Cursor, Gemini u OpenCode en PATH. Se usaron copias
de producto bajo `.kit-cache`, sin modificar la configuración global de los
clientes ni autenticar una cuenta nueva.

| Comprobación | Codex | Claude Code |
| --- | --- | --- |
| Archivos generados | `.codex/config.toml` contiene los tres MCP; `.codex/hooks.json` existe | `.mcp.json` contiene los tres MCP; `.claude/settings.json` contiene hooks |
| Comando CLI de consulta | `codex mcp get pcb-kicad --json` no mostró el servidor en la copia de prueba; `codex doctor --json` marcó `config.load` y `mcp.config` OK, sin demostrar sesión de proyecto | `claude mcp get pcb-kicad` mostró **Pending approval**; no estableció conexión |
| Hook `UserPromptSubmit` generado | Comando ejecutado directamente: salida JSON con `hookSpecificOutput` | Comando ejecutado directamente: misma forma de salida |
| Preflight de esa prueba | Fallo visible en la copia; sin sesión de cliente autenticada | Fallo visible porque la copia no tenía MCP instalados |

El servidor Codex ausente en `mcp get` **no demuestra** que el adaptador sea
inválido: ese comando no constituyó una sesión de proyecto confiada en la
prueba. Según la [documentación oficial de Codex](https://learn.chatgpt.com/docs/config-file/config-reference),
Codex carga `.codex/config.toml` del proyecto cuando éste es confiable; los
[hooks de proyecto](https://learn.chatgpt.com/docs/hooks) también requieren
esa confianza y cada hook no administrado debe revisarse. La documentación
de [Claude Code](https://code.claude.com/docs/en/mcp) describe la aprobación
de servidores en `.mcp.json`, coherente con el estado observado.

La prueba de regresión ejecuta los comandos `UserPromptSubmit` generados para
ambos clientes en una copia temporal y verifica salida JSON, registro de
preflight y fallback cuando faltan MCP. Esto comprueba el comando y el
contrato de salida, **no** que un cliente haya aceptado el hook o conectado
los MCP durante una conversación. El resultado de smoke aislado del kit
tampoco acredita esa conexión. `install.py verify` ahora indica expresamente
revisar confianza del proyecto, aprobación de MCP y hooks al abrir/reiniciar
el cliente.

## Para cerrar la validación de cada cliente

En un producto de prueba con MCP instalados y abierto voluntariamente en el
cliente correspondiente: confiar en la carpeta, revisar/aprobar sus hooks y
servidores locales en la interfaz, enviar un prompt de prueba, comprobar
`.pcb-local/preflight.json` y el panel MCP, y repetir tras reiniciar.
Registrar versión, fecha, resultado y cualquier permiso concedido. No
inferir acceso a la cuenta por encontrar la CLI. Esta etapa no realizó esos
pasos interactivos ni modificó las decisiones de confianza del usuario.

La prueba puntual del hook en la copia instalada previamente encontró además
un `Access is denied` al reemplazar un índice Graphify ya existente dentro
de `.kit-cache`; el preflight dejó el fallo registrado y recomendó fuentes
directas. No se atribuye todavía ese permiso al código del kit: el archivo
anterior no permitió inspeccionar su ACL con `icacls` en este entorno. Una
copia nueva y un cliente autenticado son necesarios para distinguir un bloqueo
del entorno de una regresión de publicación del índice.

## Cierre

La regresión del comando de hook generado pasó para Codex y Claude en Windows.
La suite completa del kit pasó 63 pruebas. `git diff --check` se ejecutó sin
errores. Todos los productos usados para esta etapa están bajo `.kit-cache`.
No se creó commit ni se entregó una nueva versión del kit.
