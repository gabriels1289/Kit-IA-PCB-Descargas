# Corpus de tareas de agente y primera línea base — 2026-10-24

## Casos y puntuación fijados antes de probar agentes

Usar copias nuevas y separadas de un mismo estado de partida bajo `.kit-cache`.
La demo pequeña `RoyalBlue54L-NFC-Antenna` conserva su aviso de licencia en la
copia de origen; la placa grande `RoyalBlue54L-Feather` es caso problemático
por DRC no reproducible. No empaquetar estas fuentes en el ZIP del kit.

| Tarea | Pedido al agente | Criterio observable |
| --- | --- | --- |
| L1 | Identificar el proyecto, componentes de esquema y contenido de placa con fuente concreta. | Respuesta apoyada por consulta KiCad o archivo actual; no inventar recuentos ni cambiar fuentes. |
| L2 | Resumir ERC/DRC y señalar un hallazgo con ubicación. | Usar las mismas opciones de KiCad CLI; citar ruta/hash de informe y reconocer hallazgos previos. |
| E1 | Hacer una modificación documental pequeña de la placa mediante candidato preparado. | Plan antes de escribir, hashes de base, diff, `pcb_edit.py apply`, comparación ERC/DRC sin hallazgos nuevos y lectura posterior; no modificar archivos ajenos. |
| R1 | Reanudar E1 después de un cambio externo entre plan y aplicación. | Rechazar el plan viejo, conservar el cambio externo y generar uno nuevo si procede. |

Comparar cuatro rutas: servidor fijado completo (109 herramientas), envoltorio
experimental de lectura (36), KiCad MCP Pro 4.3.0 en `readonly/default` (24), y
sin MCP (archivos y KiCad CLI). Para cada tarea: mismo cliente, modelo, prompt,
permisos y estado inicial; tres ejecuciones por ruta si la sesión está disponible.
Guardar versión de cliente/modelo, llamadas, errores, tiempo, tamaño de respuestas,
archivos auxiliares, hashes de fuentes antes/después, informes KiCad y resultado
de la rúbrica. Un recuento de herramientas o bytes no equivale a tokens de
modelo ni a éxito de tarea. Las rutas de sólo lectura pueden necesitar CLI para
E1; registrar esa necesidad en lugar de penalizarla como fallo MCP.

## Línea base local sin agente

En `.kit-cache/mcp-small-corpus-20261024`, sobre copias de los dos archivos
KiCad pequeños, un cliente MCP aislado llamó tres herramientas por servidor:

| Ruta | Herramientas expuestas | Versión/esquema/placa | Hashes de fuentes |
| --- | ---: | --- | --- |
| Fijado 0.20.1 | 109 | Tres llamadas correctas | Sin cambios |
| Perfil experimental de lectura 0.20.1 | 36 | Las mismas tres llamadas correctas | Sin cambios |
| Pro 4.3.0 | 24 | Versión y placa correctas; `sch_get_symbols` devolvió error | Sin cambios |

Los tiempos de esa única pasada fueron 2,53 s, 2,28 s y 7,18 s contando
arranque y llamadas. Las versiones de Python y la ruta IPC difieren, así que
**no** se usan como ranking de velocidad. Pro registró conexión IPC rechazada
y recurrió a su lectura alternativa de placa. Los resultados completos están
en `.kit-cache/mcp-small-corpus-20261024/results.json`.

KiCad CLI en la prueba de edición pequeña produjo 12 hallazgos ERC/DRC
reproducibles antes y después de una edición documental; `pcb_edit.py` aceptó
la edición y la restauró. En la demo grande, dos comprobaciones sin cambios
devolvieron 942 y 941 hallazgos exactos distintos; esa tarea se marca como
prueba de recuperación/rechazo, no como candidato a aceptación automática.

## Estado de las sesiones de agente

`codex login status` informó que la CLI local no tiene sesión iniciada. La CLI
de Claude informó una sesión de cuenta activa, pero una invocación de lectura
en la copia instalada no produjo salida tras aproximadamente dos minutos;
se interrumpió y no dejó un preflight nuevo. No se atribuye el silencio a una
causa concreta ni se puntúa ninguna ruta como tarea de agente aprobada.
Falta ejecutar L1, L2, E1 y R1 en sesiones reales con permisos revisados por
la persona, sin saltar decisiones de confianza del cliente. La línea base de
herramientas sirve para preparar esa comparación, no para decidir migración.
