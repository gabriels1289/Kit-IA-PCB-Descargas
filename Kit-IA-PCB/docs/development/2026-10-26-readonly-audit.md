# Auditoría acotada del perfil MCP de lectura — 2026-10-26

## Inspección realizada

Se analizaron los archivos Python de `mcp-server-kicad==0.20.1` instalados en
la copia de investigación, tomando las 36 funciones de la lista cerrada del
envoltorio experimental. Distribución: 13 de esquemático, 11 de placa, 8 de
proyecto, 2 de símbolos y 2 de huellas.

Un recorrido AST siguió funciones locales e importaciones relativas resolubles
y buscó guardados, escrituras, reemplazos, borrados, creación de carpetas y
procesos externos. No detectó guardados directos en esas rutas. La única
ejecución de proceso encontrada fue `get_version` → `_run_cli` → `_spawn_cli`,
que ejecuta `kicad-cli version --format about`. Se inspeccionaron manualmente
esa ruta, `check_placement`, `validate_board` y `get_footprint_bounds`.
Las tres últimas calculan resultados sobre la representación de placa sin
persistirla. Los resultados y un manifiesto de hashes de los módulos analizados
están en `.kit-cache/readonly-static-audit-20261026*.json`.

## Límites encontrados

1. KiCad CLI puede crear su directorio de datos de usuario incluso al consultar
   la versión. El servidor tiene además un fallback de `KICAD_DOCUMENTS_HOME`
   hacia datos locales del usuario si KiCad aborta al arrancar. «Lectura de
   fuentes» no implica cero escrituras auxiliares en el equipo.
2. Las herramientas aceptan rutas de archivo; el envoltorio experimental filtra
   nombres de herramientas, pero no impone confinamiento al proyecto. El texto
   de las reglas no sustituye ese control.
3. El recorrido AST no cubre código de dependencias, importaciones dinámicas,
   todos los métodos de objetos ni efectos de procesos externos. No es una
   demostración de ausencia de efectos secundarios.
4. La validación geométrica de posición usa el origen de la huella para ciertos
   controles de borde/keepout. No acredita todo el cuerpo/courtyard ni sustituye
   ERC/DRC y revisión visual.

## Recomendación de integración

La evidencia permite continuar el perfil como experimento. Antes de ofrecerlo
en el instalador, definir confinamiento de rutas y salidas auxiliares, probar
sus consultas con bibliotecas portables y reemplazar la dependencia silenciosa
de `_tool_manager._tools` por una frontera comprobable. Un proxy con lista
cerrada que filtre descubrimiento e invocaciones por igual es una opción a
evaluar; aún no se ha implementado ni elegido para distribución.

Se mantiene la decisión de no modificar el perfil predeterminado hasta ejecutar
tareas comparables de agente y comprobar que el flujo de diseño sigue siendo
útil. Esta inspección no cierra el control de escrituras directas MCP del
inventario general.
