# Cierre parcial de edición preparada KiCad — 2026-10-23

Este cierre describe la primera implementación. El flujo vigente incorpora
la [comparación de hallazgos](2026-10-24-pcb-edit-comparison.md) y el
[control de restauración](2026-10-26-edit-recovery.md) posteriores.

## Cambio

`scripts/pcb_edit.py` recibe un manifiesto de candidatos bajo
`.pcb-local/edit-candidates/` y crea un plan con hashes de todas las fuentes
hardware, archivos exactos y diff textual acotado. `apply` comprueba esos hashes,
usa un lock propio, guarda originales fuera de `hardware/`, reemplaza sólo
archivos KiCad existentes y ejecuta `pcb.py check`. Si la validación falla,
restaura únicamente cuando las fuentes siguen teniendo los hashes escritos por
esta operación; si hubo un cambio posterior, deja respaldos y marca
`needs-manual-review`. `restore` exige el snapshot posterior completo.
La [guía de uso](../pcb-edit.md), la skill de diseño y la arquitectura describen
el alcance y las restricciones.

## Evidencia

- Ocho pruebas nuevas cubren plan/aplicación/restauración, cambios en fuentes o
  candidato, rechazo de rutas fuera de las carpetas autorizadas, fallo de KiCad,
  fallo en la segunda escritura, respaldo incompleto, restauración interrumpida
  y conservación de trabajo concurrente.
- `python -m unittest discover -s tests -q`: **71 pruebas aprobadas**.
- Prueba con KiCad 10.0.6 en `.kit-cache/pcb-edit-live-20261023`: se preparó
  una versión candidata de `RoyalBlue54L-Feather.kicad_pcb`; ERC y DRC devolvieron
  código 5 por hallazgos preexistentes, `stable=true`, la aplicación terminó
  `reverted` y los hashes originales de hardware quedaron intactos.

## Límite y continuación

Esta puerta sólo cubre reemplazos iniciados por su CLI. Un cliente puede invocar
herramientas de escritura del MCP o editar desde KiCad GUI por fuera del script.
El lock no impide esas rutas; una GUI abierta o cambios simultáneos todavía
pueden exigir revisión manual. El check requiere cero hallazgos para conservar
una edición, de modo que diseños con violaciones previas quedan fuera hasta
implementar una comparación explícita antes/después. No se demostró seguridad
para ediciones MCP arbitrarias ni funcionamiento eléctrico.

No se modificó un producto real, no se creó commit ni se entregó un ZIP nuevo.
