# Arquitectura y contrato

UAMES añade memoria local opcional sin reemplazar requisitos/decisiones/cierres ni
memoria nativa. Núcleo, almacenamiento, entrada de runtime y perfiles de dominio se
describen en [UAMES](uames.md). `.uames` nunca forma parte de grafos ni entregables.

El kit es fuente; .pcb-kit/project.json identifica el producto. Toda escritura resuelve
dentro de esa raíz. La configuración ejecutable usa rutas absolutas porque los clientes
no comparten cwd; se regenera al mover/clonar. KiCad y documentos usan rutas relativas.
Los scripts no necesitan API keys.

La instalación asistida usa `agent-install-prompt.md` como orquestación y
`scripts/install.py` como interfaz determinista `check/plan/apply/repair/verify`.
`check` y `plan` no modifican el producto; `apply` delega en el bootstrap existente,
`repair` resincroniza los MCP locales y `verify` prueba descubrimiento MCP aislado.
En productos existentes, `check` advierte si el plan detecta archivos administrados
pendientes y `verify` falla hasta que se sincronizan; no repara durante la inspección.
La raíz del producto debe contener al kit como subcarpeta. Los gestores de paquetes
del sistema y las cuentas de clientes quedan bajo decisión de la persona.

| Cliente | Configuración | Skills | Agentes | Hooks |
| --- | --- | --- | --- | --- |
| Codex local | .codex/config.toml | .agents/skills | .codex/agents/*.toml | .codex/hooks.json |
| Claude Code | .mcp.json y .claude/settings.json | .claude/skills | .claude/agents/*.md | settings.json |
| Gemini CLI | .gemini/settings.json | .gemini/skills | .gemini/agents/*.md | settings.json |
| Copilot VS Code / CLI | .vscode/mcp.json / .github/mcp.json | .github/skills | .github/agents/*.agent.md | .github/hooks/pcb-kit.json |
| Cursor | .cursor/mcp.json | .cursor/skills | .cursor/agents/*.md | .cursor/hooks.json |
| OpenCode compatible | opencode.json | .opencode/skills | .opencode/agents/*.md | .opencode/plugins/pcb-preflight.js |
| Cascade | Importación MCP de usuario | .windsurf/skills | Guías de rol | .windsurf/hooks.json |

Nombres MCP reservados: pcb-kicad, pcb-crg, pcb-graphify. JSON se mezcla estructuralmente
con formato uniforme; JSONC no se reescribe a ciegas. TOML/Markdown usan bloques marcados.
Se guardan originales antes de escribir y hashes de resultados. Las skills editadas por
la persona generan conflicto explícito. Documentos de producto existentes no se reseed.
El plan conserva hashes de sus entradas y del manifiesto; antes de aplicar
rechaza cambios hechos durante la preparación/descarga. `.pcb-local/install.lock`
coordina los escritores del bootstrap y no se retira automáticamente tras una caída.
El manifiesto se guarda tras cada archivo completado para reanudar una escritura
fallida; no constituye una transacción atómica de todos los archivos del producto.

Instalar no cambia el turno abierto: reiniciar el cliente. smoke.py prueba servidores
con un cliente MCP aislado; la conexión en Codex/Claude/Gemini y disponibilidad de modelos
se verifica en el cliente/cuenta. No se llama automáticamente a tres proveedores remotos.
En Windows, iniciar.ps1 ofrece al final de una instalación exitosa un selector de CLI
Codex/Claude/Gemini encontradas en PATH y presentes en providers del producto. Invoca
el ejecutable resuelto con argumentos separados y cwd del producto, sin cambiar permisos
del cliente. -NoAgent, dry-run, SkipInstall, CI y entrada redirigida omiten el menú.
La elección no se persiste ni modifica los adaptadores. iniciar.sh conserva el inicio manual.
Si no encuentra una CLI preparada, explica cómo continuar en VS Code o instalar una
aplicación y ofrece abrir README.html en la sección de instalación sólo tras elegirlo.
Con entrada redirigida o CI no pregunta ni abre la guía. El menú muestra nombres de
aplicaciones; las rutas de ejecutables quedan en la salida detallada (-Verbose).
La entrevista de un producto nuevo empieza con la bienvenida de entry.md; una
reanudación resume el estado y el siguiente paso sin repetirla.

## Hooks y compatibilidad

Eventos: inicio, pedido, precompacción, respuesta y fin. Timeout en segundos para
Codex/Claude, milisegundos para Gemini. Inicio/pedido inyectan contexto breve; Stop/AfterAgent
pide una vez cierre si falta y evita loops. SessionEnd deja evento técnico, sin copiar
transcript ni inventar cierre semántico. Los hooks no ejecutan LLM ni reemplazan ERC/DRC.
Los eventos de pedido/subagente ejecutan scripts/preflight.py síncronamente antes
de devolver control al agente. Se persiste el resultado sin guardar el prompt.
Timeout: 300 s / 300000 ms para Gemini; el build tiene presupuesto de 240 s.
Los hooks de cierre siguen siendo breves.

Confianza pertenece al cliente. Versiones anteriores y modos cloud/sin ejecución local
pueden no admitir estos hooks. AGENTS/CLAUDE/GEMINI conserva el procedimiento y cierre
manual por el agente. No se garantiza automatización nativa en todas las interfaces
web/desktop/extensiones de todas las aplicaciones.

## Dependencias y grafos

Python 3.11, dependencias directas fijadas y transitivas con hashes en requirements/*.lock.
Entornos separados evitan incompatibilidad de MCP entre servidor KiCad y grafos.
CRG 2.3.6 y Graphify 0.8.47 coinciden con los repos de referencia; no se actualizan solos.
Locks universales, tests de CI Windows/Linux; macOS y sesiones reales requieren su propia
validación antes de declarar soporte completo.

CRG: AST de firmware/scripts acotados. Graphify: estructura de código/Markdown.
El worker retira credenciales y bloquea conexiones Python. No usa embeddings,
extracción LLM ni Graphify hospedado. PDF/imágenes se leen según tarea, y resúmenes
propios con trazabilidad pueden indexarse.
Fuentes, raíz, kit/builder, versión y commit invalidan índices/provenance locales.
Las fuentes de contexto conservan un límite de 2 MiB por archivo; el snapshot de
hardware sólo calcula hashes y admite archivos KiCad de hasta 64 MiB para no
bloquear `pcb.py check` sobre placas más grandes. Los hashes se calculan por bloques.
CRG usa SQLite backup transaccional; su hash lógico incluye WAL y permanece estable
tras checkpoint. Graphify 0.8.47 comprueba mtime y recarga antes de consultar.
Un lock impide builds simultáneos; comprobar procesos antes de retirarlo tras una caída.

El grafo hardware sale de netlist XML KiCad. No modela física/impedancias/retornos reales.
mailpack.py arma, desde un candidato íntegro, el adjunto mínimo para el fabricante y los
borradores del correo; es local, reproducible y nunca envía. La orden de compra exige la
cotización registrada, el mismo adjunto y una autorización declarada para ese hash.
Los scripts escriben UTF-8 y los hooks JSON ASCII; los registros de comandos y los logs de KiCad
guardan rutas relativas al producto. Un preflight sin cambios calcula un snapshot por índice;
tras reconstruir alguno vuelve a comprobar todos.
ERC/DRC guarda hashes de hardware/reglas, versión, comandos e informes. release repite
checks y no crea ZIP ante fallos o cambios simultáneos. El resultado siempre es candidato:
DFM, inspección visual, adaptación al proveedor y ensayo físico son pasos adicionales.
El check devuelve un resumen acotado por grupo, severidad y tipo, mientras el
informe completo queda como artefacto; si falta un grupo esperado no aprueba.

`scripts/pcb_edit.py` ofrece un flujo acotado para reemplazos de fuentes KiCad
existentes: plan con hashes y diff breve, candidato privado, copia previa,
comprobación de revisión, escritura y comparación ERC/DRC antes/después. Una
referencia con hallazgos debe repetirse sin cambios antes de editar. Ante fallo restaura sólo
si los hashes siguen siendo los escritos por el flujo; conserva los respaldos
y marca revisión manual si hubo cambios posteriores. El lock coordina este
script, no la GUI ni escrituras directas del MCP. Uso y límites: [edición
preparada](pcb-edit.md).

README.html se genera desde README.md con hash de la fuente, estilos y scripts locales.
No necesita conexión/hosting. Ambas ediciones se incorporan al ZIP.

## Preparación opcional del puesto Windows

INICIAR.cmd añade `-OfferEditor`: antes de las herramientas del producto,
`scripts/setup-workspace.ps1` ofrece Codex, Claude, ambas extensiones o continuar
sin editor. Detecta VS Code/Git y enumera extensiones por su CLI oficial; instala
sólo faltantes con identificadores explícitos (winget y Marketplace) después de
aceptar la lista. No configura cuentas ni identidad Git. La omisión de Git conserva
el recorrido sin historial si no está disponible. No crea commits ni repos remotos.
CI y entrada redirigida no preguntan ni instalan estas aplicaciones; NoAgent,
SkipInstall y DryRun omiten la oferta. La ruta no interactiva del helper exige
AcceptInstall; DryRun muestra el plan y no instala. Fallos de detección o instalación
no se anuncian como éxito. Esta capa opcional es independiente del bootstrap/MCP.
