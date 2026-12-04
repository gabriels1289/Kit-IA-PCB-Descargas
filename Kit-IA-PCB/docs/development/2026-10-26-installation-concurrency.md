# Configuración modificada durante la instalación — 2026-10-26

## Problema y cambio

El bootstrap construye su plan antes de instalar dependencias. Si la persona
editaba un archivo compartido durante esa espera, el plan anterior podía
sobrescribir esa edición con contenido calculado antes de la descarga.

`Plan` ahora registra hashes de los bytes leídos, incluida la versión del
manifiesto de instalación. Rechaza cambios durante la construcción del plan
y vuelve a comprobar las entradas antes de copiar respaldos y antes de
escribir. Un lock `.pcb-local/install.lock` coordina los escritores del kit;
un plan creado antes de otra instalación se rechaza por manifiesto obsoleto.
No se elimina un lock que ya pertenecía a otro escritor. Si queda tras una
caída, comprobar primero procesos y archivos antes de retirarlo manualmente.

## Evidencia

- Pruebas de comportamiento: edición de `.mcp.json` mientras se preparan
  dependencias, dos planes sobre el mismo manifiesto y lock preexistente.
  También pasaron las pruebas existentes de preservación de servidores en
  todos los adaptadores y de configuración personal.
- Ensayo con dos procesos Python reales en
  `.kit-cache/install-concurrency-20261026-b`: el primero preparó el plan;
  el segundo modificó `.mcp.json`; al continuar, el primero terminó con 2.
  La edición se conservó, no se creó configuración/manifiesto y el lock propio
  quedó liberado.
- En la copia instalada `.kit-cache/install-offline-20261026/product`, con
  uv en modo offline: `apply=0`, `verify=0`, plan posterior vacío, servidor
  personal conservado y lock liberado. Registros `lock-recheck-*` junto a la
  copia. El control no impidió una instalación normal.

## Límites

El lock sólo coordina los scripts que lo respetan. Los hashes reducen la
ventana de sobrescritura, pero un editor externo no participa en una operación
atómica de comparación/reemplazo. Un fallo de E/S o terminación forzada durante
varios archivos puede dejar configuración parcial y requerir restauración
selectiva desde los respaldos. Este cambio no declara una transacción de
sistema de archivos completa ni altera configuraciones globales.
