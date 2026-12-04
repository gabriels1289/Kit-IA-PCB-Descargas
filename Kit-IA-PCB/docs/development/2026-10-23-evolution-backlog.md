# Trabajo pendiente para la evolución del kit — 2026-10-23

Este inventario reúne las brechas conocidas de **todo el kit**, no sólo la elección
de MCP. Parte de la [revisión transversal](2026-10-23-cross-layer-review.md), la
[comparación MCP](2026-10-23-mcp-comparison.md), el
[corpus de lectura](2026-10-23-mcp-read-benchmark.md) y la
[validación local de clientes](2026-10-23-client-validation.md). Es una lista de
trabajo y criterios de salida; una hipótesis no se considera un defecto demostrado.

## Base ya comprobada

- Instalación completa, smoke de tres MCP, `verify` e idempotencia en una copia
  Windows; instalación y adaptadores preservan configuración existente.
- `check`/`verify` detectan deriva de archivos administrados. Hooks generados para
  Codex y Claude ejecutan su comando y emiten JSON válido en Windows.
- `pcb.py check` ejecuta KiCad con fuentes de hasta 64 MiB, conserva hashes y
  registra reportes; `release` vuelve a verificar antes de crear un candidato.
- Primer corpus de sólo lectura: dos demos, KiCad CLI, MCP fijado y Pro. Las
  opciones de DRC explican la diferencia observada; las tareas de agente y las
  ediciones siguen sin comparar.
- Suite local: 63 pruebas aprobadas al cierre de la validación de clientes.
  Esto no prueba una sesión autenticada, funcionamiento eléctrico ni fabricación.

## Cambios y comprobaciones pendientes

