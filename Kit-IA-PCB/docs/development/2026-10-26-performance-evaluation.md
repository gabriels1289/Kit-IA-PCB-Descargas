# Rendimiento observado del contexto del kit — 2026-10-26

## Pregunta y método

Se midió el tiempo que paga una petición antes de que el agente pueda continuar,
ejecutando `preflight.py` en un producto instalado bajo `.kit-cache`. No hay
inferencia de modelo en esta medición. El arnés reproducible está en
`tests/evaluation/performance.py` y los 24 resultados en
`.kit-cache/product-evaluation-20261026/preflight-performance-elevated/`.

Windows AMD64, Python del iniciador 3.14.3, servidores fijados del kit. Cada
muestra inicia un proceso CLI nuevo; las mediciones sin cambios usan índices
ya construidos y caché de archivos del sistema disponible. Se impidió que Git
descubriera el repositorio padre del evaluador. La primera pasada bajo sandbox
no pudo reemplazar un índice creado con otros permisos y se excluyó; toda la
serie válida usó el mismo contexto de acceso.

La copia pequeña tenía 16 fuentes CRG y 77 Graphify. Se añadieron 100 documentos
Markdown y 30 módulos Python sintéticos para el caso ampliado, que terminó con
47 fuentes CRG y 209 Graphify. Este corpus mide escalado de código/documentos;
no representa por sí solo el tiempo de analizar una placa grande.

## Resultados

| Cambio desde el pedido anterior | Copia pequeña: mediana [mín–máx] | Copia ampliada: mediana [mín–máx] | Repeticiones por tamaño |
| --- | --- | --- | ---: |
| Ninguno | 0,90 s [0,82–1,18] | 1,16 s [1,07–1,27] | 5 |
| Un Markdown | 4,93 s [4,41–5,03] | 8,25 s [6,95–11,96] | 3 |
| Un módulo Python | 7,50 s [7,07–7,90] | 9,95 s [9,90–10,29] | 3 |

Se reconstruyó sólo Graphify después del Markdown y ambos índices después
del código. Sin cambios no hubo reconstrucción. La primera construcción
ampliada tardó 13,50 s; es una muestra, no una distribución. Los índices finales
ocuparon aproximadamente 3,76 MB CRG y 0,54 MB Graphify.

Un perfil de una comprobación ampliada sin cambios tardó 0,96 s con instrumentación:
0,63 s en snapshots de fuentes y 0,25 s en hashes de artefactos. Se conserva
`warm-status.prof` y su tabla. Es una orientación de dónde se gasta tiempo,
no una promesa de ahorro al quitar una función.

## Implicación para el uso y decisiones

`journal.py close` escribe Markdown de sesión y actualiza PROGRESS. Por lo tanto,
el flujo normal de cierre vuelve a invalidar Graphify incluso si no cambia el
diseño. La mediana sin cambios no describe todos los turnos habituales.

**Conviene evaluar** una indexación selectiva del historial y documentos
generados, o reconstrucción cuando una tarea realmente necesite ese grafo.
El agente debe seguir leyendo el estado actual y no consultar un índice viejo.
Antes de cambiar el kit hay que comparar si esa variante conserva la calidad
de reanudación y recuperación de decisiones; ahorrar segundos perdiendo contexto
no cumple el objetivo del usuario.

Estas mediciones no demuestran rapidez total de una solución, ahorro de tokens,
usabilidad para una persona principiante ni corrección electrónica. La evaluación
de respuestas de agente y del flujo instalado complementa esta línea base.
