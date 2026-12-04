# Recuperación de lotes KiCad — 2026-10-26

## Cambio

La restauración preparada ahora comprueba todos los destinos y todas las
copias previas antes de reemplazar el primer archivo. Si una copia está dañada,
el lote se conserva aplicado y se marca `needs-manual-review`; no se restaura
sólo una parte por descubrir el respaldo dañado a mitad de recorrido.
La reversión de un `apply` fallido hace la misma comprobación de respaldos.

Al terminar un `restore`, el snapshot de hardware debe coincidir con el
snapshot original del plan. Un cambio externo o una escritura inesperada
impide devolver `restored`, conserva el contenido observado y deja revisión
manual. Se retiró un argumento de ruta de respaldo que ya no se utilizaba.

## Evidencia y límites

Las pruebas en copias bajo `.kit-cache/tests` verifican un segundo respaldo
dañado y un cambio externo durante la restauración. En el primer caso no se
restaura ningún archivo; en el segundo no se anuncia éxito ni se intenta
sobrescribir el cambio externo. La suite completa de 80 pruebas pasó después
del ajuste de restauración y de la prueba de reanudación del instalador.

Un fallo de E/S o un proceso terminado por fuerza durante varios reemplazos
puede dejar un lote parcial: se conservan respaldos y se exige revisión manual.
El lock sigue coordinando sólo este script; no bloquea KiCad GUI o MCP externos.
No se modificó un producto real, no se creó commit ni versión nueva.