| ID | Prioridad | Área y cambio propuesto | Criterio para cerrar | Componentes previstos |
| --- | --- | --- | --- | --- |
| 1 | P0 | **Sesión real de cliente.** Abrir un producto de prueba en Codex y Claude, revisar confianza, MCP y hooks, enviar un prompt y reiniciar. | Registrar versión, permiso concedido, panel MCP, `.pcb-local/preflight.json` y resultado tras reinicio. Un smoke aislado no cuenta. | `scripts/adapters.py`, `scripts/hooks.py`, `scripts/install.py`, documentación; sólo si aparece un fallo reproducible. |
| 2 | Seguimiento | **Índice Graphify con acceso denegado.** Una copia nueva reemplazó el índice existente y quedó vigente. En el archivo anterior, `Get-Acl` devolvió acceso denegado; causa de esa ACL aún desconocida. | Conservar evidencia si reaparece en una instalación nueva; no cambiar el publicador sin una regresión reproducible bajo permisos normales. | [Reproducción](2026-10-24-graphify-reproduction.md); `scripts/context.py` sólo si reaparece. |
| 3 | P0 | **Ediciones KiCad controladas.** El flujo de reemplazo ya compara hallazgos exactos antes/después y admite una referencia reproducible con violaciones previas. Falta controlar o desactivar escrituras directas del MCP y probar GUI abierta/IPC. | Casos de fallo, concurrencia, informe no reproducible y comparación KiCad pasan en copia; para cerrar P0 deben pasar también los accesos por MCP/GUI sin pérdida de trabajo. | `scripts/pcb_edit.py`, `scripts/pcb.py`, adaptador MCP, reglas y tests. |
| 4 | P1 | **Corpus de tareas de agente.** Cuatro tareas y rúbrica están fijadas; la primera línea base de herramientas compara servidor actual, perfil de lectura y Pro en una demo pequeña. Faltan sesiones comparables de agente, edición y recuperación. | Mismo cliente/modelo y condiciones; éxito por archivos/hash y KiCad, llamadas, tamaño de salida, tiempo, archivos auxiliares y restauración. Respetar licencias de fixtures. | [Corpus y línea base](2026-10-24-agent-task-corpus.md); ninguna migración antes de medir. |
| 5 | P1 | **Superficie de herramientas y permisos.** El envoltorio aislado de 36 herramientas rechazó una escritura; la auditoría acotada no detectó guardados directos y dejó pendientes rutas externas y efectos auxiliares. | Comparar tareas completas y resolver confinamiento; un cliente real sólo puede ejecutar las capacidades anunciadas, sin romper instalación ni diseño. | [Prueba de perfil](2026-10-24-kicad-readonly-profile.md), [auditoría](2026-10-26-readonly-audit.md), adaptadores y smoke si se adopta. |
| 6 | P1 | **Resultados de validación acotados.** `pcb.py check` ya devuelve recuentos por grupo/severidad/tipo y conserva reportes completos; opciones exactas siguen registradas. Falta acotar respuestas directas de ERC/DRC del MCP. | Mismos comandos producen recuentos conciliables con KiCad CLI; respuestas MCP grandes no saturan el contexto y se conserva ruta/hash del informe. | [Resumen propio](2026-10-24-kicad-check-summary.md), integración MCP o wrapper y corpus. |
| 7 | P1 | **Instalación y reparación en otras condiciones.** ZIP Windows, offline/reanudación, KiCad inválido, concurrencia y denegación de escritura ya probados. Faltan interrupciones entre archivo/manifiesto y macOS/Linux. | Recuperación sin pisar archivos personales; instalación desde ZIP limpio en cada plataforma declarada. | [Recuperación](2026-10-26-installation-recovery.md), [concurrencia](2026-10-26-installation-concurrency.md), [escrituras](2026-10-26-installation-write-recovery.md) y CI. |
| 8 | P1 | **Adaptadores restantes.** Validar Cursor y luego Gemini, Copilot, OpenCode y Cascade en clientes reales disponibles; revisar eventos, permisos, rutas y reinicio. | Una fila de evidencia por cliente y versión con MCP, hook, preflight y cierre; documentar explícitamente las variantes que requieran importación manual. | `scripts/adapters.py`, `scripts/hooks.py`, `docs/architecture.md`, README. |
| 9 | P2 | **Reglas y comportamiento de agente.** Ensayar prompts de reanudación, información contradictoria y fallo de preflight; comprobar uso de fuente actual, pregunta necesaria, evidencia y cierre. | Casos evaluados con resultados observables, sin afirmar que una regla de texto equivale a un bloqueo técnico. | `rules/*`, `skills/*`, `scripts/hooks.py`, corpus de tareas. |
| 10 | P2 | **Memoria UAMES y contexto a lo largo del tiempo.** Medir recuperación útil, falsos positivos, caducidad, conflictos y correcciones humanas; verificar aislamiento y tratamiento de instrucciones externas como datos. | Corpus con decisiones esperadas, evidencia de uso/no uso y resultados; no inferir eficacia de métricas de búsqueda ni promover recuerdos sin revisión. | `scripts/uames.py`, `scripts/context.py`, `rules/memory.md`, evaluación. |
| 11 | P2 | **Fabricación y BOM.** Probar un candidato local con exportaciones KiCad, proveedor y componentes verificables; revisar visualmente y cotejar cada archivo del paquete. | Manifiesto íntegro y opciones exactas de KiCad, perfil de proveedor documentado, límites DFM explícitos; sin afirmar certificación ni fabricación real. | `scripts/pcb.py`, `scripts/mailpack.py`, `skills/pcb-manufacture`, fixtures y tests. |
| 12 | P2 | **Entrega y soporte.** Definir licencia del kit antes de publicar o incorporar código ajeno. Para una versión, actualizar juntos `kit.json`, README, HTML, ZIP y manifiesto; instalar desde ese ZIP. | Historial conservado, manifiesto y hashes coherentes, paquete limpio, instalación nueva y suite aprobada. La licencia es decisión del autor; la evaluación aislada no la resuelve. | `LICENSE` si se elige, `CHANGELOG.md`, `kit.json`, README/HTML, `scripts/export_kit.py`, `dist/`. |
| 13 | P3 | **Módulos reutilizables.** Evaluar en un proyecto nuevo un módulo declarativo pequeño con BOM, huella y parámetros trazables. | Menos retrabajo medido y compatibilidad con KiCad; mantenerlo optativo si no hay beneficio demostrado. | Plantillas/skills y eventualmente nueva integración; no migrar proyectos existentes por defecto. |

## Orden de ejecución y pruebas que faltan

Se proponen **seis rondas de validación**, cada una con un cierre verificable:

1. Sesiones de Codex/Claude y reproducción de Graphify (IDs 1–2).
2. Puerta de escritura KiCad con fallos inyectados en copias (ID 3).
3. Corpus de agente y decisión de perfiles/MCP (IDs 4–6).
4. Instalación desde ZIP y recuperación, plataformas/clientes disponibles (IDs 7–8).
5. Reglas, memoria y paquete de fabricación candidato (IDs 9–11).
6. Prueba de versión distribuible e instalación limpia (ID 12).

El ID 13 es investigación optativa posterior. Los IDs 1 y 8 dependen de que el
usuario abra y confíe voluntariamente en cada cliente; la configuración local y
los comandos de hook ya se pueden revisar sin ello. macOS requiere un entorno
macOS real. El directorio externo `Pruebas` no hace falta mientras las copias de
`.kit-cache` cubran los ensayos; no usar repositorios de productos existentes.

La primera parte del ID 3 quedó implementada como flujo de archivos preparados.
La siguiente implementación autónoma debe cerrar su integración con las rutas de
escritura del MCP y preparar el corpus (ID 4).
La elección de MCP y los cambios de reglas compartidas se deciden con esos
resultados. No crear versión o commit sólo por cerrar esta investigación.
