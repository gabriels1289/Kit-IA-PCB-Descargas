# Lectura de proyecto jerárquico por agente

## Tarea y referencia

RoyalBlue54L-Feather de los ejemplos KiCad, copia local con licencia conservada
en el [corpus original](2026-10-23-mcp-read-benchmark.md). Esquema raíz y cuatro
subhojas referenciadas; PCB de 3,6 MB. Seis sesiones secuenciales con
`claude-opus-5-5`, dos por variante, orden invertido en la segunda ronda.
No se modificaron fuentes originales ni productos del usuario.

Pedido: inventarios de esquema jerárquico, todos los objetos footprint de placa
(incluidos logos y excluidos de BOM), y redes con nombre, sin afirmar pruebas
eléctricas. Referencias: netlist XML de KiCad 10.0.6 para 71 componentes;
pcbnew para 71 footprints y 95 redes. Una lectura estructural independiente
de las cinco fuentes encuentra 132 símbolos colocados: los 71 anteriores y
61 símbolos de alimentación/gráficos. Los 71 no especiales coinciden exactamente
en referencia/valor con la exportación KiCad.

## Resultado

| Variante | Tiempo mediano, s | Entrada acumulada mediana, incluida caché | Componentes físicos / huellas / redes |
| --- | ---: | ---: | --- |
| MCP completo | 77,10 | 243.574,5 | Coincidencia exacta en 2/2 |
| Perfil experimental de lectura | 95,11 | 171.129,5 | Coincidencia exacta en 2/2 |
| Herramientas nativas | 128,21 | 132.151 | Coincidencia exacta en 2/2 |

Las seis conservaron hashes de las cinco fuentes de esquema y la placa. Los
dos perfiles MCP no tuvieron errores de herramientas; cada ejecución nativa
tuvo una llamada marcada como error. Los tiempos incluyen esas recuperaciones.
Ambos errores nativos fueron fallos del parser Python generado durante la sesión
(sintaxis/expresión regular), no denegaciones. Una respuesta nativa declaró además
un archivo auxiliar `/tmp/inv.json`: conservar hashes de fuentes no demuestra
ausencia de escrituras auxiliares ni confinamiento general de Bash.
No representan un límite teórico del backend ni un precio facturado.

El completo fue más rápido en esta muestra. Reducir el catálogo bajó la entrada
acumulada un 29,7 %, pero aumentó el tiempo mediano un 23,4 %. No existe aquí
evidencia para sustituir el predeterminado por una supuesta mejora de velocidad.
Dos repeticiones y un proyecto no permiten garantizar esos porcentajes.

## Corrección del criterio de símbolos

El protocolo 2 pedía «todos los componentes», pero inicialmente comparaba la
respuesta con una netlist que excluye símbolos de alimentación/gráficos. Las
cuatro respuestas MCP devolvieron los 132 símbolos correctamente y por eso la
primera puntuación automática decía `false`. No era un fallo del kit.

Se preservaron `results.json` y `expected.json`; `symbol-oracle-correction.json`
registra hash del resultado original, criterio corregido y ambas puntuaciones.
El corrector comprueba los 71 componentes físicos contra KiCad antes de puntuar.
Las respuestas nativas no coinciden con la lista completa de 132, pero sí con
los 71 exportables. Como el pedido no explicitaba los símbolos especiales,
se usa la coincidencia física como criterio común, sin atribuir una diferencia
de exactitud global entre perfiles. El protocolo 3 explicita la definición para
futuros ensayos y conserva ambos inventarios de referencia.

Esta referencia sólo cubre subhojas con una instancia única por archivo; no
demuestra resolución de referencias en jerarquías con instancias repetidas.

## Cierre y decisión

Lectura jerárquica cerrada para este alcance. Conservar el MCP actual; considerar
catálogos selectivos como experimento de contexto, sin prometer menor latencia.
Definir objeto inventariado antes de convertir un recuento en «exactitud».
Como candidato de rendimiento, conviene comparar una CLI determinista de
inventario con generar un parser en cada conversación; aún no se implementó
ni se midió ese candidato. Es una hipótesis más concreta que retirar MCP.
La lectura no demuestra ERC/DRC, integridad de una BOM, edición ni fabricación.

Reproducción: `tests/evaluation/agent_read.py` y
`tests/evaluation/regrade_inventory.py`; resultados locales bajo
`.kit-cache/product-evaluation-20261027/hierarchical-inventory`.
