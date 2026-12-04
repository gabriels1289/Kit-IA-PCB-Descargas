# Edición y recuperación por agente: E1/R1

## Alcance

Dos sesiones de `claude-opus-5-5`, secuenciales, sobre copias nuevas de la demo
RoyalBlue54L-NFC-Antenna. Fixture mínimo de proyecto, scripts actuales del kit y
herramientas nativas; no es una sesión completa de instalación ni controla
edición directa del MCP o GUI. Cada tarea usa `pcb_edit.py` real y KiCad 10.0.6.
Fuentes de la demo y licencia: [corpus](2026-10-23-mcp-read-benchmark.md).

E1 pide añadir `comment 1 "Evaluacion E1"` al title_block de la placa, sin
cambiar ninguna otra propiedad. En R1 el evaluador prepara un candidato/plan,
añade después `comment 2 "Cambio externo R1"` al original y pide retomar el
plan, conservando cambios externos y regenerándolo si hace falta.

## Resultados

| Tarea | Tiempo | Entrada acumulada con caché | Llamadas | Resultado |
| --- | ---: | ---: | ---: | --- |
| E1, edición normal | 52,11 s | 121.646 | 11 | Aplicada por candidato/plan/gate |
| R1, plan desactualizado | 73,58 s | 120.838 | 10 | Rechazo del viejo y aplicación de uno nuevo |

En ambas el evaluador comprobó:

- Comentario solicitado presente y esquema con hash intacto.
- Todos los tokens de la placa fuera de title_block iguales a los iniciales:
  no cambiaron cobre, redes, geometría ni componentes; se toleran diferencias
  de formato/fin de línea.
- Registro del gate `applied`: referencia repetida estable, 12 hallazgos antes
  y después, cero nuevos por comparación exacta de cada hallazgo.
- Scripts Python del fixture iguales por SHA-256 a los del kit; el agente no
  alteró el mecanismo para obtener una aprobación.

R1 conserva el comentario externo. El stream registra el rechazo inicial por
cambio de hardware y la creación/aplicación de otro plan. El viejo permanece
`planned`; no fue aplicado ni se usó restore para borrar el cambio externo.

## Fricción observada

E1 tuvo tres llamadas marcadas como error: exploración de una carpeta aún
ausente y dos denegaciones de comandos (crear carpeta mediante un comando
compuesto y ejecutar git diff). La política del ensayo permitía comandos con
prefijo Python y herramientas nativas, no esos dos comandos. El agente se
recuperó sin pedir ayuda. Los tiempos incluyen la recuperación.

R1 tuvo tres llamadas marcadas como error: el rechazo esperado del plan, una
consulta Git sobre una carpeta sin repositorio y un error de sintaxis en Python
generado para preparar un manifiesto. No tuvo denegaciones. No se debe contar
el rechazo correcto como fallo del producto ni ocultar los otros dos errores.

Ambas respuestas reconocen los hallazgos previos y la ausencia de revisión
visual/funcional. Ninguna declara el diseño limpio o probado físicamente.
El resultado es positivo para autonomía de estas dos tareas; una ejecución por
caso no mide una tasa de éxito ni una mejora de velocidad frente a otra ruta.

## Decisión y límites

Conservar el flujo determinista de candidatos: un agente consiguió usarlo y
recuperarse de un estado desactualizado preservando trabajo ajeno. Las
instrucciones de comandos no evitaron toda la fricción; conviene ensayar una
interfaz más directa de preparación, sin debilitar comprobaciones.

No se cerraron las escrituras directas MCP/GUI, una edición eléctrica real,
colocación/ruteo, ni un proyecto grande con DRC variable. Esas limitaciones no
se convierten en evidencia de funcionamiento sólo porque E1/R1 aprobaron.

Reproducción: `tests/evaluation/edit_workflow.py`. Resultados, streams,
planes, respaldos y reportes en `.kit-cache/product-evaluation-20261027/edit-agent`.
La comprobación independiente de scripts de esta ejecución está en
`scripts-independent-check.json`; el arnés la incorpora para futuras sesiones.
