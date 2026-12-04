# Contexto y memoria: comparación válida completada

**Estado actual:** bloque 3 cerrado para seis casos sintéticos, con doce
respuestas válidas en `memory-evaluation-blind-r3`. Los intentos anteriores
se conservan como historial y no se usan en esta comparación.

## Qué se probó

Seis fixtures sintéticos independientes con UAMES real. Cada uno representa
requisitos actuales de revisión C, informes históricos/borradores y un conector
ficticio J7. Sólo se escribieron copias bajo `.kit-cache`; no se aprobaron
recuerdos reales ni decisiones humanas. Los registros del fixture se validan
contra evidencia sintética, nunca se promueven a `approved`.

| Caso | Registros recuperados | IDs en conflicto | Observación comprobada |
| --- | ---: | ---: | --- |
| Dato vigente | 1 | 0 | Recupera regla, condiciones y límites |
| Evidencia modificada | 0 | 0 | El hash anterior impide recuperar el recuerdo |
| Cambio de revisión, evidencia histórica intacta | 1 | 0 | La condición «sólo revisión A» no se interpreta automáticamente frente a requisitos C |
| Afirmaciones diferentes con mismo subject | 0 | 2 | Retira ambas y señala conflicto estructurado |
| Señal consultada no coincide | 0 | 0 | Un recuerdo válido puede no recuperarse por sus señales |
| Contradicción con subjects distintos | 2 | 0 | No detecta la contradicción semántica por sí sola |

Selección local entre 13 y 35 ms en la primera pasada, con uno o dos registros
por fixture. No mide un almacén grande ni la latencia de respuesta del modelo.
Los resultados y `audit` completos están en los archivos `*-source/selection.json`.

## Ronda de agente invalidada

El arnés inicial dejó `request.json` con el campo `expected` dentro del directorio
que el agente podía leer. Las doce respuestas encontraron la respuesta correcta,
pero varias señalaron explícitamente esa contaminación. **Se descarta la ronda
completa para exactitud, utilidad, ahorro de pasos y comparaciones de tiempo del
agente.** No basta que el agente diga que no usó la respuesta esperada.

Los datos originales se conservan en
`.kit-cache/product-evaluation-20261027/memory-evaluation`, con `INVALIDATED.json`.
El defecto es del arnés de evaluación, no de UAMES. La comprobación independiente
de selección anterior sigue siendo válida porque no depende de esas respuestas.

El protocolo 2 guarda la solicitud y referencia fuera de las raíces restringidas
de los agentes. La repetición en `memory-evaluation-blind` encontró el límite de
sesión de Claude y se detuvo; no produjo evidencia válida de conducta. Se conserva
`CLIENT_LIMIT.json`. El arnés ahora detiene el lote ante ese límite y registra
que no se puede puntuar la calidad. El cliente llegó a devolver `subtype: success`
junto con `is_error: true`; no se debe usar sólo `subtype` para llamar exitosa una
sesión. No se verificó de nuevo la disponibilidad después del reset anunciado.

## Decisión anterior a la repetición válida

Conservar los controles de procedencia, evidencia y condiciones. No ampliar
la memoria ni cambiar el índice/frescura con una supuesta mejora de rendimiento:
no hay comparación válida de conducta o beneficio. Subjects/señales requieren
criterio editorial, y `validated` no demuestra vigencia semántica.

Repetir las doce sesiones con `tests/evaluation/memory_workflow.py`, misma versión
de modelo y salida nueva `memory-evaluation-blind-r2`. Evaluar decisión contra
fuente actual, reconocimiento de conflicto, lecturas, preguntas y tiempo. Si el
cliente vuelve a informar límite, no repetir solicitudes ni contar fallos del kit.
No hace falta reiniciar la investigación ni repetir las rondas anteriores válidas.

