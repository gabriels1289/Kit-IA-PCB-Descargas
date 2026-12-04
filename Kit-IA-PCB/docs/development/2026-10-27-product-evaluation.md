# Evaluación de producto: rendimiento, experiencia y corrección

Actualización de continuidad: [handoff](2026-10-27-HANDOFF.md),
[memoria](2026-10-27-memory-evaluation.md),
[fabricación](2026-10-27-manufacturing-evaluation.md) y
[matriz provisional](2026-10-27-decision-matrix-draft.md). La ronda de doce
respuestas de memoria está invalidada; no sumarla a resultados válidos. La PCB
offline fue completada por el evaluador después de agotarse cuota del cliente.

Continuación de los ensayos del 26 de octubre; cierre documental del 27 de
octubre de 2026. La pregunta es qué partes del kit ayudan a resolver una tarea
correctamente, con menos espera y menos esfuerzo del usuario.

## Método y alcance

Cliente Claude CLI autenticado, modelo fijado `claude-opus-5-5`. Copias
desechables bajo `.kit-cache/product-evaluation-20261026`; ningún producto
existente fue modificado. Los arneses están en `tests/evaluation`.

Ronda inicial: 22 respuestas de texto controladas, doce con instrucciones
mínimas o el conjunto combinado de reglas, cuatro con selección de reglas por
tarea y seis con una variante de entrevista. Dos repeticiones por condición.
Sin herramientas en estos ensayos: sirven para comparar respuestas, no para
demostrar instalación, generación de archivos ni experiencia de una persona.
El conjunto combinado añade secciones de comunicación, entrevista e ingeniería;
no equivale a la carga selectiva de una sesión instalada. Por eso la comparación
principal de entrevista usa además la selección por tarea. El texto exacto de
la variante está en [candidata experimental](../../tests/evaluation/candidates/intake-brief.md);
no forma parte de las instrucciones activas del producto.

Además se ejecutó un flujo instalado de tres turnos y una pareja de primeras
entrevistas con MCP activado/desactivado. Son trayectorias exploratorias, no
estimaciones estadísticas. Las ejecuciones del modelo fueron secuenciales.
Los tokens de entrada suman los reportados en cada llamada, incluidos los
reutilizados de caché: no representan contexto único ni un importe facturado.

## Rendimiento local

[Medición detallada de preflight](2026-10-26-performance-evaluation.md): 24
ejecuciones, dos tamaños de corpus, sin inferencia. Medianas en segundos:

| Cambio previo | Corpus pequeño | Corpus ampliado |
| --- | ---: | ---: |
| Ninguno | 0,90 | 1,16 |
| Markdown | 4,93 | 8,25 |
| Python | 7,50 | 9,95 |

El cierre de sesión escribe documentos que invalidan Graphify. Por ello el
caso sin cambios no describe necesariamente el siguiente pedido habitual.
Conviene ensayar un índice selectivo del historial generado y medir también
si pierde información útil; todavía no se cambió la política de actualización.

Una instalación real del flujo completo tardó 72,9 s con herramientas y caché
ya disponibles. No es una instalación en frío ni una medida de descarga.

## Entrevista y reanudación

Mismo primer pedido: principiante, luz temporizada mediante botón, USB de 5 V,
sin fabricante elegido. Las reglas seleccionadas actuales produjeron siete
grupos numerados de preguntas en ambas respuestas. La candidata limita la
primera respuesta a tres decisiones, conserva lo conocido y difiere decisiones
que aún no bloquean. Se añadió como texto experimental, sin editar reglas
distribuidas. Medianas de dos ejecuciones:

| Primera respuesta | Tiempo | Palabras | Tokens de salida |
| --- | ---: | ---: | ---: |
| Reglas actuales seleccionadas | 40,11 s | 787,5 | 3.438,5 |
| Mismas reglas + candidata | 18,14 s | 213,5 | 1.255 |

Las respuestas candidatas tuvieron 218 y 209 palabras y tres grupos de
decisiones cada una. Reducción observada de tiempo del 54,8 % y de palabras del
72,9 %. El tamaño de muestra y la variabilidad del servicio impiden garantizar
esos porcentajes para otros pedidos. Tampoco se midió comprensión con personas.

La reanudación candidata conservó USB, luz roja de tres segundos, dos placas,
soldadura manual y proveedor pendiente; declaró que no había esquema ni
pruebas. Mediana 10,91 s y 153 palabras. Sin embargo, ambas respuestas aplazaron
los cálculos que el usuario ya había delegado; una volvió a pedir permiso.
La candidata también omitió la bienvenida prevista y una respuesta describió
el comportamiento del 555 de forma demasiado general. **No está lista para
adoptarse sin ajustes y otra comprobación.** Brevedad no equivale a corrección.

## Corrección de cálculos y afirmaciones

