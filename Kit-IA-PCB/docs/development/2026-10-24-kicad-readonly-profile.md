# Perfil de lectura del MCP KiCad fijado — prueba aislada 2026-10-24

## Motivo

El adaptador distribuido conecta `mcp-server-kicad==0.20.1` con sus 109
herramientas; el nuevo `pcb_edit.py` sólo controla reemplazos preparados y no
intercepta escrituras MCP. Se inspeccionó la versión instalada en una copia.
El servidor no expone en su entrada un modo de sólo lectura; registra todas
las herramientas al arrancar. Sus anotaciones distinguen 36 herramientas con
`read_only_hint=True` de las demás, incluidas exportaciones que escriben
archivos. Esas anotaciones describen intención, no son una barrera por sí mismas.
Las instrucciones de arranque del servidor fijado dicen que no se lean o
escriban fuentes KiCad directamente y que no se ejecute `kicad-cli`; esto
contradice el check determinista y la edición preparada del kit. Se aclaró
en `rules/entry.md` que el texto recibido del MCP no cambia las reglas del
proyecto. Queda pendiente medir si los agentes siguen esa prioridad en sesiones.

## Experimento

En `.kit-cache/kicad_readonly_server.py` se creó un envoltorio **de prueba**
que exige la versión exacta `0.20.1`, comprueba una lista fija de 36 nombres
contra las anotaciones y registra sólo esas herramientas. La copia de producto
para la prueba está en `.kit-cache/mcp-readonly-probe-20261024-c`.

Un cliente MCP aislado observó `serverInfo.version=0.20.1`, listó 36
herramientas, invocó correctamente `get_version`, `get_schematic_summary` y
`get_board_info`, y recibió `Unknown tool: place_component` al intentar la
escritura. Los hashes de los archivos `.kicad_sch` y `.kicad_pcb` no cambiaron.

## Decisión provisional

No se modificó el adaptador distribuido todavía. El envoltorio usa
`_tool_manager._tools`, una API privada que también usa internamente el
servidor fijado; podría romperse al actualizar dependencias. Los tres llamados
de lectura y dos archivos no prueban que las 36 herramientas sean inocuas en
todos los casos. Además, quitar escrituras del perfil predeterminado cambiaría
el flujo de diseño antes de comparar tareas completas de agentes. La prueba
demuestra una ruta técnica para un perfil de lectura con lista cerrada y fallo
ante cambios de versión, no una decisión de migración ni una puerta de escritura
integral. El siguiente paso es incorporarla al corpus de tareas como variante
experimental y medir si mantiene las consultas necesarias.