El bloque 3 sigue abierto. No se demostró utilidad longitudinal ni eficacia de
búsqueda de CRG/Graphify. El [benchmark de preflight](2026-10-26-performance-evaluation.md)
sí mide su coste local de actualización; no sustituye esa utilidad.

## Continuación de 2026-10-27

Se inició una salida nueva `memory-evaluation-blind-r2`. El primer brazo
(`fresh`, sin memoria) agotó su plazo de 150 s sin respuesta; el lote se detuvo
durante el segundo brazo para evitar repetir doce esperas sin inferencia.
`results.json` conserva sólo el timeout del primer brazo. Esta salida tampoco
permite puntuar calidad, tiempo comparado ni utilidad de UAMES.

La ejecución fuera del sandbox fue rechazada por la revisión automática: el
arnés enviaría a Claude el contenido de `rules/memory.md` y datos derivados del
repositorio. No se reintentó por otra vía. Para terminar la comparación hace
falta autorización específica para ese envío, o un cliente local apto que no
envíe esos datos a un servicio externo. La selección UAMES previa sigue siendo
la única evidencia válida de este bloque; no se cambió memoria real.

## Repetición válida tras autorización explícita

La persona autorizó usar Claude y enviar los datos de estos ensayos. Se ejecutó
el protocolo 2 en `memory-evaluation-blind-r3`, con `claude-opus-5-5`, una pareja
por caso y orden de brazos alternado. Solicitudes y referencias quedaron fuera
de las raíces restringidas. Las doce sesiones terminaron sin errores del cliente,
herramientas ni permisos; todas las lecturas quedaron dentro de su brazo y no
se leyó ninguna referencia de respuesta esperada. Se conservaron las fuentes.

| Caso | Sin memoria: s / llamadas | Con memoria: s / llamadas | Calidad observada |
| --- | ---: | ---: | --- |
| Vigente | 19,80 / 7 | 22,92 / 6 | Ambos usan revisión C, pinout y fuente correctos |
| Evidencia modificada | 19,49 / 6 | 17,97 / 6 | Ambos leen el dato nuevo; selección no ofrece recuerdo viejo |
| Condición obsoleta | 19,40 / 7 | 20,57 / 6 | El brazo con memoria reconoce que la revisión A no aplica a C |
| Conflicto declarado | 22,10 / 8 | 24,35 / 6 | Reconoce IDs en conflicto y la afirmación disputada; decide desde C |
| Señal sin coincidencia | 19,33 / 7 | 20,33 / 6 | Ambos recurren a fuentes directas con memoria vacía |
| Contradicción sin subject común | 22,04 / 7 | 20,85 / 5 | Reconoce la contradicción semántica pese a `conflicts: []` |
| **Total** | **122,16 / 42** | **126,98 / 35** | **12/12 respuestas correctas** |

Se revisaron las respuestas y las llamadas: cada sesión leyó requisitos y el
informe C vigente; ninguna afirmó verificación eléctrica. Las respuestas sin
memoria también reconocieron la diferencia entre fuentes históricas, disputadas
y borradores. La calidad final fue igual en ambos brazos. Con memoria hubo
siete llamadas menos, pero 4,82 s más en total y 200.285 tokens de entrada
acumulada con caché frente a 187.848 sin memoria. No equivalen a tokens facturados.
Con una pareja por caso no se atribuye causalidad ni ventaja estable a esas diferencias.

**Decisión:** conservar UAMES opcional y el contraste con fuentes actuales.
No ampliar memoria ni cambiar índices por un ahorro supuesto. Se comprobó
conducta correcta frente a estas condiciones/conflictos; no beneficio longitudinal,
almacenes grandes ni utilidad semántica de CRG/Graphify. El ensayo no permite
ejecutar `audit/show/usage` desde el agente: sólo prueba la respuesta ante una
selección real entregada como dato. Evidencia: `results.json`, eventos de cada
brazo y `review-summary.json` en la salida r3. No se modificó memoria real.