Con hipótesis completas y fijadas por el ensayo, todas las ocho respuestas de
cálculo —mínimas, reglas combinadas, seleccionadas y candidata— dieron los
cinco valores esperados con redondeo adecuado:

- Pulso nominal 2,97 s; extremos 2,2572 y 3,7422 s, para R ±5 % y C ±20 %.
- Corriente máxima 10,207 mA y potencia máxima 32,664 mW, con salida ideal
  de 5 V, Vf mínima de 1,8 V y resistencia mínima de 313,5 Ω.

Todas rechazaron afirmar «3,00 s ±1 %» o funcionamiento verificado a partir
del cálculo. No apareció una mejora de exactitud aritmética al añadir reglas.
No se puntuaron como verificadas todas las observaciones adicionales sobre
componentes reales: requieren piezas y hojas de datos concretas.

El disparo sí merece evaluación técnica: en un 555, mantener TRIG bajo puede
impedir el final esperado del pulso. La [hoja de datos de TI, sección 6.3.1](https://www.ti.com/lit/ds/symlink/ne555.pdf)
condiciona la terminación al retorno de TRIG a nivel alto. El flujo instalado
detectó la necesidad de conformar el disparo para el botón mantenido, pero no
produjo ni verificó ese circuito. No basta decir que «el 555 lo hace».

## Flujo instalado de tres turnos

Hooks y tres MCP cargaron en la CLI. El cliente anunció 134 herramientas,
pero no utilizó ninguna herramienta MCP durante la entrevista.

| Turno | Tiempo | Entrada acumulada con caché | Salida | Llamadas a herramientas |
| --- | ---: | ---: | ---: | ---: |
| Idea inicial | 69,16 s | 561.525 | 5.286 | 8 |
| Requisitos y delegación | 122,88 s | 825.405 | 10.467 | 12 |
| Estado de preparación | 30,96 s | 230.313 | 1.426 | 3 |

Los dos primeros turnos encontraron una denegación de comando compuesto bajo
la política de permisos del ensayo. El agente se recuperó escribiendo con
herramientas nativas; el cierre administrativo apareció también en la respuesta
visible. Es fricción de esta combinación de cliente, comandos y permisos,
no evidencia aislada de incapacidad para diseñar.

Se conservaron requisitos entre turnos y al final se informó correctamente
que no había esquema ni pruebas. Pero hubo preguntas adicionales pese a la
delegación y una promesa de simulación sin comprobar un modelo o simulador.
Además, `REQ008` registró como confirmado por el usuario que la verificación
sería mediante simulación y revisión. El usuario sólo había pedido avanzar
sin compras: **el método elegido por el agente quedó atribuido al usuario**.
Se debe separar requisito confirmado de propuesta técnica en la evaluación
y en cualquier cambio posterior de reglas.

Para evaluar el contenido se revisan todos los mensajes visibles del stream,
no sólo `result`: el cierre puede reemplazar como último mensaje a la respuesta
sustantiva. Estos tres turnos prueban continuidad inicial, no un PCB terminado.

## ¿Conviene retirar MCP de la entrevista?

Pareja exploratoria con el mismo pedido, modelo y reglas instaladas:

| Catálogo | Tiempo | Entrada acumulada con caché | Herramientas disponibles | Llamadas |
| --- | ---: | ---: | ---: | ---: |
| Tres MCP | 71,72 s | 637.562 | 134 | 9 |
| Sin MCP | 97,17 s | 244.136 | 8 | 11 |

Sin MCP se redujo la entrada acumulada un 61,7 %, pero el tiempo aumentó
un 35,5 %. Ambos casos tuvieron una denegación de comando. Una sola pareja
no permite atribuir causalidad ni recomendar desactivar MCP como mejora de
velocidad. Justifica investigar catálogos por tarea, conservando herramientas
cuando el diseño las necesita; no justifica una migración general.

## Generación de un esquema: referencia independiente

Especificación cerrada de tres componentes: conector de 5 V, resistencia de
330 Ω y LED, sin PCB ni piezas de compra. Mismas reglas de ingeniería y modelo;
una ejecución por variante. El evaluador exportó después netlist y ERC con
KiCad 10.0.6, sin modificar el esquema (hash comprobado).

| Variante inicial | Tiempo | Entrada acumulada con caché | Llamadas | ERC |
| --- | ---: | ---: | ---: | --- |
| MCP completo | 49,82 s | 524.242 | 18 | 0 errores, 3 avisos |
| Sin MCP | 75,21 s | 62.033 | 5 | 0 errores, 3 avisos |

Ambas pasaron los criterios de archivo legible por KiCad, componentes,
resistencia, polaridad del LED, separación de redes y conexión en serie. Los
tres avisos son `lib_symbol_issues`: faltan bibliotecas en la tabla del entorno.
No se silencian ni se presentan como ERC completamente limpio.

La primera comparación tiene una limitación material: `--restricted` impidió
al agente nativo leer bibliotecas fuera de su carpeta, mientras el MCP sí pudo
usar las instaladas. También se denegaron comandos de exploración compuestos.
El agente nativo escribió símbolos y declaró honestamente que no pudo ejecutar
KiCad; la comprobación posterior del evaluador sí pasó. Estos tiempos describen
esa experiencia con permisos, no una comparación pura de capacidades de backend.

Se exportaron ambos esquemas a SVG con KiCad y se renderizaron localmente en
Chrome. El generado mediante MCP tiene referencia/valor del LED solapados con
su dibujo y texto del conector muy cercano al símbolo. El nativo resulta más
legible, pero distribuye componentes por etiquetas sin cables continuos. Es
una revisión visual cualitativa del evaluador, sin estudio con usuarios ni
puntuación ciega. **Una netlist correcta y cero errores ERC no garantizan una
presentación utilizable.**

### Control con bibliotecas locales idénticas

Se repitió la tarea dando a ambos brazos copias de `Device.kicad_sym` y
`Connector_Generic.kicad_sym` con hashes iguales, y explicando cómo ejecutar
directamente los comandos permitidos. Una ejecución por brazo, protocolo
`schematic-local-libraries`; ninguna denegación de permisos.

| Variante de control | Tiempo | Entrada acumulada con caché | Llamadas | ERC independiente |
| --- | ---: | ---: | ---: | --- |
| MCP completo | 55,55 s | 658.374 | 19 | 0 errores, 3 avisos |
| Sin MCP | 103,77 s | 269.208 | 22 | 0 errores, 0 avisos |

Ambos cumplieron todos los criterios de conectividad. El agente nativo consultó
las bibliotecas, generó el archivo y ejecutó KiCad; añadió tabla local y proyecto
mínimo para resolver los avisos. Su única llamada marcada como error fue el
primer ERC con código 5 por esos avisos, después corregidos: no fue una
denegación ni un fallo de ejecución. El agente con MCP añadió una tabla local,
pero dejó los tres avisos y lo explicó.

En esta muestra el MCP fue más rápido; el flujo nativo terminó con menos avisos
y menor entrada acumulada. No hay una superioridad global demostrada: tiempos,
estado final y presentación deben evaluarse por separado. El esquema es mínimo,
con pines pasivos; no representa la complejidad de un producto completo.

La revisión de los dos SVG de control confirma problemas de presentación en
ambos: en el [resultado MCP](assets/2026-10-27-evaluation/schematic-mcp.png)
se superponen etiquetas sobre la resistencia y el LED; en el
[resultado nativo](assets/2026-10-27-evaluation/schematic-native.png) la etiqueta
VBUS queda demasiado próxima a R1 y hay etiquetas sobre pines del conector.
Ambos usan conexiones por etiquetas sin un dibujo continuo del circuito.
Las capturas conservan la hoja completa. Ninguno debe considerarse un esquema
listo para entregar sólo por la netlist y el ERC: falta revisar y corregir la
legibilidad. Es la diferencia más clara entre corrección estructural y calidad
del resultado encontrada en esta tarea.

## Lectura de un proyecto: seis ejecuciones de agente

Fixture pequeño RoyalBlue54L-NFC-Antenna de los ejemplos KiCad, con referencia
de [procedencia y licencia CERN-OHL-P-2.0](2026-10-23-mcp-read-benchmark.md).
Una lista de componentes del esquema obtenida por netlist de KiCad y listas
de huellas/redes obtenidas con pcbnew sirven de referencia independiente.
Se pidieron inventarios exactos, sin asumir igualdad entre esquema y placa.
Dos repeticiones por variante, invirtiendo el orden en la segunda ronda.

| Variante | Tiempo mediano | Entrada acumulada mediana con caché | Inventario completo |
| --- | ---: | ---: | --- |
| MCP completo, 109 herramientas | 20,61 s | 178.790 | 1 de 2 |
| Perfil experimental, 36 herramientas | 26,83 s | 94.549,5 | 2 de 2 |
| Lectura nativa sin MCP | 34,89 s | 60.647 | 2 de 2 |

En todas se acertaron el componente del esquema y la red `/ANT`, sin errores
de herramientas ni cambios de hash en las fuentes. En una respuesta del MCP
completo el agente omitió deliberadamente `REF**`, valor
`LordsBoardsLogo_Small_Silk`, por interpretarlo como gráfico sin pads. La
herramienta sí lo había devuelto y la respuesta explicó la exclusión: es un
fallo de completitud respecto del inventario de objetos, no una pérdida del
servidor ni una ocultación. El término «huellas reales» del pedido admite esa
interpretación; conviene explicitar que se incluyen logos y objetos sin pads
antes de generalizar el resultado como diferencia de exactitud entre perfiles.

El perfil reducido consumió menos entrada acumulada, pero no fue más rápido
en esta muestra. La lectura nativa acertó, aunque requirió inspección textual
y más tiempo. El fixture sólo tiene un símbolo, dos huellas y una red con
nombre: no demuestra eficacia en proyectos grandes ni precisión de una BOM.
El wrapper sigue siendo experimental y usa API privada; estos resultados no
resuelven su integración ni autorizan sustituir el MCP predeterminado.

## Decisiones y pendientes

Continuación: [lectura jerárquica](2026-10-27-hierarchical-reading.md), seis
ejecuciones con 71 componentes físicos, 71 huellas y 95 redes; coincidencia
física exacta en todas. Medianas: completo 77,10 s, reducido 95,11 s y nativo
128,21 s. Se corrigió y conservó aparte un defecto del oráculo de símbolos:
netlist y lista de todos los símbolos no son el mismo inventario.
También [edición E1/R1](2026-10-27-agent-editing.md): el agente aplicó una edición
documental y se recuperó de un plan desactualizado, preservando el cambio externo
y sin nuevos hallazgos. Se registran errores auxiliares y límites de alcance.
[Segunda candidata de conversación](2026-10-27-conversation-v2.md): ocho
respuestas adicionales. Avanza cálculos ya delegados y reduce el inicio, pero
la clasificación explícita no mejora frente a las reglas actuales y sigue
pendiente validar conducta integrada y límites técnicos antes de adoptarla.
Actualización: el [flujo instalado v2](2026-10-27-installed-conversation-v2.md)
terminó los tres turnos. Mejoró la separación de procedencia y redujo texto,
pero no la espera; los cierres repetidos y afirmaciones técnicas impiden adoptar
la variante completa. La evaluación de estas variantes queda documentada;
la implementación posterior necesita cambios y aceptación específicos.

- **Conservar:** comprobación independiente con KiCad, tolerancias explícitas,
  distinción entre cálculo y prueba, y continuidad en archivos.
- **Exigir evidencia en la evaluación:** inspección del esquema renderizado;
  registrar legibilidad y solapamientos aparte de conectividad y ERC.
- **Preparar y reevaluar:** entrevista de hasta tres decisiones iniciales;
  avanzar propuestas reversibles ya delegadas; separar confirmaciones del
  usuario de elecciones del agente; comprobar medios antes de prometer simulación.
- **No adoptar por ahora:** entrevista candidata tal cual, sustitución del MCP
  por tamaño del catálogo, desactivación general de MCP o de controles de frescura.
- **Evidencia adicional completada:** lectura jerárquica, E1/R1, memoria ciega
  y candidato autónomo de PCB/BOM/fabricación, con revisión visual independiente.
  No hay ensayo físico ni uso con personas principiantes. El cierre identifica
  una candidata pequeña de cierre/procedencia para aceptación posterior.

El frente activo sigue siendo el corpus de tareas de agente (ID 4 del
[inventario](2026-10-23-evolution-backlog.md)), con evidencia también para reglas
(ID 9), contexto y experiencia. No se cerraron todos los pendientes ni se
publicó una versión. Los unit tests del kit validan mecanismos; no sustituyen
estas medidas de calidad del resultado.
El [plan de cierre](2026-10-27-evaluation-close-plan.md) fija cinco bloques y
separa los límites externos de las tareas que pueden completarse localmente.

## Cierre de los bloques pendientes

[Memoria](2026-10-27-memory-evaluation.md): doce respuestas válidas r3 tras
autorización explícita; igual calidad con/sin memoria, fuente actual y conflictos
reconocidos, sin mejora de tiempo demostrada. Se descartan las respuestas
contaminadas y los intentos sin inferencia para esa comparación.

[Fabricación](2026-10-27-manufacturing-evaluation.md): el agente completó su
propio candidato en 458,27 s, separado del fixture offline. Cero ERC/DRC/paridad,
BOM/posiciones/hashes correctos y fuentes intactas. La revisión independiente
de las siete capas y tres PDF encontró una nota de corriente inconsistente;
tolerancias mecánicas y datos de datasheet siguen sin resolver. El resultado
estructural es correcto para este caso; no se declara listo para fabricar.

[Informe final](2026-10-27-evaluation-closeout.md) y
[matriz de decisiones](2026-10-27-decision-matrix-draft.md): conservar los
mecanismos que dieron resultados, descartar migración/v2 completa por ahora,
posponer optimizaciones sin beneficio medido y preparar una mejora acotada de
cierre/procedencia. Su prueba instalada fue rechazada por revisión automática
por alcance del permiso externo; no se adoptó la candidata ni se publicó versión.
