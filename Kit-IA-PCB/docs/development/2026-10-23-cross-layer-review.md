# Revisión transversal del kit — 2026-10-23

## Alcance

Esta revisión amplía la [auditoría de instalación](2026-10-23-installation-audit.md)
y el [corpus MCP](2026-10-23-mcp-read-benchmark.md). Se inspeccionaron
`scripts/install.py`, `bootstrap.py`, `adapters.py`, `preflight.py`, `pcb.py`,
las reglas, skills, arquitectura y pruebas. Las referencias externas aportan
patrones; no se integró código ni se cambió una dependencia del producto.

| Capa | Estado observado | Mejora y criterio comprobable |
| --- | --- | --- |
| Instalación y reparación | Funcional en copia Windows; idempotencia y smoke probados. | Diagnóstico de archivos administrados faltantes o desincronizados; `verify` debe fallar y `plan` mostrar archivos relativos antes de reparar. Implementado y probado en esta revisión. |
| Configuración de clientes | Adaptadores por producto para siete familias; mezcla estructural, bloques gestionados y preservación de archivos existentes. | Validar cada adaptador en una sesión real del cliente, no sólo con un cliente MCP aislado. Registrar versión de cliente, hooks aceptados y estado de conexión. |
| Reglas y permisos | `entry.md` exige preflight, evidencia y cierre; hooks intentan aplicarlo donde el cliente lo permite. `pcb-design` pide hashes, copias y lectura posterior. | Añadir una puerta determinista para escrituras KiCad, ligada a hashes y lista de archivos; probar concurrencia y restauración antes de declarar el flujo seguro. La regla actual es instrucción, no bloqueo técnico del MCP. |
| Memoria y contexto | UAMES local con estados, evidencia y aislamiento; CRG/Graphify consultan estructura; net-graph usa KiCad. | Evaluar recuperación y correcciones en sesiones reales con un corpus y falsos positivos. Mantener memoria como dato de menor confianza. |
| Validación electrónica | `pcb.py check` ejecuta ERC/DRC, paridad y hashes; release vuelve a validar. | Estandarizar opciones de KiCad (`--refill-zones`, severidades, paridad) en comparaciones; añadir inspección visual y proveedor para cualquier paquete candidato. |
| Distribución | Locks con hashes y ZIP/manifiesto de versión; esta investigación sigue sin publicar. | Antes de una entrega, repetir instalación desde ZIP limpio y actualizar conjuntamente versión, README, HTML y ZIP. |

## Hallazgos aplicados

`install.py plan` ya calculaba `fileChanges`, pero `check` los ocultaba y
`verify` no los trataba como fallo. Si faltaba `.codex/config.toml` en un
producto ya iniciado, el MCP podía pasar smoke sin que el diagnóstico marcara
la configuración pendiente. Ahora `inspect` informa `configurationSync`
como WARNING y `verify` lo eleva a ERROR. La prueba borra ese archivo en una
copia bajo `.kit-cache`, confirma ambos estados y que la inspección no lo
recrea. `apply/repair` siguen usando la preservación y el plan existentes.

El corpus MCP mostró otra distinción útil para las reglas: ambos servidores
coinciden con KiCad CLI al ejecutar las **mismas opciones**. El cambio de
`--refill-zones` explica 477 frente a 479 hallazgos de DRC en `openair-max`.
Por eso un futuro evaluador debe guardar argumentos exactos y no comparar
sólo un número final. Aun en modo de lectura aparecieron archivos `.kicad_prl`
y reportes dentro de las copias; las escrituras auxiliares también requieren
aislamiento si se promete lectura pura.

Una prueba de `pcb.py check` con la demo `RoyalBlue54L-Feather` descubrió que
el snapshot de hardware heredaba el límite de 2 MiB por archivo del índice de
contexto. Su placa de 3,6 MB se rechazaba antes de llegar a KiCad. El snapshot
ahora admite hasta 64 MiB y calcula los hashes por bloques; la indexación de
contexto conserva sus 2 MiB. KiCad volvió a ejecutar ERC/DRC sobre esa copia:
el gate devolvió `passed=false` por hallazgos preexistentes, `stable=true` y
ambos reportes; ya no falló por tamaño. La prueba automatizada cubre la
separación entre ambos límites.

## Prioridades siguientes

1. **P0 — Validación de configuración de cliente real.** Matriz mínima:
   Codex, Claude y Cursor en Windows con versión, conexión MCP, aceptación de
   hooks, preflight en un prompt y reinicio; extender a los demás clientes y
   sistemas cuando estén disponibles. La prueba de `smoke.py` no cubre esto.
   La [comprobación local de Codex y Claude](2026-10-23-client-validation.md)
   cubre configuración y comandos de hook; las aprobaciones y sesiones reales
   siguen pendientes.
2. **P1 — Puerta de edición KiCad.** Plan tipado, hashes de base y reglas,
   preview, conjunto de archivos, copia local, negativa ante cambios
   concurrentes, validación KiCad y restauración que no pise trabajo posterior.
   Probarla primero en diseños de prueba pequeños, con fallos inyectados.
3. **P1 — Corpus de tareas de agente.** Mismo cliente/modelo y estado inicial
   con MCP actual, Pro y sin MCP; incluir tareas de lectura, edición y
   recuperación. Publicar comandos y criterios; no inferir eficacia de
   recuentos de herramientas.
4. **P2 — Consistencia de reglas y memoria.** Auditar hooks por versión de
   cliente, medir la aplicación de decisiones y revisar falsos positivos de
   recuperación UAMES antes de cambiar políticas compartidas.
5. **P3 — Reutilización declarativa.** Ensayar un módulo electrónico pequeño
   con BOM/huellas verificadas y comparar esfuerzo, portabilidad y trazabilidad
   antes de introducir otro lenguaje o toolchain en el flujo principal.

Las ideas de [Copperhead](https://github.com/copperheadhq/copperhead) sobre
`doctor/check/sync` y herramientas de resultado, de
[KiCad Agentic MCP](https://github.com/nevenfo/kicad-agentic-mcp) sobre plan,
revisión y evidencia, y de
[KiCad MCP Pro](https://github.com/oaslananka/kicad-mcp-pro/blob/main/docs/configuration.md)
sobre perfiles y modos sirven como referencia de diseño. La investigación
comparativa y las decisiones de licencia permanecen en la
[comparación técnica](2026-10-23-mcp-comparison.md).

## Cierre de esta etapa

`python -m unittest tests.test_kit.KitTests.test_verify_reports_missing_managed_configuration -v`
pasó, al igual que la nueva regresión de archivos KiCad grandes. Cuatro
pruebas de integración en copias comprobaron deriva de configuración,
restauración y segunda ejecución vacía, fallback del hook sin MCP y gate KiCad
sobre una demo pequeña con hallazgos. `pcb.py check` se repitió sobre la demo
grande después del ajuste y produjo informes sin cambiar las fuentes.
La suite completa pasó 62 pruebas después del ajuste. `git diff --check` no
informó errores. No se modificó un producto real.
El comportamiento se comprobó con Python en Windows. No se verificaron
sesiones autenticadas de clientes ni macOS/Linux en esta etapa. Los cambios
siguen en «Sin publicar»: no se creó commit ni se regeneró una versión del ZIP.
