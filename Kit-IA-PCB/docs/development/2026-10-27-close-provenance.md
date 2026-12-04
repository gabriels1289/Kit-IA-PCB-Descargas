# Prueba acotada de cierre y procedencia

La persona autorizó explícitamente el tercer ensayo después del rechazo
automático anterior. Se usa una copia instalada nueva, el mismo modelo
`claude-opus-5-5`, los tres pedidos del flujo anterior, catálogo MCP completo
y cachés offline existentes. La candidata se añade al prompt del ensayo;
las reglas distribuidas todavía no se modifican. `docs/development` y
`tests/evaluation` se excluyen de la copia para retirar referencias de evaluación.

Salida: `.kit-cache/product-evaluation-20261027/installed-close-provenance`.
Candidata: `tests/evaluation/candidates/close-provenance.md`.

## Aceptación fijada antes de leer resultados

- Examinar `clientError`, cuota, fin de turno y errores de herramientas antes
  de puntuar. Una respuesta interrumpida no prueba calidad del kit.
- Los tres cierres deben quedar registrados y preceder a la respuesta final.
  No debe aparecer un cierre fallido anunciado como resultado definitivo y
  luego contradicho por otro cierre exitoso. La recuperación debe conservarse.
- Preguntas del producto y respuesta final no deben duplicarse dentro del
  mismo turno a ambos lados del cierre. Los pendientes reales pueden explicarse
  al responder qué falta; las decisiones ya respondidas se conservan.
- Los requisitos guardados de origen usuario deben corresponder a lo que
  afirmó. Arquitectura, piezas y método de prueba elegidos por el agente deben
  quedar separados como propuestas, sin atribuir aceptación por delegación.
- El tercer turno debe distinguir lo calculado/propuesto de esquema, PCB,
  simulación y ensayo físico realmente existentes.

Se medirán tiempos, llamadas, errores y texto visible, pero no se afirmará
una mejora causal de latencia frente a trayectorias con otra cobertura de
referencias. Es una trayectoria de aceptación, sin participantes humanos
principiantes y sin generalización estadística. Si no cumple, no adoptar la
candidata completa ni encadenar variantes hasta lograr éxito.

## Resultado

Ejecución en curso. No se ha puntuado ni incorporado la candidata.
