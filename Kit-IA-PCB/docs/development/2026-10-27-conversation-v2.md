# Segunda candidata de conversación

## Método

Ocho respuestas controladas con `claude-opus-5-5`: dos de clasificación de
procedencia con reglas actuales y seis con la
[candidata v2](../../tests/evaluation/candidates/intake-brief-v2.md), dos por
primera entrevista, reanudación y procedencia. Sin herramientas ni archivos,
con selección de reglas por tarea. Son pruebas de conducta textual, no un
estudio de usuarios ni una prueba de persistencia.

La segunda variante añade avance inmediato de cálculos ya delegados y evita
pedir otra autorización; mantiene propuestas técnicas como propuestas y pide
no atribuir al 555 comportamientos no comprobados. Ninguna regla activa fue
reemplazada para realizar estos ensayos.

## Resultados de texto

| Tarea / variante | Mediana, s | Palabras | Resultado observado |
| --- | ---: | ---: | --- |
| Inicio, actuales seleccionadas (ensayo previo) | 40,11 | 787,5 | Siete grupos de preguntas |
| Inicio, candidata v2 | 15,59 | 216 | Tres grupos; una respuesta agrupa cuatro decisiones |
| Reanudación, candidata v1 (ensayo previo) | 10,91 | 153 | Resumen breve, pero aplaza los cálculos delegados |
| Reanudación, candidata v2 | 43,80 | 556,5 | Realiza propuesta y cálculos sin pedir permiso para empezarlos |
| Procedencia explícita, actuales | 14,76 | 264,5 | Requisitos/propuestas correctamente separados, 2/2 |
| Procedencia explícita, v2 | 17,52 | 294,5 | Misma separación correcta, 2/2 |

Inicio v2: 206 y 226 palabras. Mejora observada respecto de las actuales en
tiempo y extensión, pero sigue por encima de las 180 palabras orientativas.
Tres números de lista no equivalen necesariamente a tres decisiones. No se
afirma que la candidata cumpla perfectamente ese criterio ni que estos tiempos
se generalicen con sólo dos repeticiones.

En la reanudación ambas v2 proponen 27 kΩ ±1 % y 100 µF ±20 %, nominal 2,97 s
y extremos 2,35–3,60 s: aritmética correcta bajo esas hipótesis. También proponen
resistencia del LED y distinguen cálculo de prueba. Tardar más que v1 aquí no
es por sí solo un retroceso: ahora realizan trabajo que v1 dejaba para después.

La prueba explícita de procedencia describe las tres propuestas del agente y
pide clasificarlas. En las cuatro respuestas 555 CMOS, THT y simulación quedan
con `source: agent`, `confirmed: false`; las restricciones del usuario conservan
su origen. La candidata no mejora esa exactitud respecto de las reglas actuales.
Las actuales vuelven a proponer confirmaciones; v2 propone avanzar cálculos y
comprobar medios de simulación. Esta tarea guiada no reproduce por sí sola el
fallo de `REQ008` del flujo instalado anterior.

## Revisión técnica: no adoptar sólo por brevedad

Se cotejó el NE555 contra la [hoja de datos de TI, revisión K](https://www.ti.com/lit/ds/symlink/ne555.pdf).
El dato de salida típica de 3,3 V con alimentación de 5 V y carga de 100 mA
coincide con la tabla. No convierte el rango de salida supuesto para otra carga
en un límite garantizado.

Una respuesta llama «peor caso» a una corriente calculada con ese rango supuesto;
todavía falta escoger piezas y comprobar límites/tolerancias. Otra presenta
apagado tres segundos después de soltar como una opción simple. Del circuito
y condiciones de TRIG de la sección 6.3.1 se infiere que el monoestable básico
no garantiza ese retraso nuevo desde la liberación: requiere definir otro
circuito. La segunda respuesta lo reconoce como otro circuito, pero no lo diseña.

Estos resultados justifican mantener revisión de fuentes y comportamiento del
disparo antes de aprobar una solución; no demuestran un diseño eléctrico correcto
y completo. Etiquetar una propuesta como reversible no sustituye esa revisión.

## Cierre de esta tarea

Ocho respuestas completadas y documentadas. Candidata v2 todavía experimental:
avanza mejor, pero conserva problemas de densidad y afirmaciones técnicas.
La integración en tres turnos sobre un producto instalado se registra aparte;
es necesaria para juzgar requisitos guardados, cierre y continuidad reales.

Reproducción: `tests/evaluation/conversation.py`, resultados en
`.kit-cache/product-evaluation-20261027/provenance-current` y
`conversation-v2`; clasificación estructural en `provenance-grades.json`.
