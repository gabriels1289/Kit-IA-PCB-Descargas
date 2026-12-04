# Resumen acotado de ERC/DRC — 2026-10-24

`scripts/pcb.py check` ahora devuelve para cada informe `total`, recuentos por
grupo/severidad y los diez tipos más frecuentes, con `moreTypes` para indicar
omisiones. Conserva los JSON completos, sus hashes y los comandos exactos en
`docs/verification/runs/`. Un informe ausente o sin grupos esperados impide
marcar el check como aprobado y deja `reportError` en el resultado.

La prueba sintética cubre ERC y los tres grupos de DRC, el límite de diez tipos
y un informe incompleto. En KiCad CLI 10.0.6, la demo pequeña produjo 2
hallazgos ERC y 10 DRC; el resumen identificó 8 violaciones de placa y 2 de
paridad. `passed=false` refleja esos hallazgos preexistentes. Los informes
completos y sus hashes permanecieron disponibles; no se alteraron fuentes.
Tras el cambio, `python -m unittest discover -s tests -q` aprobó 77 pruebas.

Este cambio reduce la salida del **check propio del kit**. Las respuestas
directas de `run_erc`/`run_drc` en servidores MCP ajenos pueden seguir siendo
grandes; medir y acotar esa ruta requiere integración o perfil específico.
