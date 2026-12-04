# Reanudación después de una escritura fallida — 2026-10-26

## Defecto reproducido

Al inyectar un `PermissionError` en la segunda escritura de una skill, los
archivos anteriores ya existían, pero el manifiesto se guardaba sólo al final
del lote. La prueba falló porque la primera skill escrita no figuraba en él.
Un reintento podía dejar ese archivo sin procedencia administrada y una futura
actualización podía tratarlo como archivo ajeno.

## Corrección y verificación

Los respaldos se preparan primero y se verifican los hashes del plan. Después
de cada archivo escrito, el bootstrap guarda un punto de recuperación del
manifiesto con los archivos realmente completados; no atribuye éxito a los
destinos todavía pendientes. El hash esperado del manifiesto se actualiza
tras las escrituras propias para seguir detectando cambios externos.

La prueba usa archivos reales en una copia de `.kit-cache/tests` e inyecta
únicamente la denegación de una escritura. Tras el fallo, la skill completada
figura en el manifiesto; el siguiente plan termina la instalación y conserva
la procedencia de todos los archivos. Una actualización posterior de esa
primera skill se planifica normalmente. También pasaron las pruebas de plan
obsoleto y restauración de configuración con bytes originales.
La suite completa final (`python -m unittest discover -s tests -q`) aprobó
**87 pruebas** en 136,5 segundos. `git diff --check` y la compilación de los
scripts modificados se incluyeron en el cierre.

## Límite

Una terminación forzada o un fallo del propio manifiesto entre reemplazar un
archivo y guardar su punto de recuperación aún puede requerir conciliación
manual. No se anuncia atomicidad de todo el lote. Los respaldos originales y
el último manifiesto válido se conservan; no se retiran archivos personales
para intentar completar una instalación.
