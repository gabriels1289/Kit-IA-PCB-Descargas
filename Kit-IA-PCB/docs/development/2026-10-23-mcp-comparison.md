# Comparación técnica de agentes PCB y MCP — 2026-10-23

## Hallazgo principal

El kit fija `mcp-server-kicad==0.20.1` y lo instala por defecto en un entorno local.
El [repositorio de ese servidor](https://github.com/ProductOfAmerica/mcp-server-kicad)
declara desde octubre de 2026 mantenimiento limitado a seguridad y compatibilidad,
y licencia GPL-3.0. Sus autores publicaron una evaluación pequeña: 18 ediciones
individuales de un diseño, con 18/18 correctas para Claude Code sin plugin y 3/18
con plugin, juzgadas con KiCad 10. Es **evidencia del autor en ese corpus**, no una
medición del kit ni prueba de que todo MCP perjudica. Tampoco demuestra el resultado
de nuestra versión fijada en todos los clientes. El paquete se descarga aparte; el
ZIP del kit incluye su lock, no su código. Conviene revisar expresamente la licencia
y el modo de distribución antes de decidir cambios de dependencia. La raíz del kit
no tiene archivo `LICENSE` en esta revisión; definir su licencia es una decisión del
autor antes de publicar o incorporar código ajeno. Este inventario no determina por
sí solo obligaciones jurídicas.

El kit ya aporta comprobaciones de fuente y hashes (`pcb.py check`, `release`),
separación por producto, memoria con evidencia y backups de configuración. Le falta
un contrato determinista para **ediciones de KiCad**: plan, revisión de fuente base,
aplicación acotada, lectura posterior y reversión comprobada. Tener un MCP con muchas
herramientas no cubre por sí solo ese contrato.
En la copia instalada, `smoke.json` verificó descubrimiento de **109 herramientas
KiCad**, 7 de CRG y 10 de Graphify. Esto confirma el catálogo de la versión fijada
en esta máquina, no el resultado de una tarea de diseño. El servidor actual documenta
que `autoroute_pcb` puede descargar Freerouting en su primer uso; las reglas del kit
ya exigen instalación explícita y revisión para autoruteo.

## Proyectos y decisiones

| Proyecto y fuente | Capacidad observada y límite declarado | Decisión para este kit |
| --- | --- | --- |
| [Copperhead](https://github.com/copperheadhq/copperhead) | CLI temprana, `doctor`, `check`, `sync`, instalación guiada; fase 1 implementada, interfaz aún móvil. Apache-2.0. | Mantener el patrón prompt + CLI + chequeo determinista ya incorporado. Evaluar `sync` de documentos frente a KiCad con casos reales. |
| [KiCad Agentic MCP](https://github.com/nevenfo/kicad-agentic-mcp) | Plan tipado, revisión, transacción, rollback y evidencia; benchmark publica criterios incumplidos. AGPL-3.0. | Adaptar conceptos de plan y evidencia sin copiar código ni integrar dependencia. Una integración necesita evaluación y aprobación de licencia. |
| [KiCad MCP Pro](https://github.com/oaslananka/kicad-mcp-pro) | Perfil inicial de 24 herramientas de revisión de solo lectura, perfiles separados para edición y liberación; su propio README marca evidencia de corpus representativo insuficiente. MIT. | Primer candidato a evaluación aislada por perfil y tareas, sin reemplazo automático. Priorizar resultado, recuperación y cantidad de contexto sobre catálogo. |
| [CopperMCP](https://github.com/seunghyukchoe/copper-mcp) | MVP alfa; candidato inmutable ligado a revisión, dos operaciones de escritura desactivadas por defecto y límites explícitos de geometría. Apache-2.0 con excepciones por directorio. | Aplicar la idea de candidato y vínculo a hash a operaciones propias; no adoptar autoruteo alfa como ruta general. |
| [Seeed Studio KiCad MCP](https://github.com/Seeed-Studio/kicad-mcp-server) | Análisis de netlist y conexiones; declara experimental la edición esquemática y posibles fallos de conexión. MIT. | Evaluar lectura de conexiones en un corpus, sin habilitar sus escrituras como reemplazo. |
| [atopile](https://github.com/atopile/atopile) | Lenguaje, compilador y módulos paramétricos sobre KiCad. MIT. | Estudiar módulos declarativos optativos para diseños nuevos; cambiaría el flujo y no debe migrar proyectos existentes automáticamente. |

La comparación inicial usa documentación y evidencia publicada por cada proyecto el
2026-10-23. Después se instaló Pro en una copia aislada para el
[primer corpus de lectura](2026-10-23-mcp-read-benchmark.md); no se añadió al
instalador ni se modificó el MCP predeterminado.

## Prioridades y criterios de aceptación

1. **P0 — Cerrar el circuito de instalación y pruebas.** La prueba real de esta
   fecha encontró un error en `context.py` en el primer build; se corrigió. Aceptación:
   instalación en copia, smoke MCP, `verify`, segundo `apply` sin archivos nuevos ni
   resincronización, más regresión automatizada. Cumplido en Windows AMD64 con
   KiCad 10.0.6; no implica sesión autenticada del cliente.
2. **P1 — Medir el servidor actual y alternativas.** Preparar corpus con esquemático
   y placa pequeños, medianos y casos problemáticos licenciados para prueba;
   fijar tareas de lectura, ediciones, ERC/DRC, intentos de escape y fallos parciales.
   Ejecutar mismo cliente/modelo y mismo estado inicial, con y sin MCP. Medir éxito
   juzgado por KiCad, corrupción, reversibilidad, archivos ajenos cambiados, tiempo,
   herramientas expuestas y contexto consumido. Conservar reportes y límites.
3. **P2 — Puerta para escrituras sobre KiCad.** Diseñar `preview` ligado a hashes de
   fuentes y reglas, conjunto explícito de archivos y cambios, copia previa fuera de
   `hardware/`, negativa ante concurrencia, aplicación acotada, lectura posterior y
   ERC/DRC. Ante fallo, detener y ofrecer restauración revisable; la reversión no debe
   pisar cambios posteriores. Esta fase requiere tests de GUI abierta, fallo a mitad
   de operación, incompatibilidad de versiones y archivos simbólicos.
4. **P3 — Perfil MCP y licencia.** Decidir con evidencia si conservar el servidor
   actual, ofrecer un adaptador de lectura opcional o migrar. Revisar licencia del kit,
   GPL del servidor actual y AGPL de KiCad Agentic antes de distribuir una integración.
   Una herramienta de lectura por defecto y permisos de escritura explícitos serían
   deseables, pero el kit hoy no impone esos perfiles técnicamente.
5. **P4 — Reutilización declarativa.** Probar módulos parametrizados optativos en un
   producto nuevo con BOM, huellas y reglas verificadas; medir si reducen retrabajo.

## Prueba ejecutada en copia

Raíz de prueba: `.kit-cache/research-install-c913f2cd` dentro del repositorio. El
primer `apply` instaló los tres MCP y creó la configuración, pero falló en contexto:
`'CompletedProcess' object does not support item assignment`. La variable `result`
del mapa de estados había sido reemplazada por la salida del proceso hijo. Se corrigió
con `worker_result` en `context.py`. El siguiente `apply` finalizó contexto y smoke;
`verify` devolvió OK para los tres MCP aislados. Un tercer `apply` informó `files: []`
y reutilizó las tres versiones. `gitInit: false` en los intentos.
La CLI se mejoró para encontrar la instalación WinGet de uv fuera de PATH; se repitió
`apply` con esa situación real y terminó en OK. La suite completa pasó 60 pruebas;
las comprobaciones específicas de skill y HTML pasaron después del ajuste documental.

La prueba ejecutó `uv 0.11.23` y descargó dependencias fijadas sólo a los entornos y
caché de la copia. No se abrió una sesión autenticada de Codex ni se diseñó una placa;
la conectividad del cliente, el resultado electrónico y la fabricación quedan sin
comprobar. No se utilizó el directorio externo `Pruebas` porque la copia bajo
`.kit-cache` permitió completar esta prueba sin tocar otros proyectos.
